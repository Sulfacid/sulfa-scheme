from contextvars import ContextVar
from contextlib import contextmanager

_frames: ContextVar[list[object]] = ContextVar("trace_frames")


def _current() -> list[object]:
    try:
        return _frames.get()
    except LookupError:
        frames: list[object] = []
        _frames.set(frames)
        return frames


@contextmanager
def context():
    token = _frames.set([])
    try:
        yield
    finally:
        _frames.reset(token)


def push(expr) -> None:
    _current().append(expr)

def pop() -> None:
    _current().pop()

def snapshot() -> tuple:
    try:
        return tuple(_frames.get())
    except LookupError:
        return ()

def restore(snapshot: tuple) -> None:
    _current()[:] = snapshot

def clear() -> None:
    _current().clear()
