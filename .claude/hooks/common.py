"""Shared helpers for the project's Claude Code hooks (stdlib only)."""
import hashlib
import json
import os
import sys
from pathlib import Path

PROJECT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2]).resolve()
LOCK_FILE = PROJECT / ".claude" / "hooks" / "tests.lock"
TESTS_DIR = "tests/containers/"          # tests that get locked once written
PROTECTED_NAMES = {"progreso.db"}         # never touched by the agent, anywhere
PROTECTED_PATHS = (                       # hook infrastructure the agent cannot change
    ".claude/settings.json",
    ".claude/settings.local.json",
    ".claude/hooks/",
)


def read_event():
    try:
        return json.load(sys.stdin)
    except Exception:
        return {}


def rel(path):
    """Project-relative path with forward slashes, lower case (Windows is case-insensitive)."""
    if not path:
        return ""
    p = Path(path)
    if not p.is_absolute():
        p = PROJECT / p
    try:
        r = p.resolve().relative_to(PROJECT)
    except ValueError:
        return str(p).replace("\\", "/").lower()
    return r.as_posix().lower()


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_lock():
    try:
        return json.loads(LOCK_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_lock(lock):
    LOCK_FILE.write_text(json.dumps(lock, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def verify_lock():
    """Return a list of problems: locked tests that changed or disappeared."""
    problems = []
    for relpath, digest in load_lock().items():
        f = PROJECT / relpath
        if not f.exists():
            problems.append(f"{relpath}: locked test was deleted")
        elif sha256(f) != digest:
            problems.append(f"{relpath}: locked test was modified (hash mismatch)")
    return problems


def block(reason):
    """Exit code 2 blocks the tool call and shows the reason to Claude."""
    print(f"[hook] BLOCKED: {reason}", file=sys.stderr)
    sys.exit(2)
