from __future__ import annotations
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Binding:
    kind: Literal["value", "syntax"]
    value: object


class Environment:
    def __init__(self, parent: Environment | None):
        self.parent: Environment | None = parent
        self.table: dict[str, Binding] = {}

    def lookup(self, name: str) -> Binding | None:
        if name in self.table:
            return self.table[name]
        if self.parent is not None:
            return self.parent.lookup(name)
        return None

    def bind_value(self, name: str, value):
        self.table[name] = Binding("value", value)

    def bind_syntax(self, name: str, syntax):
        self.table[name] = Binding("syntax", syntax)

    def where(self, name: str) -> Environment | None:
        b = self.table.get(name)
        if b is not None:
            return self if b.kind == "value" else None
        if self.parent is not None:
            return self.parent.where(name)
        return None
