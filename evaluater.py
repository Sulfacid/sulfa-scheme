from abc import ABC, abstractmethod
from typing import cast, Callable
from exception import (UnknownIdentifier, ArityError, NotCallable, NonSymbol, InvalidSignature, 
                       ZeroDivision, TypeMismatch, Immutable, AccessToUninitialized, VectorEvaluate, OutOfRange)
from fractions import Fraction
import math


# ====== Env ======

class Environment:
    def __init__(self, parent: Environment | None):
        self.parent: Environment | None = parent
        self.table: dict[str, Value] = {}

    def lookup(self, name: str):
        if name in self.table:
            return self.table[name]
        elif self.parent is not None:
            return self.parent.lookup(name)
        else:
            raise UnknownIdentifier(name)

    def bind(self, name: str, value: Value):
        self.table[name] = value

    def has(self, name: str):
        return name in self.table

    @staticmethod
    def where(env: Environment, name: str):
        if env.has(name):
            return env
        elif env.parent is not None:
            return Environment.where(env.parent, name)
        else:
            raise UnknownIdentifier(name)


# ====== Value ======


class Value(ABC):
    TYPENAME: str = ""

    @abstractmethod
    def _render(self) -> str:
        pass

    def _render_with(self, visited: set) -> str:
        return self._render()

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

    def __hash__(self):
        return hash(self.name)

    @staticmethod
    def ensure_symbol(val: Value) -> Symbol:
        if not isinstance(val, Symbol):
            raise NonSymbol(val)
        return val

    def to_string(self) -> String:
        return String.literal(self.name)

    def __eq__(self, other) -> bool:
        if not isinstance(other, Symbol):
            return NotImplemented
        return self.to_string() == other.to_string()


class SelfEvaluating(Value):
    def _evaluate(self, env):
        return self


