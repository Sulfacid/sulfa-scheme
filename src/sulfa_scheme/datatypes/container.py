from . import DataType, SelfEvaluating
from .. import trace
from ..exception import TypeMismatch, VectorNotEvaluable, Immutable, AccessToUninitialized, InvalidValue
from ..evaluator import Transition, ResolveOpCtrl, OperatorFrame, KontFrame, ValueCtrl


from typing import cast, Sequence


class TracePopFrame(KontFrame):
    def resume(self, value):
        trace.pop()
        return Transition(ValueCtrl(value), ())


class Pair(DataType):
    TYPENAME = "pair"
    def __init__(self, fst: DataType, snd: DataType, *, immutable: bool = False):
        self.fst = fst
        self.snd = snd
        self.immutable = immutable

    def render(self):
        return self._render_with(set())

    def _render_with(self, visited: set):
        if self in visited:
            return "#<cycle>"
        visited.add(self)

        fst_render = self.fst._render_with(visited)
        
        if isinstance(self.snd, Nil):
            res = f"({fst_render})"
        elif isinstance(self.snd, Pair):
            if self.snd in visited:
                res = f"({fst_render} . #<cycle>)"
            else:
                res = f"({fst_render} {self.snd._render_with(visited)[1:-1]})"
        else:
            res = f"({fst_render} . {self.snd._render_with(visited)})"
        visited.remove(self)
        return res

    def evaluate(self, env):
        trace.push(self)
        ensure_list(self, nullable=True)
        assert isinstance(self.snd, (Nil, Pair))
        return Transition(
            ResolveOpCtrl(env, self.fst), 
            (TracePopFrame(), OperatorFrame(env, tuple(list_to_python_list(self.snd))))
        )

    @staticmethod
    def ensure_pair(val: DataType) -> Pair:
        if not isinstance(val, Pair):
            raise TypeMismatch("pair", val)
        return val

    def set_fst(self, val: DataType):
        if self.immutable:
            raise Immutable(self)
        self.fst = val

    def set_snd(self, val: DataType):
        if self.immutable:
            raise Immutable(self)
        self.snd = val

    def eqv_key(self):
        return ("pair", id(self))

    def _do_equal(self, other, seen):
        if not isinstance(other, Pair):
            return False
        a, b = self, other
        while isinstance(a, Pair) and isinstance(b, Pair):
            if a is b:
                return True
            key = (id(a), id(b))
            if key in seen:
                return True
            seen.add(key)
            if not a.fst._do_equal(b.fst, seen):
                return False
            a, b = a.snd, b.snd
        return a._do_equal(b, seen)


class Nil(SelfEvaluating):
    TYPENAME = "nil"
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if getattr(self, "_initialized", False):
            return
        self._initialized = True

    def render(self):
        return "()"

    def eqv_key(self):
        return ("nil",)


def make_list(lst: Sequence[DataType], *, immutable: bool = False) -> Pair | Nil:
    acc = Nil()
    for v in reversed(lst):
        acc = Pair(v, acc, immutable=immutable)
    return acc

def make_list_except_end(lst: list[DataType], *, end: DataType = Nil(), immutable: bool = False) -> Pair | DataType:
    acc = end
    for v in reversed(lst):
        acc = Pair(v, acc, immutable=immutable)
    return acc

def is_list(val: DataType) -> bool:
    if not isinstance(val, (Nil, Pair)):
        return False
    cur = val
    visited = set()
    while not isinstance(cur, Nil):
        if not isinstance(cur, Pair):
            return False
        if cur in visited:
            return False
        visited.add(cur)
        cur = cur.snd
    return True

def ensure_list(val: DataType, *, nullable) -> Pair | Nil:
    matched = True
    if not is_list(val):
        matched = False
    elif isinstance(val, Nil) and not nullable:
        matched = False
    
    if not matched:
        raise TypeMismatch("list" if nullable else "non-empty list", val)
    return cast(Pair | Nil, val)

def list_to_python_list(scheme_list: Pair | Nil) -> list[DataType]:
    assert isinstance(scheme_list, Nil) or is_list(scheme_list)
    cur = scheme_list
    res = []
    while not isinstance(cur, Nil):
        res.append(cast(Pair, cur).fst)
        cur = cast(Pair, cur).snd
    return res


class Vector(DataType):
    TYPENAME = "vector"
    def __init__(self, vector: list[DataType | None], *, immutable=False):
        self._stored: list[DataType | None] = vector
        self.immutable = immutable

    def render(self) -> str:
        return self._render_with(set())

    def _render_with(self, visited: set) -> str:
        if any(e is None for e in self._stored):
            return "#<include-uninitialized>"
        if self in visited:
            return "#<cycle>"
        visited.add(self)
        rendered = []
        for e in self._stored:
            assert e is not None
            rendered.append(e._render_with(visited))
        visited.remove(self)
        return f"#({' '.join(rendered)})"

    def evaluate(self, env):
        raise VectorNotEvaluable(self)

    @classmethod
    def literal(cls, vector: list[DataType]):
        return cls(cast(list[DataType | None], vector), immutable=True)

    @classmethod
    def make_vector(cls, length: int, fill: DataType | None) -> Vector:
        return cls([fill] * length)

    def ref(self, k: int) -> DataType:
        if not 0 <= k < len(self._stored):
            raise InvalidValue("index must be a non-negative integer and be less than length")
        res = self._stored[k]
        if res is None:
            raise AccessToUninitialized
        return res

    def set(self, k: int, obj: DataType):
        if not 0 <= k < len(self._stored):
            raise InvalidValue("index must be a non-negative integer and be less than length")
        if self.immutable:
            raise Immutable(self)
        self._stored[k] = obj

    def __len__(self) -> int:
        return len(self._stored)

    @staticmethod
    def ensure_vector(val: DataType) -> Vector:
        if not isinstance(val, Vector):
            raise TypeMismatch("vector", val)
        return val

    def eqv_key(self) -> tuple:
        return ("vector", id(self))

    def fill(self, val: DataType):
        if self.immutable:
            raise Immutable(self)
        for i in range(len(self._stored)):
            self._stored[i] = val

    def _do_equal(self, other, seen):
        if not isinstance(other, Vector):
            return False
        if self is other:
            return True
        if len(self) != len(other):
            return False
        key = (id(self), id(other))
        if key in seen:
            return True
        seen.add(key)
        for k in range(len(self)):
            x = self.ref(k)
            y = other.ref(k)
            if not x._do_equal(y, seen):
                return False
        return True

    def to_python_list(self) -> list[DataType | None]:
        return self._stored[:]
