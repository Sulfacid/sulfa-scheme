from __future__ import annotations
from . import DataType, SelfEvaluating, Unspecified
from ..evaluator.core import make_seq_transition, Transition, Control, EvalCtrl, KontFrame, ApplyCtrl, OperandsFrame, WindTravelCtrl
from .text import Symbol
from .container import Pair, Nil, make_list, list_to_python_list, ensure_list
from ..environment import Environment, IdentifierKey
from ..exception import InvalidForm, ArityError
from .. import winds


class Invokable(SelfEvaluating):
    def __init__(self, parameters: Pair | Nil | Symbol, body: Pair, parent_env: Environment):
        self.parameters: list[IdentifierKey] = []
        self.param_rest: IdentifierKey | None = None
        self.body: Pair = body
        self.parent_env: Environment = parent_env

        if isinstance(parameters, Symbol):
            self.param_rest = parameters.idkey()
            return

        cur = parameters
        seen_key = set()
        while not isinstance(cur, Nil):
            symbol = Symbol.ensure_symbol(cur.fst)
            key = symbol.idkey()
            if key in seen_key:
                raise InvalidForm("duplicate parameters")
            seen_key.add(key)
            self.parameters.append(key)

            if not isinstance(cur.snd, (Nil, Pair)):
                rest_symbol = Symbol.ensure_symbol(cur.snd)
                rest_key = rest_symbol.idkey()
                if rest_key in seen_key:
                    raise InvalidForm("duplicate parameters")
                self.param_rest = rest_key
                break
            cur = cur.snd

    def invoke(self, env, operands):
        raise NotImplementedError

    def apply(self, env, arguments):
        new_env = Environment(self.parent_env)
        if len(self.parameters) > len(arguments) or \
            self.param_rest is None and len(self.parameters) < len(arguments):
            raise ArityError((len(self.parameters), len(self.parameters) if self.param_rest is None else None), len(arguments), self.render())
        
        for p, a in zip(self.parameters, arguments[:len(self.parameters)]):
            new_env.bind(p, a, kind="value")

        if self.param_rest is not None:
            new_env.bind(self.param_rest, make_list(arguments[len(self.parameters):]), kind="value")
        
        return make_seq_transition(new_env, list_to_python_list(self.body), Unspecified())

    def help_info(self, name) -> str:
        return ""


class Procedure(Invokable):
    def invoke(self, env, operands):
        operands_lst = list_to_python_list(ensure_list(operands, nullable=True))
        if operands_lst:
            return Transition(EvalCtrl(env, operands_lst[0]), (OperandsFrame(env, self, (), tuple(operands_lst[1:])), ))
        return Transition(ApplyCtrl(env, self, ()), ())

    def eqv_key(self):
        return ("procedure", id(self))


class LambdaProcedure(Procedure):
    TYPENAME = "lambda-procedure"

    def render(self):
        if self.parameters and self.param_rest:
            params = f"({' '.join(p.name for p in self.parameters)} . {self.param_rest.name})"
        elif self.param_rest:
            params = self.param_rest.name
        else:
            params = f"({' '.join(p.name for p in self.parameters)})"
        return f"#<lambda {params}>"

    def help_info(self, name):
        params = [p.name for p in self.parameters]
        if self.param_rest is not None:
            params.append(".")
            params.append(self.param_rest.name)
        if not params:
            return f"signature: ({name})"
        return f"signature: ({name} {' '.join(params)})"


class NativeProcedure(Procedure):
    TYPENAME = "builtin-procedure"

    def __init__(self, name: str, fn, min_args: int = 0, max_args: int | None = 0, *, fn_returns_transition: bool = False,
                 display_params: tuple[str, ...] | None=None):
        self.name = name
        self.fn = fn
        self.min_args = min_args
        self.max_args = max_args
        self.fn_returns_transition = fn_returns_transition
        self.display_params = display_params

    def apply(self, env, arguments):
        if len(arguments) < self.min_args or (self.max_args is not None and len(arguments) > self.max_args):
            raise ArityError((self.min_args, self.max_args), len(arguments), self.name)
        if self.fn_returns_transition:
            return self.fn(env, *arguments)
        return Transition.one_value(self.fn(env, *arguments))

    def render(self) -> str:
        return f"#<builtin-proc {self.name}>"

    def help_info(self, name):
        lines = []
        if self.display_params is not None:
            lines.append(f"signature: ({" ".join((name,) + self.display_params)})")
        else:
            lines.append(f"arity: {self._arity_text()}") 
        return "\n".join(lines)

    def _arity_text(self):
        if self.max_args is None:
            return f"{self.min_args} or more"
        elif self.min_args < self.max_args:
            return f"{self.min_args} to {self.max_args}"
        return str(self.min_args)


# class _MacroExpandFrame(KontFrame):
#     def __init__(self, env):
#         self.env = env

#     def resume(self, value):
#         return Transition.eval(self.env, value)


# class Macro(Invokable):
#     TYPENAME = "macro"

#     def invoke(self, env, operands):
#         return Transition(ApplyCtrl(env, self, tuple(list_to_python_list(ensure_list(operands, nullable=True)))), ())

#     def apply(self, env, arguments):
#         transition = super().apply(env, arguments)
#         return Transition(transition.control, (_MacroExpandFrame(env),) + transition.kontframes)

#     def eqv_key(self):
#         return ("macro", id(self))

#     def render(self):
#         return "#<macro>"


def _wind_travel(
    current: tuple[winds.Wind, ...],
    target: tuple[winds.Wind, ...],
) -> tuple[tuple[winds.Wind, ...], tuple[winds.Wind, ...]]:
    common = 0
    limit = min(len(current), len(target))
    while common < limit and current[common] is target[common]:
        common += 1
    return tuple(reversed(current[common:])), target[common:]


class _JumpCtrl(Control):
    def __init__(self, continuation: Continuation, values: tuple[DataType, ...]):
        self.continuation = continuation
        self.values = values

    def execute(self, machine):
        continuation = self.continuation
        exits, enters = _wind_travel(winds.snapshot(), continuation.winds)
        machine.clear_kont()
        return Transition(
            WindTravelCtrl(continuation, self.values, exits, enters),
            (),
        )


class Continuation(Procedure):
    TYPENAME = "continuation"

    def __init__(self, frames: tuple[KontFrame, ...], trace: tuple, winds: tuple[winds.Wind, ...]):
        self.frames = frames
        self.trace = trace
        self.winds = winds

    def apply(self, env, arguments):
        return Transition(_JumpCtrl(self, tuple(arguments)), ())

    def render(self):
        return "#<continuation>"
