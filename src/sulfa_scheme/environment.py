from __future__ import annotations
from .exception import ReadOnlyEnvironment
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Binding:
    kind: Literal["value", "syntax"]
    value: object


class Environment:
    def __init__(self, parent: Environment | None, *, is_scope_top=False):
        self.parent: Environment | None = parent
        self.table: dict[str, Binding] = {}
        self._readonly = False
        self._is_scope_top = is_scope_top

    def lookup(self, name: str) -> Binding | None:
        if name in self.table:
            return self.table[name]
        if self.parent is not None:
            return self.parent.lookup(name)
        return None

    def bind_value(self, name: str, value):
        self.ensure_not_readonly()
        self.table[name] = Binding("value", value)

    def bind_syntax(self, name: str, syntax):
        self.ensure_not_readonly()
        self.table[name] = Binding("syntax", syntax)

    def where(self, name: str) -> Environment | None:
        b = self.table.get(name)
        if b is not None:
            return self if b.kind == "value" else None
        if self.parent is not None:
            return self.parent.where(name)
        return None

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
