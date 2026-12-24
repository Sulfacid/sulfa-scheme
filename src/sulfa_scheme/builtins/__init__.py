from ..datatypes import DataType
from ..datatypes.applicable import NativeProcedure
from ..environment import Environment


BUILTIN_CATALOG: dict[str, DataType] = {}

def bind_builtin(name, val: DataType, *, table=BUILTIN_CATALOG):
    table[name] = val

def builtin_proc(name, min_args, max_args, *, table=BUILTIN_CATALOG, returns_transition=False, aliases=()):
    def reg(fn):
        proc = _BuiltinProcedure(name, fn, min_args, max_args, fn_returns_transition=returns_transition)
        bind_builtin(name, proc, table=table)
        for alias in aliases:
            bind_builtin(alias, proc, table=table)
        return fn
    return reg

def load_builtins(bind_to_env: Environment, *, table=BUILTIN_CATALOG):
    """Caller ensure defining all builtins before call."""
    for k, v in table.items():
        bind_to_env.bind_value(k, v)


class _BuiltinProcedure(NativeProcedure):
    def render(self) -> str:
        return f"#<builtin-proc {self.name}>"


from . import equivalence, number, container, text, boolean, control, math, io, meta