class Number(SelfEvaluating):
    TYPENAME = "number"

    def __init__(self, real: Fraction | float, imag: Fraction | float = Fraction(0)):
        if isinstance(real, int):
            real = Fraction(real)
        if isinstance(imag, int):
            imag = Fraction(imag)
        if imag == 0:
            if isinstance(real, float) or isinstance(imag, float):
                real = float(real)
            imag = Fraction(0)
        self.real: Fraction | float = real
        self.imag: Fraction | float = imag

    @classmethod
    def Integer(cls, integer: int, exact=True) -> Number:
        return cls(Fraction(integer) if exact else float(integer))

    @staticmethod
    def _render_part(part) -> str:
        if isinstance(part, Fraction):
            if part.denominator == 1:
                return str(part.numerator)
            return f"{part.numerator}/{part.denominator}"
        return str(part)

    def _render(self):
        # TODO inf and nan
        real_part = self._render_part(self.real)
        if isinstance(self.imag, Fraction) and self.imag == 0:
            return real_part

        infix = '+' if self.imag >= 0 else '-'
        return f"{real_part}{infix}{self._render_part(abs(self.imag))}i"

    def is_exact(self):
        return isinstance(self.real, Fraction) and isinstance(self.imag, Fraction)

    def is_real(self) -> bool:
        return self.imag == 0

    def is_integer(self) -> bool:
        return self.is_real() and self == self.round()

    @staticmethod
    def ensure_number(val: Value) -> Number:
        if not isinstance(val, Number):
            raise TypeMismatch("number", val)
        return val

    @staticmethod
    def ensure_real(val: Value) -> Number:
        try:
            val = Number.ensure_number(val)
        except TypeMismatch:
            raise TypeMismatch("real", val)
        if not val.is_real():
            raise TypeMismatch("real", val)
        return val

    @staticmethod
    def ensure_integer(val: Value) -> Number:
        try:
            val = Number.ensure_real(val)
        except TypeMismatch:
            raise TypeMismatch("integer", val)
        if not val.is_integer():
            raise TypeMismatch("integer", val)
        return val

    @staticmethod
    def to_exact(num: Number) -> Number:
        if num.is_exact():
            return num
        return Number(Fraction(num.real), Fraction(num.imag))

    @staticmethod
    def to_inexact(num: Number) -> Number:
        if not num.is_exact():
            return num
        if num.is_real():
            return Number(float(num.real), Fraction(0))
        else:
            return Number(float(num.real), float(num.imag))

    def __eq__(self, other) -> bool:
        if not isinstance(other, Number):
            return NotImplemented
        return self.real == other.real and self.imag == other.imag

    def __lt__(self, other) -> bool:
        if not isinstance(other, Number):
            return NotImplemented
        Number.ensure_real(self)
        Number.ensure_real(other)
        return self.real < other.real

    def __le__(self, other) -> bool:
        return self == other or self < other

    def __gt__(self, other) -> bool:
        return not self <= other

    def __ge__(self, other) -> bool:
        return not self < other

    def __hash__(self):
        return hash((self.real, self.imag))

    def is_even(self):
        Number.ensure_integer(self)
        return self.real % 2 == 0

    def is_odd(self):
        return not self.is_even()

    def __add__(self, other):
        return Number(self.real + other.real, self.imag + other.imag)

    def __mul__(self, other):
        return Number(
            self.real * other.real - self.imag * other.imag, 
            self.real * other.imag + self.imag * other.real
        )

    def __sub__(self, other):
        return Number(self.real - other.real, self.imag - other.imag)

    def __truediv__(self, other):
        den = (other.real * other.real + other.imag * other.imag)
        if den == 0:
            raise ZeroDivision
        return Number(
            (self.real * other.real + self.imag * other.imag) / den,
            (self.imag * other.real - self.real * other.imag) / den,
        )

    def __neg__(self):
        return Number.Integer(0) - self

    def abs(self) -> Number:
        Number.ensure_real(self)
        if self < Number.Integer(0):
            return -self
        return self

    def round(self) -> Number:
        Number.ensure_real(self)
        return Number.Integer(round(self.real), self.is_exact())

    def floor(self) -> Number:
        Number.ensure_real(self)
        return Number.Integer(math.floor(self.real), self.is_exact())

    def ceil(self) -> Number:
        Number.ensure_real(self)
        return Number.Integer(math.ceil(self.real), self.is_exact())

    def trunc(self) -> Number:
        Number.ensure_real(self)
        return Number.Integer(math.trunc(self.real), self.is_exact())

    def qrm(self, other) -> tuple[Number, Number, Number]:
        Number.ensure_integer(self)
        Number.ensure_integer(other)
        quotient: Number = self / other
        zero = Number.Integer(0, self.is_exact() and other.is_exact())
        if quotient.is_integer():
            return quotient, zero, zero
        quotient = quotient.trunc()
        flag = self - quotient * other
        if (self > zero) == (other > zero):
            return quotient, flag, flag
        else:
            return quotient, flag, flag + other

    def to_char(self) -> Character:
        k = int(Number.ensure_integer(self).real)
        try:
            res = chr(k)
        except ValueError:
            raise TypeMismatch("char-able integer", self)
        return Character(res)

    @staticmethod
    def gcd(*numbers: Number) -> Number:
        if not numbers:
            return Number.Integer(0)
        lst = [Number.ensure_integer(n) for n in numbers]
        res = math.gcd(*[int(n.real) for n in lst])
        return Number.Integer(res, all(n.is_exact() for n in lst))

    @staticmethod
    def lcm(*numbers: Number) -> Number:
        if not numbers:
            return Number.Integer(1)
        lst = [Number.ensure_integer(n) for n in numbers]
        res = math.lcm(*[int(n.real) for n in lst])
        return Number.Integer(res, all(n.is_exact() for n in lst))

    def numerator(self) -> Number:
        Number.ensure_real(self)
        return Number.Integer(Fraction(self.real).numerator, self.is_exact())

    def denominator(self) -> Number:
        Number.ensure_real(self)
        return Number.Integer(Fraction(self.real).denominator, self.is_exact())

    def rationalize(self, tolerance: Number) -> Number:
        Number.ensure_real(self)
        Number.ensure_real(tolerance)
        if tolerance < Number.Integer(0):
            raise TypeMismatch("non-negative real", tolerance)
        res_exact = self.is_exact() and tolerance.is_exact()
        xr = self.real if isinstance(self.real, Fraction) else Fraction(self.real)
        yr = tolerance.real if isinstance(tolerance.real, Fraction) else Fraction(tolerance.real)
        res = _simplest_rational(xr - yr, xr + yr)
        return Number(res if res_exact else float(res))


