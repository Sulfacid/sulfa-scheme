from . import special_form, ensure_arity
from ..evaluator.core import KontFrame, Transition, ValueCtrl, EvalCtrl
from ..datatypes import DataType, Unspecified
from ..datatypes.container import Pair, Nil, make_list
from ..datatypes.text import Symbol, String
from ..datatypes.convert import add_tags
from ..datatypes.invokable import LambdaProcedure
from ..environment import Environment, IdentifierKey, TAG_GEN
from ..exception import InvalidForm, UnknownIdentifier


from typing import Sequence, cast


class _DefineFrame(KontFrame):
    def __init__(self, env: Environment, key: IdentifierKey, doc: str | None=None):
        self.env = env
        self.key = key
        self.doc = doc

    def resume(self, value) -> Transition:
        self.env.bind(self.key, value, kind="value", doc=self.doc)
        return Transition.one_value(Unspecified())


def _make_lambda_ctrl(env, params, body) -> ValueCtrl:
    ensure_arity(2, None, (params, *body), "lambda")
    if not isinstance(params, (Pair, Nil, Symbol)):
        raise InvalidForm("invalid signature")

    tag = frozenset((TAG_GEN.fresh(),))
    return ValueCtrl.one(LambdaProcedure(
        cast(Pair | Nil | Symbol, add_tags(params, tag)),
        cast(Pair, make_list([add_tags(b, tag) for b in body])),
        env,
    ))


def _do_define(env: Environment, symbol: Symbol, expr: DataType, doc: str | None=None):
    key = symbol.idkey()
    return Transition(
        EvalCtrl(env, expr),
        (_DefineFrame(env, key, doc), )
    )


def _do_define_func(env: Environment, sign: Pair, body: Sequence[DataType], doc: str | None=None):
    key = Symbol.ensure_symbol(sign.fst).idkey()
    return Transition(
        _make_lambda_ctrl(env, sign.snd, body),
        (_DefineFrame(env, key, doc), )
    )


@special_form("define", doc="""""")
def _sf_define(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(2, None, ops, "define")
    sign = ops[0]
    if isinstance(sign, Pair):
        return _do_define_func(env, sign, ops[1:])
    else:
        ensure_arity(2, 2, ops, "define")
        return _do_define(env, Symbol.ensure_symbol(sign), ops[1])


@special_form("define/doc")
def _sf_define_w_doc(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(3, None, ops, "define/doc")
    sign = ops[0]
    doc = String.ensure_string(ops[1]).content()
    if isinstance(sign, Pair):
        return _do_define_func(env, sign, ops[2:], doc)
    else:
        ensure_arity(3, 3, ops, "define/doc")
        return _do_define(env, Symbol.ensure_symbol(sign), ops[2], doc)


# unhygienic

# @special_form("define-macro")
# def _sf_define_macro(env: Environment, ops: Sequence[DataType]) -> Transition:
#     ensure_arity(2, None, ops, "define-macro")
#     sign = ops[0]
#     if not isinstance(sign, Pair):
#         raise InvalidForm("invalid signature")
#     if not isinstance(sign.snd, (Pair, Nil, Symbol)):
#         raise InvalidForm("invalid signature")
#     key = Symbol.ensure_symbol(sign.fst).idkey()
#     macro = Macro(sign.snd, cast(Pair, make_list(ops[1:])), env)
#     return Transition(
#         ValueCtrl.one(macro),
#         (_DefineSetFrame(env, key), )
#     )


@special_form("lambda")
def _sf_lambda(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(2, None, ops, "lambda")
    return Transition(
        _make_lambda_ctrl(env, ops[0], ops[1:]),
        ()
    )


class _SetFrame(KontFrame):
    def __init__(self, env: Environment, key: IdentifierKey):
        self.env = env
        self.key = key

    def resume(self, value) -> Transition:
        self.env.update_value(self.key, value)
        return Transition.one_value(Unspecified())


@special_form("set!")
def _sf_set(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(2, 2, ops, "set!")
    var = Symbol.ensure_symbol(ops[0])
    found = env.find_binding(var.idkey())
    if found is None or found[2].kind != "value":
        raise UnknownIdentifier(var.name)
    bind_env, bind_key, _ = found
    bind_env.ensure_not_readonly()
    return Transition(
        EvalCtrl(env, ops[1]),
        (_SetFrame(bind_env, bind_key), )
    )
