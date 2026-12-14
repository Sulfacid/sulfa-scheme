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


class ParseError(SchemeError):
    pass