from . import special_form, ensure_arity
from ..datatypes import DataType, Unspecified
from ..environment import Environment
from ..evaluator.core import Transition, make_seq_transition


from typing import Sequence


@special_form("begin", doc=
    "(begin expr ...)\n"
    "\n"
    "Evaluate `expr ...` in order from left to right.\n"
    "Return the value of the last `expr`.")
def _sf_begin(env: Environment, ops: Sequence[DataType]) -> Transition:
    return make_seq_transition(
        env,
        ensure_arity(1, None, ops, "begin"),
        Unspecified()
    )
