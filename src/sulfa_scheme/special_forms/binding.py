from . import special_form, ensure_arity
from ..datatypes import DataType, Unspecified
from ..datatypes.text import Symbol
from ..datatypes.invokable import LambdaProcedure
from ..datatypes.container import list_to_python_list, ensure_list, make_list, Pair
from ..datatypes.convert import add_tags
from ..environment import Environment, IdentifierKey, TAG_GEN
from ..evaluator.core import Transition, KontFrame, make_seq_transition, EvalCtrl, InvokeCtrl
from ..exception import InvalidForm


from typing import Sequence, cast


class _LetFrame(KontFrame):
    def __init__(self, env: Environment, key: IdentifierKey | None,
                 done: tuple[tuple[IdentifierKey, DataType], ...], pending: tuple[tuple[IdentifierKey, DataType], ...], 
                 body: Sequence[DataType]):
        self.env = env
        self.key = key
        self.done = done
        self.pending = pending
        self.body = body

    def resume(self, value):
        assert self.key is not None
        done = self.done + ((self.key, value), )
        return self.next(done)

    def next(self, done):
        if self.pending:
            return Transition(
                EvalCtrl(self.env, self.pending[0][1]),
                (_LetFrame(self.env, self.pending[0][0], done, self.pending[1:], self.body), )
            )
        bound_env = Environment(self.env)
        for n, v in done:
            bound_env.bind(n, v, kind="value")
        return make_seq_transition(bound_env, self.body, Unspecified())


@special_form("let", doc=
    "(let ((var init) ...) body ...)\n"
    "(let name ((var init) ...) body ...)\n"
    "\n"
    "Evaluate each `init` in the current environment.\n"
    "Bind the `var`s to those values in a new environment.\n"
    "Evaluate `body ...` in order in that environment and return the value of the last one.\n"
    "In the second form, bind `name` to a procedure in that environment,\n"
    "whose parameters are the `var`s and whose body is `body ...`.\n"
    "Then call it with the values of the `init`s.\n"
    "This is the named `let` form, useful for iteration.")
