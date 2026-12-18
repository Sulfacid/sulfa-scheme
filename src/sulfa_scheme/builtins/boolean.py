from . import builtin_proc
from ..datatypes.boolean import Boolean


@builtin_proc("boolean?", 1, 1)
def _builtin_is_boolean(env, op) -> Boolean:
    return Boolean(isinstance(op, Boolean))

@builtin_proc("not", 1, 1)
def _builtin_not(env, op) -> Boolean:
    return Boolean(not Boolean.predicate(op))