def _simplest_rational(lo: Fraction, hi: Fraction) -> Fraction:
    if lo > hi:
        lo, hi = hi, lo
    if lo == hi:
        return lo
    if lo <= 0 <= hi:
        return Fraction(0)
    if hi < 0:
        return -_simplest_rational(-hi, -lo)

    n = lo.numerator // lo.denominator
    if lo == n:
        return Fraction(n)
    if hi >= n + 1:
        return Fraction(n + 1)

    # n < lo <= hi < n + 1
    # r = n + 1/t
    # [1/(hi-n), 1/(lo-n)]
    return Fraction(n) + 1 / _simplest_rational(
        1 / (hi - n), 1 / (lo - n)
    )



class Boolean(SelfEvaluating):
    TYPENAME = "boolean"
    _instance = {}

    def __new__(cls, val: bool):
        if val not in cls._instance:
            cls._instance[val] = super().__new__(cls)
        return cls._instance[val]
    
    def __init__(self, val: bool):
        if getattr(self, "_initialized", False):
            return
        self._initialized = True
        self.val: bool = val

    def _render(self) -> str:
        return "#t" if self.val else "#f"

    @staticmethod
    def predicate(value: Value):
        return not isinstance(value, Boolean) or value.val

    def __hash__(self):
        return hash(self.val)


class Character(SelfEvaluating):
    def __init__(self, val: str):
        assert len(val) == 1
        self.val: str = val

    def _render(self) -> str:
        char = self.val
        if self.val == ' ':
            char = "space"
        elif self.val == '\n':
            char = "newline"
        return f"#\\{char}"

    def __hash__(self):
        return hash(self.val)

    def __eq__(self, other):
        if not isinstance(other, Character):
            return NotImplemented
        return self.val == other.val

    def __lt__(self, other) -> bool:
        if not isinstance(other, Character):
            return NotImplemented
        return self.val < other.val

    def __le__(self, other) -> bool:
        return self == other or self < other

    def __gt__(self, other) -> bool:
        return not self <= other

    def __ge__(self, other) -> bool:
        return not self < other

    @staticmethod
    def ensure_char(val: Value) -> Character:
        if not isinstance(val, Character):
            raise TypeMismatch("character", val)
        return val

    def upcase(self) -> Character:
        return Character(_simple_upper(self.val))

    def downcase(self) -> Character:
        return Character(_simple_lower(self.val))

    def fold(self) -> Character:
        return Character(_fold_char(self.val))

    def to_int(self) -> Number:
        return Number.Integer(ord(self.val))

    def is_alpha(self) -> bool:
        return self.val.isalpha()

    def is_numeric(self) -> bool:
        return self.val.isdigit()

    def is_whitespace(self) -> bool:
        return self.val.isspace()

    def is_upper(self) -> bool:
        return self.val.isupper()

    def is_lower(self) -> bool:
        return self.val.islower()


class Vector(Value):
    TYPENAME = "vector"
    def __init__(self, vector: list[Value | None], *, immutable=False):
        self.stored: list[Value | None] = vector
        self.immutable = immutable

    def _render(self) -> str:
        return self._render_with(set())

    def _render_with(self, visited: set) -> str:
        if any(e is None for e in self.stored):
            return "#<include-uninitialized>"
        if self in visited:
            return "#<cycle>"
        visited.add(self)
        rendered = []
        for e in self.stored:
            assert e is not None
            rendered.append(e._render_with(visited))
        visited.remove(self)
        return f"#({' '.join(rendered)})"

    def _evaluate(self, env) -> Value:
        raise VectorEvaluate(self)

    @classmethod
    def literal(cls, vector: list[Value]):
        return cls(cast(list[Value | None], vector), immutable=True)

    @classmethod
    def make_vector(cls, length: int, fill: Value | None) -> Vector:
        return cls([fill] * length)

    def ref(self, k: int) -> Value:
        if not 0 <= k < len(self.stored):
            raise OutOfRange(0, len(self.stored) - 1, k)
        res = self.stored[k]
        if res is None:
            raise AccessToUninitialized
        return res

    def set(self, k: int, obj: Value):
        if not 0 <= k < len(self.stored):
            raise OutOfRange(0, len(self.stored) - 1, k)
        if self.immutable:
            raise Immutable(self)
        self.stored[k] = obj

    def to_list(self) -> Pair | Nil:
        if any(e is None for e in self.stored):
            raise AccessToUninitialized
        return make_list(cast(list[Value], self.stored))

    def __len__(self) -> int:
        return len(self.stored)

    @staticmethod
    def ensure_vector(val: Value) -> Vector:
        if not isinstance(val, Vector):
            raise TypeMismatch("vector", val)
        return val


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

    def _render(self):
        return "()"


