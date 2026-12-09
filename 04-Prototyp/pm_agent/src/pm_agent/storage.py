"""Serialize local updates across processes and replace only complete JSON documents."""

import json
import os
import threading
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile

_local = threading.local()


@contextmanager
def exclusive(path: Path):
    """Nested updates in this thread already own the file lock."""
    key = path.resolve()
    held = _local.held = getattr(_local, "held", set())
    if key in held:
        yield
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(path.suffix + ".lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt

            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        held.add(key)
        try:
            yield
        finally:
            held.remove(key)
            # Closing the descriptor releases the lock, also after abnormal termination.


def _replace(path: Path, data: bytes):
    with NamedTemporaryFile(dir=path.parent, prefix=path.name + ".", delete=False) as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())
    os.replace(out.name, path)


def atomic_write(path: Path, text: str):
    data = text.encode("utf-8")
    json.loads(data)
    with exclusive(path):
        if path.exists():
            previous = path.read_bytes()
            try:
                json.loads(previous)
            except ValueError:
                # Keep the broken original separately from the last readable version.
                with NamedTemporaryFile(
                    dir=path.parent, prefix=path.name + ".damaged.", delete=False
                ) as copy:
                    copy.write(previous)
                    copy.flush()
                    os.fsync(copy.fileno())
            else:
                _replace(path.with_suffix(path.suffix + ".bak"), previous)
        _replace(path, data)
