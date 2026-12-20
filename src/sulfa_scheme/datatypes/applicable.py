from . import SelfEvaluating, Unspecified
from ..evaluator import scheme_evaluate_seq, scheme_evaluate, scheme_render, TailEval, TailApply, trampoline
from .text import Symbol
from .container import Pair, Nil, make_list, list_to_python_list
from ..environment import Environment
from ..exception import InvalidForm, ArityError


class Applicable(SelfEvaluating):
    def __init__(self, parameters: Pair | Nil | Symbol, body: Pair, parent_env: Environment):
        self.parameters: list[str] = []
        self.param_rest: str | None = None
        if isinstance(parameters, Symbol):
            self.param_rest = parameters.name
        else:
            cur = parameters
            seen_name = set()
            while not isinstance(cur, Nil):
                symbol = Symbol.ensure_symbol(cur.fst)
                if symbol.name in seen_name:
                    raise InvalidForm("duplicate parameters")
                seen_name.add(symbol.name)
                self.parameters.append(symbol.name)

                if not isinstance(cur.snd, (Nil, Pair)):
                    rest_symbol = Symbol.ensure_symbol(cur.snd)
                    if rest_symbol.name in seen_name:
                        raise InvalidForm("duplicate parameters")
                    self.param_rest = rest_symbol.name
                    break
                cur = cur.snd
        self.body: Pair = body
        self.parent_env: Environment = parent_env

    def call(self, env, operands):
        raise NotImplementedError

    def apply(self, env, arguments):
        new_env = Environment(self.parent_env)
        if len(self.parameters) > len(arguments) or \
            self.param_rest is None and len(self.parameters) < len(arguments):
            raise ArityError((len(self.parameters), len(self.parameters) if self.param_rest is None else None), len(arguments), scheme_render(self))
        
        for p, a in zip(self.parameters, arguments[:len(self.parameters)]):
            new_env.bind_value(p, a)

        if self.param_rest is not None:
            new_env.bind_value(self.param_rest, make_list(arguments[len(self.parameters):]))
        
        return scheme_evaluate_seq(new_env, list_to_python_list(self.body), Unspecified())


class Procedure(Applicable):
    TYPENAME = "procedure"

    def call(self, env, operands):
        args = [scheme_evaluate(env, op) for op in operands]
        return TailApply(env, self, args)

    def eqv_key(self):
        return ("procedure", id(self))


class Macro(Applicable):
    TYPENAME = "macro"

    def call(self, env, operands):
        return TailApply(env, self, operands)

    def apply(self, env, arguments):
        return TailEval(env, trampoline(super().apply(env, arguments)))

    def eqv_key(self):
        return ("macro", id(self))

    def render(self):
        return "#<macro>"
