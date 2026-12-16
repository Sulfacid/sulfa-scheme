from evaluater import special_form, scheme_evaluate, Pair, to_python_list, scheme_evaluate_seq
from evaluater import Environment, Pair, Nil, Symbol, LambdaProcedure, Value, Unspecified, Boolean
from exception import BadSpecialForm, MalformedList, NonSymbol, ArityError, UnknownIdentifier, InvalidSignature
from typing import cast


def _ensure_list(val: Value, nullable: bool=False) -> Pair | Nil:
    if isinstance(val, Nil):
        if not nullable:
            raise BadSpecialForm("expect a non-empty list")
        return val
    if isinstance(val, Pair):
        if not val.is_list():
            raise MalformedList(val)
        return val
    raise BadSpecialForm("expect a list" if nullable else "expect a non-empty list")


def _ensure_args(name, min: int, max: int | None, got):
    lst = to_python_list(_ensure_list(got, True))
    if len(lst) < min:
        raise ArityError(min, len(lst))
    if max is not None and len(lst) > max:
        raise ArityError(max, len(lst))
    return lst


def _ensure_symbol(val: Value) -> Symbol:
    if not isinstance(val, Symbol):
        raise NonSymbol(val)
    return val


def _is_aux_keyword(env: Environment, val: Value, name: str) -> bool:
    if not isinstance(val, Symbol) or val.name != name:
        return False
    try:
        env.lookup(name)
    except UnknownIdentifier:
        return True
    return False


class _EvaluateUninitialized(Exception):
    pass


class _Uninitialized(Value):
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if getattr(self, "_initialized", False):
            return
        self._initialized = True

    def _render(self) -> str:
        return ""
    
    def _evaluate(self, env) -> Value:
        raise _EvaluateUninitialized


class _UninitGuardEnv(Environment):
    def lookup(self, name: str):
        val = super().lookup(name)
        if isinstance(val, _Uninitialized):
            raise _EvaluateUninitialized
        return val


