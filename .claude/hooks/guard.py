"""PreToolUse: security gate.

Blocks:
  1. Dangerous shell commands (Docker, filesystem, git, permission changes).
  2. Any access to progreso.db (edit, write, delete, move, open with a shell tool).
  3. Changes to the hook infrastructure (.claude/settings*.json, .claude/hooks/).
  4. Changes to tests already locked in .claude/hooks/tests.lock.
Running tests (pytest tests/containers ...) stays allowed.
"""
import re
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import (PROTECTED_NAMES, PROTECTED_PATHS, TESTS_DIR, block,  # noqa: E402
                    load_lock, read_event, rel)

DANGEROUS = [
    (r"\bdocker\s+(system|image|container|volume|network|builder)\s+prune\b", "docker prune"),
    (r"\bdocker\s+(rm|rmi)\b[^|;&]*\s-\w*f", "forced docker rm/rmi"),
    (r"\bdocker\s+volume\s+rm\b", "docker volume rm"),
    (r"--privileged\b", "privileged container"),
    (r"(--network|--net)[= ]host\b", "host network"),
    (r"--pid[= ]host\b", "host pid namespace"),
    (r"/var/run/docker\.sock", "mounting the Docker socket"),
    (r"\bdocker\s+compose\b(?![^|;&]*-p\s+test_)[^|;&]*\bdown\b[^|;&]*(-v\b|--volumes\b)",
     "compose down -v outside a test_ project"),
    (r"\brm\s+-\w*[rR]\w*f|\brm\s+-\w*f\w*[rR]", "rm -rf"),
    (r"Remove-Item\b[^|;&]*-Recurse", "Remove-Item -Recurse"),
    (r"\b(rmdir|rd)\s+/s\b", "rmdir /s"),
    (r"\bgit\s+push\b[^|;&]*(--force|-f\b)", "git push --force"),
    (r"\bgit\s+reset\s+--hard\b", "git reset --hard"),
    (r"\bgit\s+clean\s+-\w*f", "git clean -f"),
    (r"\b(chmod|chown|icacls|takeown)\b", "permission change"),
    (r"\battrib\b", "attribute change"),
    (r"\b(mkfs|dd\s+if=|format\s+[a-z]:)", "disk-level command"),
    (r"\b(curl|wget|iwr|Invoke-WebRequest)\b[^|]*\|\s*(sh|bash|iex|python)", "pipe from network to a shell"),
    (r"--no-verify\b", "skipping git hooks"),
]

# Shell fragments that write, move or delete files.
WRITE_OPS = re.compile(
    r"(>|>>|\btee\b|\bsed\s+-i|\bperl\s+-i|\brm\b|\bmv\b|\bcp\b|\bdel\b|\bmove\b|\bcopy\b|\btruncate\b"
    r"|\btouch\b|\bgit\s+(checkout|restore|rm|mv|stash)\b|Set-Content|Add-Content|Out-File|Remove-Item"
    r"|Move-Item|Copy-Item|Rename-Item|Clear-Content|New-Item|\.write|open\(|unlink|os\.remove|shutil)",
    re.IGNORECASE,
)

FILE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
SHELL_TOOLS = {"Bash", "PowerShell"}


def check_path(path):
    r = rel(path)
    name = r.rsplit("/", 1)[-1]
    if name in PROTECTED_NAMES:
        block(f"{name} is protected; the agent never writes it")
    if any(r == p or r.startswith(p) for p in PROTECTED_PATHS):
        block(f"{r} belongs to the hook infrastructure; only a person changes it")
    if r in load_lock():
        block(f"{r} is a locked test; it can run but not change. "
              "To change it, a person removes its line from .claude/hooks/tests.lock")


def check_command(cmd):
    low = cmd.lower()
    for pattern, label in DANGEROUS:
        if re.search(pattern, cmd, re.IGNORECASE):
            block(f"dangerous command ({label}): {cmd[:200]}")
    for name in PROTECTED_NAMES:
        if name in low:
            block(f"the command references {name}, which is protected")
    for p in PROTECTED_PATHS:
        if p.rstrip("/") in low.replace("\\", "/") and WRITE_OPS.search(cmd):
            block(f"the command writes to hook infrastructure ({p})")
    touches_tests = TESTS_DIR.rstrip("/") in low.replace("\\", "/") or any(
        path.rsplit("/", 1)[-1] in low for path in load_lock())
    if touches_tests and WRITE_OPS.search(cmd):
        block("the command would write, move or delete locked tests; run them with pytest instead")


def main():
    event = read_event()
    tool = event.get("tool_name", "")
    data = event.get("tool_input", {}) or {}
    if tool in FILE_TOOLS:
        check_path(data.get("file_path") or data.get("notebook_path"))
    elif tool in SHELL_TOOLS:
        check_command(data.get("command", ""))
    sys.exit(0)


if __name__ == "__main__":
    main()
