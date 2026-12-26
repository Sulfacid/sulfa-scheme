from . import special_form, ensure_arity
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


@special_form("help")
def _sf_help(env: Environment, ops: Sequence[DataType]):
    ensure_arity(1, 1, ops, "help")
    target = Symbol.ensure_symbol(ops[0])
    b = env.lookup(target.idkey())
    if b is None:
        raise UnknownIdentifier(target.name)
    else:
        res = target.render()
        value = cast(DataType, b.value)
        lines = [f"type: {value.TYPENAME}"]
        info = value.help_info(target.name)
        if info.strip():
            lines.append("")
            info_lines = info.strip().splitlines()
            for info_line in info_lines:
                lines.append(info_line)
        if b.doc is not None and b.doc.strip():
            lines.append("")
            doc_lines = b.doc.strip().splitlines()
            for doc_line in doc_lines:
                lines.append(doc_line)
        for line in lines:
            res += "\n  " + line
    io_context.write_current_output("\n" + res + "\n\n")
    return Transition.one_value(Unspecified())
