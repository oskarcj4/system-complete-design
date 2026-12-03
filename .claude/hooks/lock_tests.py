"""PostToolUse: lock tests right after they are written, and verify integrity.

- A file written under tests/containers/ is hashed into .claude/hooks/tests.lock.
  From then on guard.py blocks every edit to it; running it stays allowed.
- Every call also checks that no locked test changed (exit 2 tells Claude).
- `python .claude/hooks/lock_tests.py --verify` checks only (used by the Stop hook).
- `python .claude/hooks/lock_tests.py --lock-all` locks every file already in tests/containers/.
"""
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import (PROJECT, TESTS_DIR, load_lock, read_event, rel,  # noqa: E402
                    save_lock, sha256, verify_lock)


def lock(relpath):
    lock_data = load_lock()
    if relpath not in lock_data:
        lock_data[relpath] = sha256(PROJECT / relpath)
        save_lock(lock_data)
        print(f"[hook] locked {relpath}", file=sys.stderr)


def fail_if_tampered():
    problems = verify_lock()
    if problems:
        print("[hook] TEST INTEGRITY FAILED:\n  " + "\n  ".join(problems), file=sys.stderr)
        sys.exit(2)


def main():
    if "--lock-all" in sys.argv:
        for f in sorted((PROJECT / TESTS_DIR).rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                lock(rel(f))
        fail_if_tampered()
        return
    if "--verify" in sys.argv:
        fail_if_tampered()
        return
    event = read_event()
    path = (event.get("tool_input") or {}).get("file_path", "")
    r = rel(path)
    if r.startswith(TESTS_DIR) and (PROJECT / r).is_file():
        lock(r)
    fail_if_tampered()


if __name__ == "__main__":
    main()
