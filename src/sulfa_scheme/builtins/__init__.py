from ..datatypes import DataType
from ..datatypes.invokable import NativeProcedure
from ..environment import Environment, IdentifierKey


BUILTIN_CATALOG: dict[str, tuple[DataType, str | None]] = {}

def bind_builtin(name: str, val: DataType, *, table: dict[str, tuple[DataType, str | None]]=BUILTIN_CATALOG, doc: str | None=None):
    table[name] = (val, doc)

def builtin_proc(name: str, min_args: int, max_args: int | None, *, table: dict[str, tuple[DataType, str | None]]=BUILTIN_CATALOG, 
                 returns_transition=False, aliases=(), display_params: tuple[str, ...] | None=None, doc: str | None=None):
    def reg(fn):
        proc = _BuiltinProcedure(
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


class _BuiltinProcedure(NativeProcedure):
    TYPENAME = "builtin-procedure"

    def __init__(self, name: str, fn, min_args: int = 0, max_args: int | None = 0, *, fn_returns_transition: bool = False,
                 display_params: tuple[str, ...] | None=None):
        super().__init__(name, fn, min_args, max_args, fn_returns_transition=fn_returns_transition)
        self.display_params = display_params

    def render(self) -> str:
        return f"#<builtin-proc {self.name}>"

    def help_info(self, name):
        lines = []
        if self.display_params is not None:
            lines.append(f"signature: ({" ".join((name,) + self.display_params)})")
        else:
            lines.append(f"arity: {self._arity_text()}") 
        return "\n".join(lines)

    def _arity_text(self):
        if self.max_args is None:
            return f"{self.min_args} or more"
        elif self.min_args < self.max_args:
            return f"{self.min_args} to {self.max_args}"
        return str(self.min_args)


from . import equivalence, number, container, text, boolean, control, math, io, meta
