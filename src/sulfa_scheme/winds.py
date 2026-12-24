from __future__ import annotations
from contextvars import ContextVar
from contextlib import contextmanager

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .environment import Environment
    from .datatypes import DataType


class Wind:
    __slots__ = ("env", "before", "after")

    def __init__(self, env: Environment, before: DataType, after: DataType):
        self.env = env
        self.before = before
        self.after = after


_winds: ContextVar[list[Wind]] = ContextVar("dynamic_winds")


def _current() -> list[Wind]:
    try:
        return _winds.get()
    except LookupError:
        current: list[Wind] = []
        _winds.set(current)
        return current


@contextmanager
def context():
    token = _winds.set([])
    try:
        yield
    finally:
        _winds.reset(token)


def push(wind: Wind) -> None:
    _current().append(wind)


def pop() -> Wind:
    return _current().pop()


def snapshot() -> tuple[Wind, ...]:
    try:
        return tuple(_winds.get())
    except LookupError:
        return ()
