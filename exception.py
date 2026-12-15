import evaluater


class SchemeError(Exception):
    pass


class NotCallable(SchemeError):
    def __init__(self, val: evaluater.Value):
        super().__init__(f"{val.TYPENAME} is not callable: {val._render()}")


class UnknownIdentifier(SchemeError):
    def __init__(self, name: str):
        super().__init__(f"unknown identifier: {name}")


class MalformedList(SchemeError):
    def __init__(self, val: evaluater.Value):
        super().__init__(f"malformed list: {val._render()}")


class NonSymbol(SchemeError):
    def __init__(self, val: evaluater.Value):
        super().__init__(f"non-symbol: {val._render()}")


class UnclosedError(SchemeError):
    def __init__(self):
        super().__init__(f"unclosed")


class ParseError(SchemeError):
    def __init__(self, msg):
        super().__init__(f"failed to parse: {msg}")


class WrongOperandsNumber(SchemeError):
    def __init__(self, operator_name, expected: int, got: int):
        assert expected != got
        suffix = ""
        if operator_name:
            suffix = f" for `{operator_name}`"
        super().__init__(f"too {'many' if expected < got else 'few'} operands{suffix}")


class WrongType(SchemeError):
    pass


class WrongOperandType(WrongType):
    def __init__(self, operator_name, place: int, got: evaluater.Value):
        super().__init__(f"Operand `{place} for `{operator_name}` has wrong type: `{got.TYPENAME}`")