def _sf_let(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(2, None, ops, "let")
    if isinstance(ops[0], Symbol):
        var = ops[0]
        ensure_arity(3, None, ops, "let")
        bindings = list_to_python_list(ensure_list(ops[1], nullable=True))
        body = list(ops[2:])
    else:
        var = None
        bindings = list_to_python_list(ensure_list(ops[0], nullable=True))
        body = list(ops[1:])
    tag = frozenset((TAG_GEN.fresh(),))
    seen_name = set()
    params = []
    args_unevaluated = []
    for binding_raw in bindings:
        binding = list_to_python_list(ensure_list(binding_raw, nullable=True))
        if len(binding) != 2:
            raise InvalidForm("binding must have a length of 2")
        symbol = Symbol.ensure_symbol(binding[0])
        if symbol.name in seen_name:
            raise InvalidForm("duplicate binding")
        seen_name.add(symbol.name)
        params.append(add_tags(symbol, tag))
        args_unevaluated.append(binding[1])
    body = [add_tags(b, tag) for b in body]
    if var is not None:
        new_env = Environment(env)
        proc = LambdaProcedure(
            make_list(params),
            cast(Pair, make_list(body)),
            new_env,
        )
        tagged_symbol = add_tags(var, tag)
        assert isinstance(tagged_symbol, Symbol)
        new_env.bind(tagged_symbol.idkey(), proc, kind="value")
        return Transition(InvokeCtrl(env, proc, make_list(args_unevaluated)), ())
    frm = _LetFrame(env, None, (), tuple((p.idkey(), a) for p, a in zip(params, args_unevaluated)), body)
    return frm.next(())


class _LetStarFrame(KontFrame):
    def __init__(self, env: Environment, key: IdentifierKey | None, pending: tuple[tuple[IdentifierKey, DataType], ...], body: Sequence[DataType]):
        self.env = env
        self.key = key
        self.pending = pending
        self.body = body

    def next(self) -> Transition:
        if self.pending:
            return Transition(
                EvalCtrl(self.env, self.pending[0][1]), 
                (_LetStarFrame(self.env, self.pending[0][0], self.pending[1:], self.body), )
            )
        return make_seq_transition(self.env, self.body, Unspecified())

    def resume(self, value):
        assert self.key is not None
        bound_env = Environment(self.env)
        bound_env.bind(self.key, value, kind="value")
        return _LetStarFrame(bound_env, None, self.pending, self.body).next()


@special_form("let*", doc=
    "(let* ((var init) ...) body ...)\n"
    "\n"
    "Like `let`, but evaluate the `init`s sequentially from left to right.\n"
    "Each `init` is evaluated in an environment where the preceding `var`s are already bound.\n"
    "Evaluate `body ...` in an environment where all `var`s are bound,\n"
    "and return the value of the last one.")
def _sf_letS(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(2, None, ops, "let*")
    bindings = list_to_python_list(ensure_list(ops[0], nullable=True))
    body = list(ops[1:])

    if not bindings:
        return make_seq_transition(Environment(env), body, Unspecified())

    pending = []
    accum_tags = frozenset()
    for binding_raw in bindings:
        binding = list_to_python_list(ensure_list(binding_raw, nullable=True))
        if len(binding) != 2:
            raise InvalidForm("binding must have a length of 2")
        symbol = Symbol.ensure_symbol(binding[0])
        init = add_tags(binding[1], accum_tags)
        accum_tags = accum_tags | {TAG_GEN.fresh()}
        tagged_symbol = add_tags(symbol, accum_tags)
        assert isinstance(tagged_symbol, Symbol)
        pending.append((tagged_symbol.idkey(), init))
    body = [add_tags(b, accum_tags) for b in body]
    frm = _LetStarFrame(env, None, tuple(pending), body)
    return frm.next()


class _Uninitialized(DataType):
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if getattr(self, "_initialized", False):
            return
        self._initialized = True

    def render(self) -> str:
        return ""
    
    def evaluate(self, env):
        raise InvalidForm("binding with an uninitialized variable")


class _UninitGuardEnv(Environment):
    def lookup(self, key: IdentifierKey):
        b = super().lookup(key)
        if b is not None and b.kind == "value" and isinstance(b.value, _Uninitialized):
            raise InvalidForm("binding with an uninitialized variable")
        return b

    def where(self, key: IdentifierKey):
        found = self.find_binding(key)
        if found is None:
            return None
        env, _, b = found
        if b.kind != "value":
            return None
        if isinstance(b.value, _Uninitialized):
            raise InvalidForm("binding with an uninitialized variable")
        return env


class _LetRecFrame(KontFrame):
    def __init__(self, bound_env: Environment, key: IdentifierKey | None,
                 done: tuple[tuple[IdentifierKey, DataType], ...], pending: tuple[tuple[IdentifierKey, DataType], ...], 
                 body: Sequence[DataType]):
        self.bound_env = bound_env
        self.key = key
        self.done = done
        self.pending = pending
        self.body = body

    def resume(self, value):
        assert self.key is not None
        done = self.done + ((self.key, value), )
        return self.next(done)

    def next(self, done):
        if self.pending:
            return Transition(
                EvalCtrl(self.bound_env, self.pending[0][1]),
                (_LetRecFrame(self.bound_env, self.pending[0][0], done, self.pending[1:], self.body), )
            )
        for n, v in done:
            self.bound_env.bind(n, v, kind="value")
        return make_seq_transition(self.bound_env, self.body, Unspecified())


@special_form("letrec", doc=
    "(letrec ((var init) ...) body ...)\n"
    "\n"
    "Bind all `var`s in a new environment, then evaluate all `init`s in that environment.\n"
    "Referencing a variable before its initialization completes is an error.\n"
    "Once all `init`s are evaluated, bind the `var`s to their values and evaluate `body ...` in order,\n"
    "returning the value of the last one.\n"
    "This allows mutually recursive procedures to be defined.")
def _sf_letrec(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(2, None, ops, "letrec")
    tag = frozenset((TAG_GEN.fresh(),))
    body = [add_tags(b, tag) for b in ops[1:]]
    new_env = _UninitGuardEnv(env)
    seen_name = set()
    bindings = []
    for b in list_to_python_list(ensure_list(ops[0], nullable=True)):
        b_lst = list_to_python_list(ensure_list(b, nullable=True))
        if len(b_lst) != 2:
            raise InvalidForm("binding must have a length of 2")
        symbol = Symbol.ensure_symbol(b_lst[0])
        bindings.append((add_tags(symbol, tag), add_tags(b_lst[1], tag)))
    for symbol, _ in bindings:
        if symbol.name in seen_name:
            raise InvalidForm("duplicate binding") 
        seen_name.add(symbol.name)
        new_env.bind(symbol.idkey(), _Uninitialized(), kind="value")
    frm = _LetRecFrame(new_env, None, (), tuple((symbol.idkey(), init) for symbol, init in bindings), body)
    return frm.next(())
