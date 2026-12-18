from ..datatypes import DataType
from ..datatypes.applicable import Procedure
from ..datatypes.container import make_list
from ..environment import Environment
from ..exception import ArityError


BUILTIN_TABLE: dict[str, DataType] = {}

def bind_builtin(name, val: DataType):
    BUILTIN_TABLE[name] = val

def builtin_proc(name, min_args, max_args):
    def reg(fn):
        bind_builtin(name, _BuiltinProcedure(name, fn, min_args, max_args))
        return fn
    return reg

def load_builtins(bind_to_env: Environment):
    """Caller ensure defining all builtins before call."""
    for k, v in BUILTIN_TABLE.items():
        bind_to_env.bind_value(k, v)


class _BuiltinProcedure(Procedure):
    def __init__(self, name, fn, min_args: int = 0, max_args: int | None = 0):
        self.name = name
        self.fn = fn
        self.min_args: int = min_args
        self.max_args: int | None = max_args

    def apply(self, env, arguments: list[DataType]) -> DataType:
        if len(arguments) < self.min_args or (self.max_args is not None and len(arguments) > self.max_args):
            raise ArityError((self.min_args, self.max_args), len(arguments), make_list(arguments))
        return self.fn(env, *arguments)

    def render(self) -> str:
        return f"#[{self.name}]"


from . import equivalence, number, container, text, boolean, control, math, io
