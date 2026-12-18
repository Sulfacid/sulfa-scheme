from . import trace


from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from . import datatypes


class SchemeError(Exception):
    def __init__(self, *args):
        super().__init__(*args)
        self.frames = trace.snapshot()


class ReaderError(SchemeError):
    pass


class UnclosedError(ReaderError):
    def __init__(self):
        super().__init__(f"unclosed")


class InvalidSyntax(ReaderError):
    def __init__(self, msg):
        super().__init__(f"failed to parse: {msg}")


class EvaluaterError(SchemeError):
    pass


class NotCallable(EvaluaterError):
    def __init__(self, val: datatypes.DataType):
        super().__init__(f"{val.render()} is not callable")


class NonSymbol(EvaluaterError):
    def __init__(self, val: datatypes.DataType):
        super().__init__(f"{val.render()} is not a symbol")


class UnknownIdentifier(EvaluaterError):
    def __init__(self, name: str):
        super().__init__(f"unknown identifier: {name}")


class TypeMismatch(EvaluaterError):
    def __init__(self, expected: str, got: datatypes.DataType):
        # infix = got.TYPENAME + " " if show_actual_type else ""
        super().__init__(f"expected {expected}, but got {got.render()}")


class NumberError(SchemeError):
    pass


class BadSpecialForm(EvaluaterError):
    def __init__(self, msg=""):
        suffix = ""
        if msg:
            suffix = ": " + msg
        super().__init__("bad special form" + suffix)


class ArityError(EvaluaterError):
    def __init__(self, expected: tuple[int, int | None], got: int, where: datatypes.DataType):
        assert not (expected[0] <= got and (expected[1] is None or got <= expected[1]))
        suffix = ""
        if expected[0] == expected[1]:
            suffix = str(expected[0])
        elif expected[1] is None:
            suffix = f"at least {expected[0]}"
        else:
            suffix = f"{expected[0]} to {expected[1]}"
        super().__init__(f"too {'few' if got < expected[0] else 'many'} operands in {where.render()}. expected {suffix}") 


class InvalidSignature(EvaluaterError):
    def __init__(self, msg=""):
        suffix = ""
        if msg:
            suffix = ": " + msg
        super().__init__("invalid signature" + suffix)


class Immutable(EvaluaterError):
    def __init__(self, val: datatypes.DataType):
        super().__init__(f"mutate a literal {val.TYPENAME}")


class AccessToUninitialized(EvaluaterError):
    def __init__(self):
        super().__init__(f"access to an uninitialized character")


class OutOfRange(EvaluaterError):
    def __init__(self, min: int | None, max: int | None, got: int):
        min_text = f"min {min}" if min is not None else ""
        max_text = f"max {max}" if max is not None else ""
        infix = (min_text + ' ' + max_text).strip()
        super().__init__(f"out of range. {infix}, but got {got}")


class VectorEvaluate(EvaluaterError):
    def __init__(self, val: datatypes.DataType):
        super().__init__(f"vector is not evaluate-able, use (quote {val.render()})")


class FileError(EvaluaterError):
    def __init__(self, filename: str, msg: str):
        super().__init__(f"{msg}: {filename}")
