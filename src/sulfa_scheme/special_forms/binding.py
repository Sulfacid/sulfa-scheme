from . import special_form, ensure_arity
from ..datatypes import DataType, Unspecified
from ..datatypes.text import Symbol
from ..datatypes.invokable import LambdaProcedure
from ..datatypes.container import list_to_python_list, ensure_list, make_list, Pair
from ..environment import Environment
from ..evaluator.core import Transition, KontFrame, make_seq_transition, EvalCtrl, InvokeCtrl
from ..exception import InvalidForm


from typing import Sequence, cast


class _LetFrame(KontFrame):
    def __init__(self, env: Environment, name: str | None,
                 done: tuple[tuple[str, DataType], ...], pending: tuple[tuple[str, DataType], ...], 
                 body: Sequence[DataType]):
        self.env = env
        self.name = name
        self.done = done
        self.pending = pending
        self.body = body

    def resume(self, value):
        assert self.name is not None
        done = self.done + ((self.name, value), )
        return self.next(done)

    def next(self, done):
        if self.pending:
            return Transition(
                EvalCtrl(self.env, self.pending[0][1]),
                (_LetFrame(self.env, self.pending[0][0], done, self.pending[1:], self.body), )
            )
        bound_env = Environment(self.env)
        for n, v in done:
            bound_env.bind_value(n, v)
        return make_seq_transition(bound_env, self.body, Unspecified())


@special_form("let")
def _sf_let(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(2, None, ops, "let")
    if isinstance(ops[0], Symbol):
        var = ops[0].name
        ensure_arity(3, None, ops, "let")
        bindings = list_to_python_list(ensure_list(ops[1], nullable=True))
        body = ops[2:]
    else:
        var = None
        bindings = list_to_python_list(ensure_list(ops[0], nullable=True))
        body = ops[1:]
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
        params.append(symbol)
        args_unevaluated.append(binding[1])
    if var is not None:
        new_env = Environment(env)
        proc = LambdaProcedure(
            make_list(params),
            cast(Pair, make_list(body)),
            new_env,
        )
        new_env.bind_value(var, proc)
        return Transition(InvokeCtrl(env, proc, make_list(args_unevaluated)), ())
    frm = _LetFrame(env, None, (), tuple((p.name, a) for p, a in zip(params, args_unevaluated)), body)
    return frm.next(())


class _LetStarFrame(KontFrame):
    def __init__(self, env: Environment, name: str | None, pending: tuple[tuple[str, DataType], ...], body: Sequence[DataType]):
        self.env = env
        self.name = name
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
        assert self.name is not None
        bound_env = Environment(self.env)
        bound_env.bind_value(self.name, value)
        return _LetStarFrame(bound_env, None, self.pending, self.body).next()


@special_form("let*")
def _sf_letS(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(2, None, ops, "let*")
    bindings = list_to_python_list(ensure_list(ops[0], nullable=True))
    body = ops[1:]

    if not bindings:
        return make_seq_transition(Environment(env), body, Unspecified())

    pending = []
    for binding_raw in bindings:
        binding = list_to_python_list(ensure_list(binding_raw, nullable=True))
        if len(binding) != 2:
            raise InvalidForm("binding must have a length of 2")
        symbol = Symbol.ensure_symbol(binding[0])
        pending.append((symbol.name, binding[1]))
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
    def lookup(self, name: str):
        b = super().lookup(name)
        if b is not None and b.kind == "value" and isinstance(b.value, _Uninitialized):
            raise InvalidForm("binding with an uninitialized variable")
        return b

    def where(self, name: str):
        b = self.table.get(name)
        if b is not None:
            if b.kind != "value":
                return None
            if isinstance(b.value, _Uninitialized):
                raise InvalidForm("binding with an uninitialized variable")
            return self
        if self.parent is not None:
            return self.parent.where(name)
        return None


class _LetRecFrame(KontFrame):
    def __init__(self, bound_env: Environment, name: str | None,
                 done: tuple[tuple[str, DataType], ...], pending: tuple[tuple[str, DataType], ...], 
                 body: Sequence[DataType]):
        self.bound_env = bound_env
        self.name = name
        self.done = done
        self.pending = pending
        self.body = body

    def resume(self, value):
        assert self.name is not None
        done = self.done + ((self.name, value), )
        return self.next(done)

    def next(self, done):
        if self.pending:
            return Transition(
                EvalCtrl(self.bound_env, self.pending[0][1]),
                (_LetRecFrame(self.bound_env, self.pending[0][0], done, self.pending[1:], self.body), )
            )
        for n, v in done:
            self.bound_env.bind_value(n, v)
        return make_seq_transition(self.bound_env, self.body, Unspecified())


@special_form("letrec")
def _sf_letrec(env: Environment, ops: Sequence[DataType]) -> Transition:
    ensure_arity(2, None, ops, "letrec")
    body = ops[1:]
    new_env = _UninitGuardEnv(env)
    seen_name = set()
    bindings = []
    for b in list_to_python_list(ensure_list(ops[0], nullable=True)):
        b_lst = list_to_python_list(ensure_list(b, nullable=True))
        if len(b_lst) != 2:
            raise InvalidForm("binding must have a length of 2")
        bindings.append((Symbol.ensure_symbol(b_lst[0]).name, b_lst[1]))
    for binding in bindings:
        name = binding[0]
        if name in seen_name:
            raise InvalidForm("duplicate binding") 
        seen_name.add(name)
        new_env.bind_value(name, _Uninitialized())
    frm = _LetRecFrame(new_env, None, (), tuple(bindings), body)
    return frm.next(())
