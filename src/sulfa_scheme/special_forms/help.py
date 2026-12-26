from . import special_form, ensure_arity, AUXILIARY_KEYWORDS
from .. import io_context
from ..evaluator.core import Transition
from ..datatypes import DataType, Unspecified
from ..datatypes.text import Symbol
from ..datatypes.invokable import Invokable, LambdaProcedure, NativeProcedure
from ..datatypes.syntax import SyntaxTransformer
from ..environment import Environment
from ..exception import UnknownIdentifier


from typing import Sequence, cast


def _lambda_signature(name: str, proc: LambdaProcedure):
    params = [p.name for p in proc.parameters]
    if proc.param_rest is not None:
        params.append(".")
        params.append(proc.param_rest.name)
    if not params:
        return f"({name})"
    return f"({name} {' '.join(params)})"


@special_form("help", doc=
    "(help name)\n"
    "\n"
    "Display information about the binding of `name` in the current environment.\n"
    "Shows the type of the bound value, its signature or arity when available, and its documentation.\n"
    "Writes the output to the current output port and returns an unspecified value.")
def _sf_help(env: Environment, ops: Sequence[DataType]):
    ensure_arity(1, 1, ops, "help")
    target = Symbol.ensure_symbol(ops[0])
    res = target.render()
    b = env.lookup(target.idkey())
    if b is None:
        doc = AUXILIARY_KEYWORDS.get(target.name)
        if doc is None:
            raise UnknownIdentifier(target.name)
        lines = ["type: special-form-aux-keyword"]
    else:
        value = cast(DataType, b.value)
        lines = [f"type: {value.TYPENAME}"]
        info = value.help_info(target.name)
        if info.strip():
            lines.append("")
            lines.extend(info.strip().splitlines())
        doc = b.doc
    if doc is not None and doc.strip():
        lines.append("")
        lines.extend(doc.strip().splitlines())
    for line in lines:
        res += "\n  " + line
    io_context.write_current_output("\n" + res + "\n\n")
    return Transition.one_value(Unspecified())