def reg_special_forms():
    @special_form("define")
    def _sf_define(env: Environment, expr: Pair | Nil) -> Unspecified:
        _ensure_args("define", 2, None, expr)
        assert isinstance(expr, Pair) and isinstance(expr.snd, Pair)
        sign = expr.fst
        if isinstance(sign, Pair):
            name = _ensure_symbol(sign.fst).name
            val = _sf_lambda(env, Pair(sign.snd, expr.snd))
        else:
            _ensure_args("define", 2, 2, expr)
            name = _ensure_symbol(sign).name
            val = scheme_evaluate(env, expr.snd.fst)
        env.bind(name, val)
        return Unspecified()

    @special_form("lambda")
    def _sf_lambda(env: Environment, expr: Pair | Nil) -> LambdaProcedure:
        _ensure_args("lambda", 2, 2, expr)
        assert isinstance(expr, Pair)
        if not isinstance(expr.fst, (Pair, Nil, Symbol)):
            raise InvalidSignature

        return LambdaProcedure(expr.fst, cast(Pair, expr.snd), env)

    @special_form("quote")
    def _sf_quote(env: Environment, expr: Pair | Nil) -> Value:
        _ensure_args("quote", 1, 1, expr)
        assert isinstance(expr, Pair)
        return expr.fst

    @special_form("set!")
    def _sf_sete(env: Environment, expr: Pair | Nil) -> Unspecified:
        _ensure_args("set!", 2, 2, expr)
        assert isinstance(expr, Pair) and isinstance(expr.snd, Pair)
        var = _ensure_symbol(expr.fst)
        bind_env = Environment.where(env, var.name)
        val = scheme_evaluate(env, expr.snd.fst)
        bind_env.bind(var.name, val)
        return Unspecified()

    @special_form("if")
    def _sf_if(env: Environment, expr: Pair | Nil) -> Value:
        _ensure_args("if", 2, 3, expr)
        assert isinstance(expr, Pair) and isinstance(expr.snd, Pair) and isinstance(expr.snd.snd, (Nil, Pair))
        if Boolean.predicate(scheme_evaluate(env, expr.fst)):
            return scheme_evaluate(env, expr.snd.fst)
        else:
            if isinstance(expr.snd.snd, Nil):
                return Unspecified()
            return scheme_evaluate(env, expr.snd.snd.fst)

    @special_form("cond")
    def _sf_cond(env: Environment, expr: Pair | Nil) -> Value:
        operands = _ensure_args("cond", 1, None, expr)
        place = 0
        for place, clause in enumerate(operands):
            clause = to_python_list(_ensure_list(clause, False))
            test_expr = clause[0]
            is_else = False
            if place == len(operands) - 1 and _is_aux_keyword(env, clause[0], "else"):
                is_else = True
                test_res = Boolean(True)
            else:
                test_res = scheme_evaluate(env, test_expr)
            if is_else or Boolean.predicate(test_res):
                execute_exprs = clause[1:]
                if is_else and not execute_exprs:
                    raise BadSpecialForm("else clause is empty")
                if not is_else and len(execute_exprs) == 2:
                    if _is_aux_keyword(env, execute_exprs[0], "=>"):
                        return scheme_evaluate(env, Pair(execute_exprs[1], Pair(test_res, Nil())))
                return scheme_evaluate_seq(env, execute_exprs, test_res)
        return Unspecified()

    @special_form("case")
    def _sf_case(env: Environment, expr: Pair | Nil) -> Value:
        operands = _ensure_args("case", 2, None, expr)
        key_expr = operands[0]
        clauses = operands[1:]
        key = scheme_evaluate(env, key_expr)
        seen_data = {}
        else_exprs = None
        for i, clause in enumerate(clauses):
            clause = cast(Pair, _ensure_list(clause, False))
            datum_exprs, exprs = clause.fst, clause.snd
            if i == len(clauses) - 1 and _is_aux_keyword(env, datum_exprs, "else"):
                else_exprs = exprs
                continue
            datum_list = to_python_list(_ensure_list(datum_exprs, True))
            for datum in datum_list:
                if datum in seen_data:
                    raise BadSpecialForm("duplicate datum")
                seen_data[datum] = exprs
        if key in seen_data:
            execute_exprs = to_python_list(_ensure_list(seen_data[key], False))
            return scheme_evaluate_seq(env, execute_exprs)
        elif else_exprs is not None:
            execute_exprs = to_python_list(_ensure_list(else_exprs, False))
            return scheme_evaluate_seq(env, execute_exprs)
        return Unspecified()

    @special_form("and")
    def _sf_and(env: Environment, expr: Pair | Nil) -> Value:
        operands = _ensure_args("and", 0, None, expr)
        if not operands:
            return Boolean(True)
        for e in operands[:-1]:
            res = scheme_evaluate(env, e)
            if not Boolean.predicate(res):
                return res
        return scheme_evaluate(env, operands[-1])

    @special_form("or")
    def _sf_or(env: Environment, expr: Pair | Nil) -> Value:
        operands = _ensure_args("or", 0, None, expr)
        if not operands:
            return Boolean(False)
        for e in operands[:-1]:
            res = scheme_evaluate(env, e)
            if Boolean.predicate(res):
                return res
        return scheme_evaluate(env, operands[-1])

    @special_form("let")
    def _sf_let(env: Environment, expr: Pair | Nil) -> Value:
        operands = _ensure_args("let", 2, None, expr)
        bindings = to_python_list(_ensure_list(operands[0], True))
        body = operands[1:]
        new_env = Environment(env)
        seen_name = set()
        for binding_raw in bindings:
            binding = _ensure_args("", 2, 2, binding_raw)
            symbol = _ensure_symbol(binding[0])
            if symbol.name in seen_name:
                raise BadSpecialForm("duplicate binding")
            seen_name.add(symbol.name)
            new_env.bind(symbol.name, scheme_evaluate(env, binding[1]))
        return scheme_evaluate_seq(new_env, body)

    @special_form("let*")
    def _sf_letS(env: Environment, expr: Pair | Nil) -> Value:
        operands = _ensure_args("let*", 2, None, expr)
        bindings = to_python_list(_ensure_list(operands[0], True))
        body = operands[1:]
        cur_env = env
        if not bindings:
            cur_env = Environment(env)
        else:
            for binding_raw in bindings:
                binding = _ensure_args("", 2, 2, binding_raw)
                symbol = _ensure_symbol(binding[0])
                cur_env = Environment(cur_env)
                cur_env.bind(symbol.name, scheme_evaluate(cur_env, binding[1]))
        return scheme_evaluate_seq(cur_env, body)

    @special_form("letrec")
    def _sf_letrec(env: Environment, expr: Pair | Nil) -> Value:
        operands = _ensure_args("letrec", 2, None, expr)

        body = operands[1:]
        new_env = _UninitGuardEnv(env)
        seen_name = set()
        evaluated_binding: list[tuple[str, Value]] = []
        bindings = [_ensure_args("", 2, 2, b) for b in to_python_list(_ensure_list(operands[0], True))]

        for binding in bindings:
            symbol = _ensure_symbol(binding[0])
            if symbol.name in seen_name:
                raise BadSpecialForm("duplicate binding") 
            seen_name.add(symbol.name)
            new_env.bind(symbol.name, _Uninitialized())
        for binding in bindings:
            symbol = _ensure_symbol(binding[0])
            try:
                evaluated_binding.append((symbol.name, scheme_evaluate(new_env, binding[1])))
            except _EvaluateUninitialized:
                raise BadSpecialForm("binding with an uninitialized variable") 
        for n, v in evaluated_binding:
            new_env.bind(n, v)
        return scheme_evaluate_seq(new_env, body)

    @special_form("begin")
    def _sf_begin(env: Environment, expr: Pair | Nil) -> Value:
        operands = _ensure_args("begin", 1, None, expr)
        return scheme_evaluate_seq(env, operands)

    # @special_form("quasiquote")
    # def _sf_quasiquote(env: Environment, expr: Pair | Nil) -> Value:
    #     parts = _ensure_args("quote", 1, 1, expr)[0]
