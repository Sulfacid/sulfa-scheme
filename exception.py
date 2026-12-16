import evaluater


class SchemeError(Exception):
    pass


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
    def __init__(self, val: evaluater.Value):
        super().__init__(f"{val.TYPENAME} is not callable: {val._render()}")


class UnknownIdentifier(EvaluaterError):
    def __init__(self, name: str):
        super().__init__(f"unknown identifier: {name}")


class TypeMismatch(EvaluaterError):
    pass


class NonPair(TypeMismatch):
    def __init__(self, val: evaluater.Value):
        super().__init__(f"non-pair: `{val._render()}`")


class MalformedList(TypeMismatch):
    def __init__(self, val: evaluater.Value):
        super().__init__(f"malformed list: {val._render()}")


class NonSymbol(TypeMismatch):
    def __init__(self, val: evaluater.Value):
        super().__init__(f"non-symbol: {val._render()}")


class NumberError(SchemeError):
    pass


class RequireNumber(NumberError):
    def __init__(self, val: evaluater.Value, type: str="number"):
        super().__init__(f"not a {type}: {val._render()}")


class ZeroDivision(NumberError):
    def __init__(self):
        super().__init__("division by zero")


class BadSpecialForm(EvaluaterError):
    def __init__(self, msg=""):
        suffix = ""
        if msg:
            suffix = ": " + msg
        super().__init__("bad special form" + suffix)


class ArityError(EvaluaterError):
    def __init__(self, expected: int, got: int):
        assert expected != got
        super().__init__(f"too {'many' if expected < got else 'few'} operands") 


class InvalidSignature(EvaluaterError):
    def __init__(self, msg=""):
        suffix = ""
        if msg:
            suffix = ": " + msg
        super().__init__("invalid signature" + suffix)


class ImmutablePair(EvaluaterError):
    def __init__(self, pair):
        super().__init__("this pair is immutable")
