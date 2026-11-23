"""Cross-process run lock so concurrent CLI runs cannot pile up."""

from __future__ import annotations

import atexit
import fcntl
from pathlib import Path

_HANDLE = None


def acquire(state_dir: str | Path) -> bool:
    """Take a non-blocking exclusive lock for this state directory."""
    global _HANDLE
    path = Path(state_dir) / "run.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = path.open("a+")
    try:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.close()
        return False
    handle.seek(0)
    handle.truncate()
    handle.write("locked\n")
    handle.flush()
    _HANDLE = handle
    atexit.register(release)
    return True


def release() -> None:
    global _HANDLE
    if _HANDLE is not None:
        try:
            fcntl.flock(_HANDLE.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        _HANDLE.close()
        _HANDLE = None
