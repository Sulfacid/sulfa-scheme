from . import special_form, ensure_arity
from ..evaluator.core import KontFrame, Transition, ValueCtrl, EvalCtrl
from ..datatypes import DataType, Unspecified
from ..datatypes.container import Pair, Nil, make_list
from ..datatypes.text import Symbol
from ..datatypes.applicable import LambdaProcedure, Macro
from ..environment import Environment
from ..exception import InvalidForm, UnknownIdentifier


from typing import Sequence, cast


class _DefineSetFrame(KontFrame):
    def __init__(self, env: Environment, name: str):
        self.env = env
        self.name = name

    def resume(self, value) -> Transition:
        self.env.bind_value(self.name, value)
        return Transition.one_value(Unspecified())


def _make_lambda_ctrl(env, params, body) -> ValueCtrl:
    ensure_arity(2, None, (params, *body), "lambda")
    if not isinstance(params, (Pair, Nil, Symbol)):
        raise InvalidForm("invalid signature")

    return ValueCtrl.one(LambdaProcedure(params, cast(Pair, make_list(body)), env))


@special_form("define")
def _sf_define(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(2, None, ops, "define")
    sign = ops[0]
    if isinstance(sign, Pair):
        name = Symbol.ensure_symbol(sign.fst).name
        return Transition(
            _make_lambda_ctrl(env, sign.snd, ops[1:]),
            (_DefineSetFrame(env, name), )\
        )
    else:
        ensure_arity(2, 2, ops, "define")
        name = Symbol.ensure_symbol(sign).name
        expr = ops[1]
        return Transition(
            EvalCtrl(env, expr),
            (_DefineSetFrame(env, name), )
        )


@special_form("define-macro")
def _sf_define_macro(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(2, None, ops, "define-macro")
    sign = ops[0]
    if not isinstance(sign, Pair):
        raise InvalidForm("invalid signature")
    if not isinstance(sign.snd, (Pair, Nil, Symbol)):
        raise InvalidForm("invalid signature")
    name = Symbol.ensure_symbol(sign.fst).name
    macro = Macro(sign.snd, cast(Pair, make_list(ops[1:])), env)
    return Transition(
        ValueCtrl.one(macro),
        (_DefineSetFrame(env, name), )
    )


@special_form("lambda")
def _sf_lambda(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(2, None, ops, "lambda")
    return Transition(
        _make_lambda_ctrl(env, ops[0], ops[1:]),
        ()
    )


@special_form("set!")
def _sf_set(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(2, 2, ops, "set!")
    var = Symbol.ensure_symbol(ops[0])
    bind_env = env.where(var.name)
    if bind_env is None:
        raise UnknownIdentifier(var.name)
    bind_env.ensure_not_readonly()
    return Transition(
        EvalCtrl(env, ops[1]),
        (_DefineSetFrame(bind_env, var.name), )
    )
