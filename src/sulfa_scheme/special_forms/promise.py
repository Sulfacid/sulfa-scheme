from . import special_form, ensure_arity
from ..environment import Environment
from ..datatypes import DataType
from ..datatypes.promise import Promise
from ..evaluator.core import Transition


from typing import Sequence


@special_form("delay")
def _sf_delay(env: Environment, ops: Sequence[DataType]) -> Transition:
    return Transition.one_value(Promise(env, ensure_arity(1, 1, ops, "delay")[0]))
