from . import special_form, ensure_arity
from ..environment import Environment
from ..datatypes import DataType
from ..datatypes.promise import Promise
from ..evaluator.core import Transition


from typing import Sequence


@special_form("delay", doc=
    "(delay expr)\n"
    "\n"
    "Return a promise that evaluates `expr` when it is forced.\n"
    "The value of `expr` is computed at most once, the first time the promise is forced,\n"
    "and is cached for later forces.\n"
    "Use `force` to obtain the value of the promise.")
def _sf_delay(env: Environment, ops: Sequence[DataType]) -> Transition:
    return Transition.one_value(Promise(env, ensure_arity(1, 1, ops, "delay")[0]))
