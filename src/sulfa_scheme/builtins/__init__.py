from ..datatypes import DataType
from ..datatypes.invokable import NativeProcedure
from ..environment import Environment, IdentifierKey


BUILTIN_CATALOG: dict[str, DataType] = {}

def bind_builtin(name: str, val: DataType, *, table: dict[str, DataType]=BUILTIN_CATALOG):
    table[name] = val

def builtin_proc(name: str, min_args: int, max_args: int | None, *, table: dict[str, DataType]=BUILTIN_CATALOG, returns_transition=False, aliases=()):
    def reg(fn):
        proc = _BuiltinProcedure(name, fn, min_args, max_args, fn_returns_transition=returns_transition)
        bind_builtin(name, proc, table=table)
        for alias in aliases:
            bind_builtin(alias, proc, table=table)
        return fn
    return reg

def load_builtins(bind_to_env: Environment, *, table: dict[str, DataType]=BUILTIN_CATALOG):
    """Caller ensure defining all builtins before call."""
    for k, v in table.items():
        bind_to_env.bind_value(IdentifierKey.base(k), v)


class _BuiltinProcedure(NativeProcedure):
    def render(self) -> str:
        return f"#<builtin-proc {self.name}>"


from . import equivalence, number, container, text, boolean, control, math, io, meta
