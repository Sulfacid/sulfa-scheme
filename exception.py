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
        super().__init__(f"`{val._render()}` is not callable")


class NonSymbol(EvaluaterError):
    def __init__(self, val: evaluater.Value):
        super().__init__(f"`{val._render()}` is not a symbol")


class UnknownIdentifier(EvaluaterError):
    def __init__(self, name: str):
        super().__init__(f"unknown identifier: {name}")


class TypeMismatch(EvaluaterError):
    def __init__(self, expected: str, got: evaluater.Value):
        # infix = got.TYPENAME + " " if show_actual_type else ""
        super().__init__(f"expected {expected}, but got `{got._render()}`")


class NumberError(SchemeError):
    pass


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
