from __future__ import annotations
from .exception import ReadOnlyEnvironment
from dataclasses import dataclass
from typing import Literal
from itertools import count


class _TagGen:
    def __init__(self):
        self._counter = count(1)
        self.macro_tags: set[int] = set()
    def fresh(self) -> int:
        return next(self._counter)
    def fresh_macro(self) -> int:
        tag = next(self._counter)
        self.macro_tags.add(tag)
        return tag


TAG_GEN = _TagGen()


@dataclass(frozen=True)
class Binding:
    kind: Literal["value", "syntax"]
    value: object
    doc: str | None = None


@dataclass(frozen=True)
class IdentifierKey:
    name: str
    tags: frozenset[int]

    def __hash__(self):
        return hash((self.name, self.tags))

    @classmethod
    def base(cls, name: str) -> IdentifierKey:
        return cls(name, frozenset())


class Environment:
    def __init__(self, parent: Environment | None, *, is_scope_top=False):
        self.parent: Environment | None = parent
        self.table: dict[IdentifierKey, Binding] = {}
        self._by_name: dict[str, list[IdentifierKey]] = {}
        self._readonly = False
        self._is_scope_top = is_scope_top

    @staticmethod
    def _key_score(key: IdentifierKey) -> int:
        return len(key.tags)

    def _find_by_name(self, name: str) -> tuple[Environment, IdentifierKey, Binding] | None:
        env: Environment | None = self
        while env is not None:
            candidates = [key for key in env._by_name.get(name, ()) if not (key.tags & TAG_GEN.macro_tags)]
            if candidates:
                candidate = max(candidates, key=lambda k: len(k.tags))
                return env, candidate, env.table[candidate]
            env = env.parent
        return None

    def find_binding(self, key: IdentifierKey) -> tuple[Environment, IdentifierKey, Binding] | None:
        # Identifiers without any tag (eval data, string->symbol, ...) are context-free:
        # resolve them by name in the current environment, like before hygiene tagging.
        if not key.tags:
            return self._find_by_name(key.name)
        best = None
        env: Environment | None = self
        depth = 0
        while env is not None:
            for candidate in env._by_name.get(key.name, ()):
                if candidate.tags <= key.tags:
                    score = (self._key_score(candidate), -depth)
                    if best is None or score > best[0]:
                        best = (score, env, candidate, env.table[candidate])
            env = env.parent
            depth += 1
        if best is None:
            return None
        return best[1], best[2], best[3]

    def lookup(self, key: IdentifierKey) -> Binding | None:
        found = self.find_binding(key)
        return None if found is None else found[2]

    def bind(self, key: IdentifierKey, value, *, kind: Literal["value", "syntax"], doc: str | None=None):
        self.ensure_not_readonly()
        self._bind(key, Binding(kind, value, doc))

    def update_value(self, key: IdentifierKey, value):
        self.ensure_not_readonly()
        old = self.table.get(key)
        doc = old.doc if old is not None else None
        self._bind(key, Binding("value", value, doc))

    def _bind(self, key: IdentifierKey, binding: Binding):
        self.table[key] = binding
        keys = self._by_name.get(key.name)
        if keys is None:
            self._by_name[key.name] = [key]
        elif key not in keys:
            keys.append(key)

    def where(self, key: IdentifierKey) -> Environment | None:
        found = self.find_binding(key)
        if found is None:
            return None
        env, _, b = found
        return env if b.kind == "value" else None

    def ambient_tags(self) -> frozenset[int]:
        tags: set[int] = set()
        env: Environment | None = self
        while env is not None:
            for key in env.table:
                tags.update(key.tags)
            env = env.parent
        return frozenset(tags)

    def ensure_not_readonly(self):
        if self._readonly:
            raise ReadOnlyEnvironment

    def freeze(self):
        self._readonly = True

    def root(self):
        res = self
        while res.parent is not None:
            res = res.parent
        return res

    def scope_top(self):
        res = self
        while not res._is_scope_top:
            assert res.parent is not None
            res = res.parent
        return res