class Unspecified(SelfEvaluating):
    TYPENAME = "unspecified"
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if getattr(self, "_initialized", False):
            return
        self._initialized = True

    def _render(self):
        return "#<unspecified>"


class Pair(Value):
    TYPENAME = "pair"
    def __init__(self, fst: Value, snd: Value, *, immutable: bool = False):
        self.fst = fst
        self.snd = snd
        self.immutable = immutable

    def _render(self):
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

    def _evaluate(self, env):
        ensure_list(self, nullable=True)
        if isinstance(self.fst, Symbol):
            form = SPECIALFORM_TABLE.get(self.fst.name)
            if form is not None:
                return form(env, self.snd)
        assert isinstance(self.snd, (Nil, Pair))
        operator = scheme_evaluate(env, self.fst)
        if not isinstance(operator, Procedure):
            raise NotCallable(operator)
        args = [scheme_evaluate(env, e) for e in to_python_list(self.snd)]
        return scheme_apply(env, operator, args)

    @staticmethod
    def ensure_pair(val: Value) -> Pair:
        if not isinstance(val, Pair):
            raise TypeMismatch("pair", val)
        return val

    def set_fst(self, val: Value):
        if self.immutable:
            raise Immutable(self)
        self.fst = val

    def set_snd(self, val: Value):
        if self.immutable:
            raise Immutable(self)
        self.snd = val


def make_list(lst: list[Value], *, immutable: bool = False) -> Pair | Nil:
    acc = Nil()
    for v in reversed(lst):
        acc = Pair(v, acc, immutable=immutable)
    return acc

def make_list_except_end(lst: list[Value], *, end: Value = Nil(), immutable: bool = False) -> Pair | Value:
    acc = end
    for v in reversed(lst):
        acc = Pair(v, acc, immutable=immutable)
    return acc

def is_list(val: Value) -> bool:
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

def ensure_list(val: Value, *, nullable) -> Pair | Nil:
    matched = True
    if not is_list(val):
        matched = False
    elif isinstance(val, Nil) and not nullable:
        matched = False
    
    if not matched:
        raise TypeMismatch("list" if nullable else "non-empty list", val)
    return cast(Pair | Nil, val)

def list_to_string(lst) -> String:
    """caller ensure_list before call"""
    chars: list[str] = []
    while not isinstance(lst, Nil):
        chars.append(Character.ensure_char(lst.fst).val)
        lst = lst.snd
    return String.make_string_from_chars(chars)

def list_to_vector(lst) -> Vector:
    """caller ensure_list before call"""
    vals = []
    while not isinstance(lst, Nil):
        vals.append(lst.fst)
        lst = lst.snd
    return Vector(vals)

def to_python_list(scheme_list: Pair | Nil) -> list[Value]:
    assert isinstance(scheme_list, Nil) or is_list(scheme_list)
    cur = scheme_list
    res = []
    while not isinstance(cur, Nil):
        res.append(cast(Pair, cur).fst)
        cur = cast(Pair, cur).snd
    return res


