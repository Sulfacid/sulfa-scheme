from __future__ import annotations
from . import DataType, equal
from .invokable import Invokable
from .number import Number
from .boolean import Boolean
from .text import Symbol, Character, String
from .container import Pair, Nil, Vector, make_list_except_end
from .convert import vector2list
from ..environment import Environment, TAG_GEN
from ..evaluator.core import Transition
from ..exception import InvalidForm

from typing import Sequence, Literal, cast, Any
from dataclasses import dataclass



@dataclass(frozen=True)
class SyntaxPattern:
    kind: Literal["identifier", "constant", "vector", "list"]
    value: str | DataType | list[SyntaxPattern]
    ellipsis: bool = False
    is_rest: bool = False

    @classmethod
    def identifier(cls, value: str, ellipsis: bool=False, is_rest: bool=False):
        return cls("identifier", value, ellipsis, is_rest)

    @classmethod
    def constant(cls, value: DataType, ellipsis: bool=False, is_rest: bool=False):
        return cls("constant", value, ellipsis, is_rest)

    @classmethod
    def vector(cls, value: list[SyntaxPattern], ellipsis: bool=False, is_rest: bool=False):
        return cls("vector", value, ellipsis, is_rest)

    @classmethod
    def list(cls, value: list[SyntaxPattern], ellipsis: bool=False, is_rest: bool=False):
        return cls("list", value, ellipsis, is_rest)

    def convert_to_is_rest(self) -> SyntaxPattern:
        return SyntaxPattern(self.kind, self.value, self.ellipsis, True)

    def convert_to_ellipsis(self) -> SyntaxPattern:
        return SyntaxPattern(self.kind, self.value, True, self.is_rest)


class _LiteralMatcher:
    def __init__(self, literals: Sequence[Symbol], env: Environment, def_env: Environment):
        self.table = {literal.name: literal for literal in literals}
        self.env = env
        self.def_env = def_env

    def is_literal(self, name: str) -> bool:
        return name in self.table

    def match(self, input: DataType, name: str) -> bool:
        if not isinstance(input, Symbol) or input.name != name:
            return False
        literal = self.table[name]
        literal_found = self.def_env.find_binding(literal.idkey())
        input_found = self.env.find_binding(input.idkey())
        if literal_found is None and input_found is None:
            return True
        if literal_found is None or input_found is None:
            return False
        return literal_found[0] is input_found[0] and literal_found[1] == input_found[1]


