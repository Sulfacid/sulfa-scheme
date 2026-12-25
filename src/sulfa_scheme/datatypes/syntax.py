from __future__ import annotations
from . import DataType, equal
from .invokable import Invokable
from .number import Number
from .boolean import Boolean
from .text import Symbol, Character, String
from .container import Pair, Nil, Vector, is_list
from .convert import vector2list
from ..environment import Environment
from ..exception import InvalidForm

from typing import Sequence, Literal, cast
from dataclasses import dataclass



@dataclass(frozen=True)
class _SyntaxPattern:
    kind: Literal["identifier", "constant", "vector", "list"]
    value: str | DataType | list[_SyntaxPattern]
    ellipsis: bool = False
    is_rest: bool = False

    def make_is_rest(self) -> _SyntaxPattern:
        return _SyntaxPattern(self.kind, self.value, self.ellipsis, True)

    def make_ellipsis(self) -> _SyntaxPattern:
        return _SyntaxPattern(self.kind, self.value, True, self.is_rest)


class SyntaxRule:
    def __init__(self, pattern_raw: Pair, template: DataType):
        self.patterns = self._parse_patterns(pattern_raw.snd, set())
        self.template = template

    @classmethod
    def _parse_patterns(cls, raw: DataType, seen_name: set[str]) -> list[_SyntaxPattern]:
        res: list[_SyntaxPattern] = []
        has_ellipsis = False
        while not isinstance(raw, Nil):
            if has_ellipsis:
                raise InvalidForm("unexpected ellipsis")
            assert isinstance(raw, Pair)
            pattern = raw.fst
            if isinstance(pattern, Symbol) and pattern.name == "...":
                if not res:
                    raise InvalidForm("unexpected ellipsis")
                res[-1] = res[-1].make_ellipsis()
                has_ellipsis = True
            else:
                res.append(cls._parse_one_pattern(pattern, seen_name))
            if not isinstance(raw.snd, (Nil, Pair)):
                if has_ellipsis:
                    raise InvalidForm("unexpected ellipsis")
                res.append(cls._parse_one_pattern(raw.snd, seen_name).make_is_rest())
                break
            raw = raw.snd
        return res

    @classmethod
    def _parse_one_pattern(cls, raw, seen_name: set[str]) -> _SyntaxPattern:
        if isinstance(raw, Symbol):
            if raw.name == "...":
                raise InvalidForm("unexpected ellipsis")
            if raw.name in seen_name:
                raise InvalidForm("duplicate symbol patterns")
            seen_name.add(raw.name)
            return _SyntaxPattern("identifier", raw.name)
        elif isinstance(raw, (Nil, Boolean, Character, Number, String)):
            return _SyntaxPattern("constant", raw)
        elif isinstance(raw, Pair):
            return _SyntaxPattern("list", cls._parse_patterns(raw, seen_name))
        elif isinstance(raw, Vector):
            return _SyntaxPattern("vector", cls._parse_patterns(vector2list(raw), seen_name))
        else:
            raise InvalidForm(f"unexpected pattern {raw.render()}")

    def expand(self, literals: Sequence[str], input: Pair | Nil) -> DataType | None:
        pattern_identifier_table: dict[str, list[DataType] | DataType] = {}
        if not self._match(literals, self.patterns, input, pattern_identifier_table):
            return None
        # TODO

    def _do_expand(self):
        pass

    @classmethod
    def _match(cls, literals: Sequence[str], patterns: Sequence[_SyntaxPattern], input: Pair | Nil, table: dict) -> bool:
        it = iter(patterns)
        pattern = None
        while not isinstance(input, Nil):
            if pattern is None or not pattern.ellipsis:
                try:
                    pattern = next(it)
                except StopIteration:
                    return False
            if pattern.is_rest:
                if not cls._match_one(literals, pattern, input, table):
                    return False
                break
            else:
                current = input.fst
                if not cls._match_one(literals, pattern, current, table):
                    return False
            if not isinstance(input.snd, (Pair, Nil)):
                return False
            input = input.snd
        try:
            next(it)
            return False
        except StopIteration:
            return True

    @classmethod
    def _match_one(cls, literals: Sequence[str], pattern: _SyntaxPattern, input: DataType, table: dict) -> bool:
        if pattern.kind == "constant":
            assert isinstance(pattern.value, DataType)
            if not equal(pattern.value, input):
                return False
        elif pattern.kind == "identifier":
            assert isinstance(pattern.value, str)
            if pattern.value in literals:
                if not (isinstance(input, Symbol) and input.name == pattern.value):
                    return False
            else:
                if pattern.ellipsis:
                    if pattern.value not in table:
                        table[pattern.value] = []
                    table[pattern.value].append(input)
                else:
                    table[pattern.value] = input
        elif pattern.kind == "list":
            if not is_list(input):
                return False
            assert isinstance(input, (Nil, Pair))
            assert isinstance(pattern.value, list)
            return cls._match(literals, pattern.value, input, table)
        else:
            if not isinstance(input, Vector):
                return False
            assert isinstance(pattern.value, list)
            return cls._match(literals, pattern.value, vector2list(input), table)
        return True
                    


class SyntaxTransformer(Invokable):
    TYPENAME = "syntax-transformer"

    def __init__(self, env: Environment, name: str, literals: Sequence[str], rules: Sequence[SyntaxRule]):
        self.env = env
        self.name = name
        self.literals = tuple(literals)
        self.rules = tuple(rules)

    def invoke(self, env, operands: DataType):
        assert isinstance(operands, (Pair, Nil))
        expansion = None
        for rule in self.rules:
            expansion = rule.expand(self.literals, operands)
            if expansion is not None:
                break
        if expansion is None:
            raise InvalidForm(f"no matched patterns for {self.name}")
        # TODO
