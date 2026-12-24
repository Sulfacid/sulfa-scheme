from ..datatypes import DataType
from ..datatypes.applicable import Procedure
from ..evaluator.core import Transition
from ..environment import Environment
from ..exception import ArityError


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


class _BuiltinProcedure(Procedure):
    def __init__(self, name, fn, min_args: int = 0, max_args: int | None = 0, *, fn_returns_transition=False):
        self.name = name
        self.fn = fn
        self.min_args: int = min_args
        self.max_args: int | None = max_args
        self.fn_returns_transition = fn_returns_transition

    def apply(self, env, arguments):
        if len(arguments) < self.min_args or (self.max_args is not None and len(arguments) > self.max_args):
            raise ArityError((self.min_args, self.max_args), len(arguments), self.name)
        if self.fn_returns_transition:
            return self.fn(env, *arguments)
        return Transition.value(self.fn(env, *arguments))

    def render(self) -> str:
        return f"#<builtin-proc {self.name}>"


from . import equivalence, number, container, text, boolean, control, math, io, meta