class String(SelfEvaluating):
    TYPENAME = "string"
    def __init__(self, content, *, immutable=False):
        self.stored: list[str | None] = list(content)
        self.immutable = immutable
    
    def _render(self):
        if any(e is None for e in self.stored):
            return "#<include-uninitialized>"
        content = self.content()
        return f"\"{content.replace("\\", "\\\\").replace("\"", "\\\"").replace("\n", "\\n")}\""

    def __hash__(self):
        return hash(tuple(self.stored))

    def __eq__(self, other):
        if not isinstance(other, String):
            return NotImplemented
        return self.content() == other.content()
    
    def __lt__(self, other) -> bool:
        if not isinstance(other, String):
            return NotImplemented
        return self.content() < other.content()

    def __le__(self, other) -> bool:
        return self == other or self < other

    def __gt__(self, other) -> bool:
        return not self <= other

    def __ge__(self, other) -> bool:
        return not self < other

    @staticmethod
    def ensure_string(val: Value) -> String:
        if not isinstance(val, String):
            raise TypeMismatch("string", val)
        return val

    def to_symbol(self) -> Symbol:
        return Symbol(self.content())

    def content(self) -> str:
        if any(e is None for e in self.stored):
            raise AccessToUninitialized
        return ''.join(cast(list[str], self.stored))

    @classmethod
    def literal(cls, content: str):
        return cls(list(content), immutable=True)

    @classmethod
    def make_string(cls, length: int, char: str | None):
        assert length >= 0 and (char is None or len(char) == 1)
        return cls([char] * length)

    @classmethod
    def make_string_from_chars(cls, chars: list[str]):
        assert all(len(c) == 1 for c in chars)
        return cls(chars)

    def __len__(self):
        return len(self.stored)

    def ref(self, k: int) -> Character:
        if not 0 <= k < len(self.stored):
            raise OutOfRange(0, len(self.stored) - 1, k)
        char = self.stored[k]
        if char is None:
            raise AccessToUninitialized
        return Character(char)

    def set(self, k: int, char: Character):
        if not 0 <= k < len(self.stored):
            raise OutOfRange(0, len(self.stored) - 1, k)
        if self.immutable:
            raise Immutable(self)
        self.stored[k] = char.val

    def fill(self, char: Character):
        if self.immutable:
            raise Immutable(self)
        for i in range(len(self.stored)):
            self.stored[i] = char.val

    def sub(self, start, end) -> String:
        if not 0 <= start <= len(self.stored):
            raise OutOfRange(0, len(self.stored), start)
        if not 0 <= end <= len(self.stored):
            raise OutOfRange(0, len(self.stored), end)
        if not start <= end:
            raise OutOfRange(start, None, end)
        substr = self.stored[start:end]
        if any(e is None for e in substr):
            raise AccessToUninitialized
        return String.make_string_from_chars(cast(list[str], substr))

    def fold(self) -> String:
        return String(_fold_string(self.content()), immutable=self.immutable)

    def to_list(self) -> Pair | Nil:
        res = Nil()
        res_cur: Pair | None = None
        for k in range(len(self)):
            c = self.ref(k)
            if isinstance(res, Nil):
                res = Pair(c, Nil())
                res_cur = res
            else:
                assert res_cur is not None
                res_cur.snd = Pair(c, Nil())
                res_cur = res_cur.snd
        return res


def _simple_upper(c: str) -> str:
    r = c.upper()
    return r if len(r) == 1 else c

def _simple_lower(c: str) -> str:
    r = c.lower()
    return r if len(r) == 1 else c

def _fold_char(c: str) -> str:
    r = c.casefold()
    return r if len(r) == 1 else c

def _fold_string(s: str) -> str:
    return ''.join(_fold_char(c) for c in s)

def _map_string(s: str, fn) -> str:
    return ''.join(fn(c) for c in s)


