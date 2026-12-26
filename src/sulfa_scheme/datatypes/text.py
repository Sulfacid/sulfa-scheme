from __future__ import annotations
from . import DataType, SelfEvaluating
from ..exception import TypeMismatch, AccessToUninitialized, Immutable, UnknownIdentifier, InvalidValue
from ..evaluator.core import Transition
from ..environment import IdentifierKey


from typing import cast


class Symbol(DataType):
    TYPENAME = "symbol"

    def __init__(self, name: str, *, tags: frozenset[int] = frozenset()):
        self.name: str = name
        self.tags = tags

    def render(self):
        return self.name

    def evaluate(self, env):
        b = env.lookup(self.idkey())
        if b is None or b.kind != "value":
            raise UnknownIdentifier(self.name)
        return Transition.one_value(cast(DataType, b.value))

    def resolve_operator(self, env):
        b = env.lookup(self.idkey())
        if b is None:
            raise UnknownIdentifier(self.name)
        return Transition.one_value(cast(DataType, b.value))

    def __hash__(self):
        return hash(self.name)

    def eqv_key(self) -> tuple:
        return ("symbol", self.name)

    def eq_key(self) -> tuple:
        return ("symbol", self.name)

    def idkey(self) -> IdentifierKey:
        return IdentifierKey(self.name, self.tags)

    @staticmethod
    def ensure_symbol(val: DataType) -> Symbol:
        if not isinstance(val, Symbol):
            raise TypeMismatch("symbol", val)
        return val

    def __eq__(self, other) -> bool:
        if not isinstance(other, Symbol):
            return NotImplemented
        return self.name == other.name

    def _do_equal(self, other, seen):
        if not isinstance(other, Symbol):
            return False
        return self.eqv_key() == other.eqv_key()


class Character(SelfEvaluating):
    def __init__(self, val: str):
        assert len(val) == 1
        self.val: str = val

    def render(self) -> str:
        char = self.val
        if self.val == ' ':
            char = "space"
        elif self.val == '\n':
            char = "newline"
        return f"#\\{char}"

    def display(self) -> str:
        return self.val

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
    def ensure_char(val: DataType) -> Character:
        if not isinstance(val, Character):
            raise TypeMismatch("character", val)
        return val

    def upcase(self) -> Character:
        return Character(_simple_upper(self.val))

    def downcase(self) -> Character:
        return Character(_simple_lower(self.val))

    def fold(self) -> Character:
        return Character(_fold_char(self.val))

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

    def eqv_key(self):
        return ("character", self.val)

    def _do_equal(self, other, seen):
        if not isinstance(other, Character):
            return False
        return self.eqv_key() == other.eqv_key()


class String(SelfEvaluating):
    TYPENAME = "string"
    def __init__(self, content, *, immutable=False):
        self.stored: list[str | None] = list(content)
        self.immutable = immutable
    
    def render(self):
        if any(e is None for e in self.stored):
            return "#<include-uninitialized>"
        content = self.content()
        escaped = content.replace("\\", "\\\\").replace("\"", "\\\"").replace("\n", "\\n")
        return f'"{escaped}"'

    def display(self) -> str:
        return self.content()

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
    def ensure_string(val: DataType) -> String:
        if not isinstance(val, String):
            raise TypeMismatch("string", val)
        return val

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
            raise InvalidValue("index must be a non-negative integer and be less than length")
        char = self.stored[k]
        if char is None:
            raise AccessToUninitialized
        return Character(char)

    def set(self, k: int, char: Character):
        if not 0 <= k < len(self.stored):
            raise InvalidValue("index must be a non-negative integer and be less than length")
        if self.immutable:
            raise Immutable(self)
        self.stored[k] = char.val

    def fill(self, char: Character):
        if self.immutable:
            raise Immutable(self)
        for i in range(len(self.stored)):
            self.stored[i] = char.val

    def sub(self, start, end) -> String:
        if not 0 <= start <= end <= len(self.stored):
            raise InvalidValue("not a valid range [start, end)")
        substr = self.stored[start:end]
        if any(e is None for e in substr):
            raise AccessToUninitialized
        return String.make_string_from_chars(cast(list[str], substr))

    def fold(self) -> String:
        return String(_fold_string(self.content()), immutable=self.immutable)

    def eqv_key(self):
        return ("string", id(self))

    def _do_equal(self, other, seen):
        if not isinstance(other, String):
            return False
        if len(self) != len(other):
            return False
        for k in range(len(self)):
            c1 = self.ref(k).val
            c2 = other.ref(k).val
            if c1 != c2:
                return False
        return True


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
