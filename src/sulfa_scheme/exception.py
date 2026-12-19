from __future__ import annotations
from . import trace
from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from .datatypes import DataType


class SchemeError(Exception):
    def __init__(self, *args):
        super().__init__(*args)
        self.frames = trace.snapshot()


class ReadError(SchemeError):
    pass


class UnclosedError(ReadError):
    def __init__(self):
        super().__init__(f"detect unclosed expression")


class InvalidSyntax(ReadError):
    def __init__(self, msg):
        super().__init__(f"failed to parse: {msg}")


class EvalError(SchemeError):
    pass


class NotCallable(EvalError):
    def __init__(self, val: DataType):
        super().__init__(f"{val.render()} is not callable")


class UnknownIdentifier(EvalError):
    def __init__(self, name: str):
        super().__init__(f"unknown identifier: {name}")


class TypeMismatch(EvalError):
    def __init__(self, expected: str, got: DataType):
        # infix = got.TYPENAME + " " if show_actual_type else ""
        super().__init__(f"expected {expected}, but got {got.render()}")


class NumberError(EvalError):
    def __init__(self, msg: str):
        super().__init__(f"number error: {msg}")


class ArityError(EvalError):
    def __init__(self, expected: tuple[int, int | None], got: int, operator: str):
        assert not (expected[0] <= got and (expected[1] is None or got <= expected[1]))
        suffix = ""
        if expected[0] == expected[1]:
            suffix = str(expected[0])
        elif expected[1] is None:
            suffix = f"at least {expected[0]}"
        else:
            suffix = f"{expected[0]} to {expected[1]}"
        super().__init__(f"too {'few' if got < expected[0] else 'many'} operands for {operator}. expected {suffix}") 


class InvalidForm(EvalError):
    def __init__(self, msg: str):
        super().__init__(f"invalid form: {msg}")


class InvalidValue(EvalError):
    def __init__(self, msg: str):
        super().__init__(f"invalid value: {msg}")


class Immutable(EvalError):
    def __init__(self, val: DataType):
        super().__init__(f"mutate a literal {val.TYPENAME}")


class AccessToUninitialized(EvalError):
    def __init__(self):
        super().__init__(f"access to an uninitialized element/value")


class VectorNotEvaluable(EvalError):
    def __init__(self, val: DataType):
        super().__init__(f"vector is not evaluable, use (quote {val.render()})")


class FileError(EvalError):
    def __init__(self, filename: str, msg: str):
        super().__init__(f"{msg}: {filename}")


class ResourceError(SchemeError):
    def __init__(self, msg: str):
        super().__init__(f"resource error: {msg}")


NATIVE_ERRORS = (OverflowError, MemoryError, RecursionError)


def translate_native(exc: Exception) -> SchemeError:
    assert isinstance(exc, NATIVE_ERRORS)
    if isinstance(exc, OverflowError):
        return NumberError("numeric overflow")
    if isinstance(exc, MemoryError):
        return ResourceError("out of memory")
    return ResourceError("max recursion depth")