class Procedure(SelfEvaluating):
    TYPENAME = "procedure"
    def __init__(self, parameters: Pair | Nil | Symbol, body: Pair, parent_env: Environment):
        self.parameters: list[str] = []
        self.param_rest: str | None = None
        if isinstance(parameters, Symbol):
            self.param_rest = parameters.name
        else:
            cur = parameters
            seen_name = set()
            while not isinstance(cur, Nil):
                symbol = Symbol.ensure_symbol(cur.fst)
                if symbol.name in seen_name:
                    raise InvalidSignature("duplicate parameters")
                seen_name.add(symbol.name)
                self.parameters.append(symbol.name)

                if not isinstance(cur.snd, (Nil, Pair)):
                    rest_symbol = Symbol.ensure_symbol(cur.snd)
                    if rest_symbol.name in seen_name:
                        raise InvalidSignature("duplicate parameters")
                    self.param_rest = rest_symbol.name
                    break
                cur = cur.snd
        self.body: Pair = body
        self.parent_env: Environment = parent_env

    def _apply(self, env, arguments: list[Value]) -> Value:
        new_env = Environment(self.parent_env)
        if len(self.parameters) > len(arguments) or \
            self.param_rest is None and len(self.parameters) < len(arguments):
            raise ArityError(len(self.parameters), len(arguments))
        
        for p, a in zip(self.parameters, arguments[:len(self.parameters)]):
            new_env.bind(p, a)

        if self.param_rest is not None:
            new_env.bind(self.param_rest, make_list(arguments[len(self.parameters):]))
        
        return scheme_evaluate_seq(new_env, to_python_list(self.body))


class LambdaProcedure(Procedure):
    def _render(self):
        if self.parameters and self.param_rest:
            params = f"({' '.join(self.parameters)} . {self.param_rest})"
        elif self.param_rest:
            params = self.param_rest
        else:
            params = f"({' '.join(self.parameters)})"
        return f"(lambda {params} {self.body._render()[1:-1]})"


SPECIALFORM_TABLE = {}

def special_form(name):
    def reg(fn):
        SPECIALFORM_TABLE[name] = fn
        return fn
    return reg

class BuiltinProcedure(Procedure):
    def __init__(self, name, fn: Callable[[Environment, Value], Value], min_args: int = 0, max_args: int | None = 0):
        self.name = name
        self.fn = fn
        self.min_args: int = min_args
        self.max_args: int | None = max_args

    def _apply(self, env, arguments: list[Value]) -> Value:
        if len(arguments) < self.min_args:
            raise ArityError(self.min_args, len(arguments))
        if self.max_args is not None and len(arguments) > self.max_args:
            raise ArityError(self.max_args, len(arguments))
        return self.fn(env, *arguments)

    def _render(self) -> str:
        return f"#[{self.name}]"


BUILTIN_TABLE: dict[str, Value] = {}

def bind_builtin(name, val: Value):
    BUILTIN_TABLE[name] = val

def builtin_proc(name, min_args, max_args):
    def reg(fn):
        bind_builtin(name, BuiltinProcedure(name, fn, min_args, max_args))
        return fn
    return reg

# def find_builtin(name) -> Value | None:
#     """check if exists before call"""
#     return BUILTIN_TABLE[name]

# def has_builtin(name) -> bool:
#     return name in BUILTIN_TABLE


def eqv(val1: Value, val2: Value) -> Boolean:
    ii = isinstance
    if type(val1) != type(val2):
        return Boolean(False)
    
    if ii(val1, Boolean):
        return Boolean(val1.val == cast(Boolean, val2).val)
    if ii(val1, Symbol):
        return Boolean(val1.to_string() == cast(Symbol, val2).to_string())
    if ii(val1, Number):
        return Boolean(val1 == val2 and val1.is_exact() == cast(Number, val2).is_exact())
    if ii(val1, Character):
        return Boolean(val1 == val2)
    if ii(val1, Nil):
        return Boolean(True)
    if ii(val1, (Pair, Vector, String)):
        return Boolean(val1 is val2)
    if ii(val1, Procedure):
        return Boolean(val1 is val2)
    
    return Boolean(val1 is val2)


# ====== API ======

def scheme_evaluate(env: Environment, val: Value) -> Value:
    return val._evaluate(env)


def scheme_apply(env: Environment, procedure: Procedure, arguments: list[Value]) -> Value:
    return procedure._apply(env, arguments)


def scheme_render(val: Value) -> str:
    return val._render()


def scheme_evaluate_seq(env: Environment, lst: list[Value], empty_val: Value=Unspecified()) -> Value:
    if not lst:
        return empty_val
    return [scheme_evaluate(env, e) for e in lst][-1]