class SyntaxRule:
    def __init__(self, patterns: Sequence[SyntaxPattern], template: DataType):
        """Caller ensures patterns valid."""
        self.patterns = patterns
        self.template = template
        self.depths: dict[str, int] = {}
        self._collect_depths(self.patterns, 0, self.depths)

    @classmethod
    def from_raw(cls, pattern_pair_snd: DataType, template: DataType, literals: frozenset[str] = frozenset()):
        if isinstance(pattern_pair_snd, (Nil, Pair)):
            patterns = cls._parse_patterns(pattern_pair_snd, set(), literals)
        else:
            patterns = [cls._parse_one_pattern(pattern_pair_snd, set(), literals).convert_to_is_rest()]
        return cls(patterns, template)

    @classmethod
    def _parse_patterns(cls, raw: DataType, seen_name: set[str], literals: frozenset[str] = frozenset()) -> list[SyntaxPattern]:
        res: list[SyntaxPattern] = []
        has_ellipsis = False
        while not isinstance(raw, Nil):
            if has_ellipsis:
                raise InvalidForm("unexpected ellipsis")
            assert isinstance(raw, Pair)
            pattern = raw.fst
            if isinstance(pattern, Symbol) and pattern.name == "...":
                if not res:
                    raise InvalidForm("unexpected ellipsis")
                res[-1] = res[-1].convert_to_ellipsis()
                has_ellipsis = True
            else:
                res.append(cls._parse_one_pattern(pattern, seen_name, literals))
            if not isinstance(raw.snd, (Nil, Pair)):
                if has_ellipsis:
                    raise InvalidForm("unexpected ellipsis")
                res.append(cls._parse_one_pattern(raw.snd, seen_name, literals).convert_to_is_rest())
                break
            raw = raw.snd
        return res

    @classmethod
    def _parse_one_pattern(cls, raw, seen_name: set[str], literals: frozenset[str] = frozenset()) -> SyntaxPattern:
        if isinstance(raw, Symbol):
            if raw.name == "...":
                raise InvalidForm("unexpected ellipsis")
            if raw.name not in literals:
                if raw.name in seen_name:
                    raise InvalidForm("duplicate symbol patterns")
                seen_name.add(raw.name)
            return SyntaxPattern.identifier(raw.name)
        elif isinstance(raw, (Nil, Boolean, Character, Number, String)):
            return SyntaxPattern.constant(raw)
        elif isinstance(raw, Pair):
            return SyntaxPattern.list(cls._parse_patterns(raw, seen_name, literals))
        elif isinstance(raw, Vector):
            return SyntaxPattern.vector(cls._parse_patterns(vector2list(raw), seen_name, literals))
        else:
            raise InvalidForm(f"unexpected pattern {raw.render()}")

    @classmethod
    def _collect_depths(cls, patterns: Sequence[SyntaxPattern], depth: int, depths: dict[str, int]) -> None:
        for pattern in patterns:
            current = depth + (1 if pattern.ellipsis else 0)
            if pattern.kind == "identifier":
                depths[cast(str, pattern.value)] = current
            elif pattern.kind in ("list", "vector"):
                assert isinstance(pattern.value, list)
                cls._collect_depths(pattern.value, current, depths)

    def expand(self, literals: Sequence[Symbol], input: Pair | Nil, env: Environment, def_env: Environment) -> DataType | None:
        pattern_identifier_table: dict[str, Any] = {}
        matcher = _LiteralMatcher(literals, env, def_env)
        if not self._match(matcher, self.patterns, input, pattern_identifier_table):
            return None
        return self._do_expand(pattern_identifier_table, TAG_GEN.fresh_macro())

    def _do_expand(self, table: dict[str, Any], macro_tag: int) -> DataType:
        return self._instantiate(self.template, table, (), macro_tag)

    def _instantiate(self, template: DataType, table: dict[str, Any], index: tuple[int, ...], macro_tag: int) -> DataType:
        if isinstance(template, Symbol):
            if template.name in table:
                depth = self.depths[template.name]
                if len(index) < depth:
                    raise InvalidForm(f"pattern variable {template.name} needs more ellipses")
                value: Any = table[template.name]
                for idx in index[:depth]:
                    value = value[idx]
                return cast(DataType, value)
            if template.name == "...":
                raise InvalidForm("unexpected ellipsis")
            return Symbol(template.name, tags=template.tags | {macro_tag})
        if isinstance(template, Pair):
            return self._instantiate_pair(template, table, index, macro_tag)
        if isinstance(template, Vector):
            return self._instantiate_vector(template, table, index, macro_tag)
        return template

    def _instantiate_pair(self, template: Pair, table: dict[str, Any], index: tuple[int, ...], macro_tag: int) -> DataType:
        elements: list[DataType] = []
        current: DataType = template
        while isinstance(current, Pair):
            elements.append(current.fst)
            current = current.snd
        result = self._instantiate_sequence(elements, table, index, macro_tag)
        new_tail = current if isinstance(current, Nil) else self._instantiate(current, table, index, macro_tag)
        return make_list_except_end(result, end=new_tail, immutable=True)

    def _instantiate_vector(self, template: Vector, table: dict[str, Any], index: tuple[int, ...], macro_tag: int) -> DataType:
        stored = template.to_python_list()
        if any(element is None for element in stored):
            return template
        result = self._instantiate_sequence(cast(list[DataType], stored), table, index, macro_tag)
        return Vector.literal(result)

    def _instantiate_sequence(self, elements: Sequence[DataType], table: dict[str, Any], index: tuple[int, ...], macro_tag: int) -> list[DataType]:
        result: list[DataType] = []
        i = 0
        while i < len(elements):
            element = elements[i]
            if i + 1 < len(elements):
                last = elements[i + 1]
                if isinstance(last, Symbol) and last.name == "...":
                    result.extend(self._instantiate_ellipsis(element, table, index, macro_tag))
                    i += 2
                    continue
            result.append(self._instantiate(element, table, index, macro_tag))
            i += 1
        return result

    def _instantiate_ellipsis(self, template: DataType, table: dict[str, Any], index: tuple[int, ...], macro_tag: int) -> list[DataType]:
        names = self._template_vars(template, table)
        drivers = [name for name in names if self.depths[name] > len(index)]
        if not drivers:
            raise InvalidForm("ellipsis without pattern variable")
        counts: set[int] = set()
        for name in drivers:
            value: Any = table[name]
            for idx in index:
                value = value[idx]
            counts.add(len(value))
        if len(counts) != 1:
            raise InvalidForm("ellipsis pattern variable lengths do not match")
        count = counts.pop()
        return [self._instantiate(template, table, index + (i,), macro_tag) for i in range(count)]

    @classmethod
    def _template_vars(cls, template: DataType, table: dict[str, Any], out: list[str] | None = None) -> list[str]:
        if out is None:
            out = []
        if isinstance(template, Symbol):
            if template.name in table and template.name not in out:
                out.append(template.name)
        elif isinstance(template, Pair):
            cls._template_vars(template.fst, table, out)
            cls._template_vars(template.snd, table, out)
        elif isinstance(template, Vector):
            for element in template.to_python_list():
                if element is not None:
                    cls._template_vars(element, table, out)
        return out

    @classmethod
    def _match(cls, matcher: _LiteralMatcher, patterns: Sequence[SyntaxPattern], input: Pair | Nil, table: dict[str, Any]) -> bool:
        result = cls._match_patterns(matcher, patterns, input)
        if result is None:
            return False
        table.update(result)
        return True

    @classmethod
    def _match_patterns(cls, matcher: _LiteralMatcher, patterns: Sequence[SyntaxPattern], input: DataType) -> dict[str, Any] | None:
        bindings: dict[str, Any] = {}
        current = input
        for pattern in patterns:
            if pattern.ellipsis:
                parts = cls._split_input(current)
                if parts is None:
                    return None
                items, tail = parts
                if not isinstance(tail, Nil):
                    return None
                names = cls._pattern_var_names(pattern, matcher)
                collected: dict[str, list[Any]] = {name: [] for name in names}
                for item in items:
                    iteration = cls._match_one(matcher, pattern, item)
                    if iteration is None:
                        return None
                    for name in names:
                        collected[name].append(iteration[name])
                bindings.update(collected)
                current = Nil()
            elif pattern.is_rest:
                iteration = cls._match_one(matcher, pattern, current)
                if iteration is None:
                    return None
                bindings.update(iteration)
                current = Nil()
            else:
                if not isinstance(current, Pair):
                    return None
                iteration = cls._match_one(matcher, pattern, current.fst)
                if iteration is None:
                    return None
                bindings.update(iteration)
                current = current.snd
        if not isinstance(current, Nil):
            return None
        return bindings

    @classmethod
    def _match_one(cls, matcher: _LiteralMatcher, pattern: SyntaxPattern, input: DataType) -> dict[str, Any] | None:
        if pattern.kind == "constant":
            assert isinstance(pattern.value, DataType)
            if not equal(pattern.value, input):
                return None
            return {}
        if pattern.kind == "identifier":
            assert isinstance(pattern.value, str)
            if matcher.is_literal(pattern.value):
                return {} if matcher.match(input, pattern.value) else None
            return {pattern.value: input}
        if pattern.kind == "list":
            if not isinstance(input, (Pair, Nil)):
                return None
            assert isinstance(pattern.value, list)
            return cls._match_patterns(matcher, pattern.value, input)
        if not isinstance(input, Vector):
            return None
        assert isinstance(pattern.value, list)
        return cls._match_patterns(matcher, pattern.value, vector2list(input))

    @staticmethod
    def _split_input(input: DataType) -> tuple[list[DataType], DataType] | None:
        if isinstance(input, Nil):
            return [], input
        if not isinstance(input, Pair):
            return None
        items: list[DataType] = []
        current: DataType = input
        while isinstance(current, Pair):
            items.append(current.fst)
            current = current.snd
        return items, current

    @classmethod
    def _pattern_var_names(cls, pattern: SyntaxPattern, matcher: _LiteralMatcher) -> list[str]:
        if pattern.kind == "identifier":
            name = cast(str, pattern.value)
            if not matcher.is_literal(name):
                return [name]
            return []
        if pattern.kind in ("list", "vector"):
            assert isinstance(pattern.value, list)
            names: list[str] = []
            for child in pattern.value:
                names.extend(cls._pattern_var_names(child, matcher))
            return names
        return []

    def render_patterns(self) -> str:
        return self._do_render_patterns(self.patterns)

    @classmethod
    def _do_render_patterns(cls, patterns: Sequence[SyntaxPattern]) -> str:
        res = " "
        for p in patterns:
            if p.is_rest:
                res += ". "
            if p.kind == "identifier":
                assert isinstance(p.value, str)
                res += p.value
            elif p.kind == "constant":
                assert isinstance(p.value, DataType)
                res += p.value.render()
            else:
                assert isinstance(p.value, list)
                res += "(" if p.kind == "list" else "#("
                res += cls._do_render_patterns(p.value).strip()
                res += ")"
            if p.ellipsis:
                res += " ..."
            res += " "
        return res.strip()
                    


class SyntaxTransformer(Invokable):
    TYPENAME = "syntax-transformer"

    def __init__(self, env: Environment, name: str, literals: Sequence[Symbol], rules: Sequence[SyntaxRule]):
        self.env = env
        self.name = name
        self.literals = tuple(literals)
        self.rules = tuple(rules)

    def invoke(self, env, operands: DataType):
        assert isinstance(operands, (Pair, Nil))
        expansion = None
        for rule in self.rules:
            expansion = rule.expand(self.literals, operands, env, self.env)
            if expansion is not None:
                break
        if expansion is None:
            raise InvalidForm(f"no matched patterns for {self.name}")
        return Transition.eval(env, expansion)

    def render(self) -> str:
        return f"#<syntax-transformer {self.name}>"

    def help_info(self, name):
        lines = []
        if self.literals:
            lines.append(f"rules: (with aux-keywords {", ".join([f"\"{l.render()}\"" for l in self.literals])})")
        else:
            lines.append("rules:")
        for rule in self.rules:
            form = f"({(name + ' ' + rule.render_patterns()).strip()})"
            lines.append(f"- {form}")
        return "\n".join(lines)
