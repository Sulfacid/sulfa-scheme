from abc import ABC, abstractmethod


# ====== Env ======

class Environment:
    def __init__(self, parent: Environment | None):
        self.parent: Environment | None = parent
        self.table: dict[str, Value] = {}

    def lookup(self, name):
        if name in self.table:
            return self.table[name]
        elif self.parent is not None:
            return self.parent.lookup(name)
        else:
            raise 


# ====== Value ======


class Value(ABC):
    TYPENAME: str = ""

    @abstractmethod
    def _render(self) -> str:
        pass

    @abstractmethod
    def _evaluate(self, env) -> Value:
        pass


class Symbol(Value):
    TYPENAME = "symbol"

    def __init__(self, name: str):
        self.name: str = name

    def _render(self):
        return self.name

    def _evaluate(self, env):
        return env.lookup(self.name)


class SelfEvaluating(Value):
    def _evaluate(self, env):
        return self


class Nil(SelfEvaluating):
    TYPENAME = "nil"
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _render(self):
        return "()"


class Unspecified(SelfEvaluating):
    TYPENAME = "unspecified"
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _render(self):
        return "unspecified"


class Pair(Value):
    TYPENAME = "pair"
    def __init__(self, fst: Value, snd: Value):
        self.fst = fst
        self.snd = snd

    def _render(self):
        if isinstance(self.snd, (Nil, Pair)):
            inner = f"{repr(self.fst)} {repr(self.snd)[1:-1]}".rstrip()
            return f"({inner})"
        return f"({repr(self.fst)} . {repr(self.snd)})"

    def _evaluate(self, env):
        if not self.is_list():
            raise SchemeError  # TODO: replace with a subclass
        if isinstance(self.fst, Symbol):
            form = SPECIAL_FORM_TABLE.get(self.fst.name)
            if form is not None:
                return form(self.snd, env)
        assert isinstance(self.snd, (Nil, Pair))
        operator = scheme_evaluate(env, self.fst)
        if not isinstance(operator, Procedure):
            raise NotCallable(operator)
        return scheme_apply(env, operator, self.snd)

    def is_list(self):
        cur = self
        while isinstance(cur, Pair):
            if not isinstance(cur, (Nil, Pair)):
                return False
            cur = cur.snd
        return True


class Procedure(SelfEvaluating):
    TYPENAME = "procedure"
    def __init__(self, parameters: Pair | Nil):
        self.parameters = parameters

    def _render(self):
        return ""

    def _apply(self, env, arguments: Pair | Nil) -> Value:
        pass


SPECIAL_FORM_TABLE = {}

def special_form(name):
    def reg(fn):
        SPECIAL_FORM_TABLE[name] = fn
        return fn
    return reg


# ====== Exception ======

class SchemeError(Exception):
    pass


class NotCallable(SchemeError):
    def __init__(self, val: Value):
        super().__init__(f"{val.TYPENAME} is not callable: {val._render()}")


class UnknownIdentifier(SchemeError):
    def __init__(self, name: Value):
        super().__init__(f"unknown identifier: {name}")


# ====== API ======

def scheme_evaluate(env: Environment, val: Value) -> Value:
    return val._evaluate(env)


def scheme_apply(env: Environment, procedure: Procedure, arguments: Pair | Nil) -> Value:
    return procedure._apply(env, arguments)