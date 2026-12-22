from ..datatypes import DataType
from ..datatypes.applicable import Procedure
from ..datatypes.container import make_list
from ..environment import Environment
from ..exception import ArityError


BUILTIN_CATALOG: dict[str, DataType] = {}

def bind_builtin(name, val: DataType, *, table=BUILTIN_CATALOG):
    table[name] = val

def builtin_proc(name, min_args, max_args, *, table=BUILTIN_CATALOG):
    def reg(fn):
        bind_builtin(name, _BuiltinProcedure(name, fn, min_args, max_args), table=table)
        return fn
    return reg

def load_builtins(bind_to_env: Environment, *, table=BUILTIN_CATALOG):
    """Caller ensure defining all builtins before call."""
    for k, v in table.items():
        bind_to_env.bind_value(k, v)


class _BuiltinProcedure(Procedure):
    def __init__(self, name, fn, min_args: int = 0, max_args: int | None = 0):
        self.name = name
        self.fn = fn
        self.min_args: int = min_args
        self.max_args: int | None = max_args

    def apply(self, env, arguments: list[DataType]):
        if len(arguments) < self.min_args or (self.max_args is not None and len(arguments) > self.max_args):
            raise ArityError((self.min_args, self.max_args), len(arguments), self.name)
        return self.fn(env, *arguments)

    def render(self) -> str:
        return f"#<builtin-proc {self.name}>"


from . import equivalence, number, container, text, boolean, control, math, io, meta
