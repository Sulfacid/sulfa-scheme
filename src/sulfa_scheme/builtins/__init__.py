from ..datatypes import DataType
from ..datatypes.invokable import NativeProcedure
from ..environment import Environment, IdentifierKey


BUILTIN_CATALOG: dict[str, tuple[DataType, str | None]] = {}

def bind_builtin(name: str, val: DataType, *, table: dict[str, tuple[DataType, str | None]]=BUILTIN_CATALOG, doc: str | None=None):
    table[name] = (val, doc)

def builtin_proc(name: str, min_args: int, max_args: int | None, *, table: dict[str, tuple[DataType, str | None]]=BUILTIN_CATALOG, 
                 returns_transition=False, aliases=(), display_params: tuple[str, ...] | None=None, doc: str | None=None):
    def reg(fn):
        proc = NativeProcedure(
            name, fn, min_args, max_args, 
            fn_returns_transition=returns_transition,
            display_params=display_params
        )
        bind_builtin(name, proc, table=table, doc=doc)
        for alias in aliases:
            bind_builtin(alias, proc, table=table, doc=doc)
        return fn
    return reg

def load_builtins(bind_to_env: Environment, *, table: dict[str, tuple[DataType, str | None]]=BUILTIN_CATALOG):
    """Caller ensure defining all builtins before call."""
    for k, v in table.items():
        bind_to_env.bind(IdentifierKey.base(k), v[0], kind="value", doc=v[1])


from . import equivalence, number, container, text, boolean, control, math, io, meta
