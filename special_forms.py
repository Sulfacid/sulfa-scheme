from evaluater import special_form, scheme_evaluate, Pair, to_python_list
from evaluater import Environment, Pair, Nil, Symbol, LambdaProcedure, Value, Unspecified, Boolean
from exception import *
from typing import cast


def _ensure_list(val: Value, nullable: bool=False) -> Pair | Nil:
    if isinstance(val, Nil):
        if not nullable:
            raise WrongType(f"wrong type: {val.TYPENAME}")
        return val
    if isinstance(val, Pair):
        if not val.is_list():
            raise MalformedList(val)
        return val
    raise WrongType(f"wrong type: {val.TYPENAME}")


def _ensure_args(name, min: int, max: int | None, got):
    lst = to_python_list(got)
    if len(lst) < min:
        raise WrongOperandsNumber(name, min, len(lst))
    if max is not None and len(lst) > max:
        raise WrongOperandsNumber(name, max, len(lst))
    return lst


def _ensure_symbol(val: Value) -> Symbol:
    if not isinstance(val, Symbol):
        raise NonSymbol(val)
    return val


def reg_special_forms():
    @special_form("define")
    def _sf_define(env: Environment, expr: Pair | Nil) -> Unspecified:
        _ensure_args("define", 2, 2, expr)
        assert isinstance(expr, Pair) and isinstance(expr.snd, Pair)
        sign = expr.fst
        if not isinstance(sign, Symbol):
            raise NonSymbol(sign)
        val = scheme_evaluate(env, expr.snd.fst)
        env.bind(sign.name, val)
        return Unspecified()

    @special_form("lambda")
    def _sf_lambda(env: Environment, expr: Pair | Nil) -> LambdaProcedure:
        _ensure_args("lambda", 2, 2, expr)
        assert isinstance(expr, Pair)
        if not isinstance(expr.fst, (Pair, Nil, Symbol)):
            raise WrongOperandType("lambda", 0, expr.fst)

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
        env.lookup(var.name)
        val = scheme_evaluate(env, expr.snd.fst)
        env.bind(var.name, val)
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
            if place == len(operands) - 1 and isinstance(clause[0], Symbol) and clause[0].name == "else":
                is_else = True
                test_res = Boolean(True)
            else:
                test_res = scheme_evaluate(env, test_expr)
            if is_else or Boolean.predicate(test_res):
                execute_exprs = clause[1:]
                if is_else and not execute_exprs:
                    raise SchemeError   # TODO
                if not is_else and len(execute_exprs) == 2:
                    if isinstance(execute_exprs[0], Symbol) and execute_exprs[0].name == "=>":
                        return scheme_evaluate(env, Pair(execute_exprs[1], Pair(test_res, Nil())))
                return [test_res, *[scheme_evaluate(env, expr) for expr in execute_exprs]][-1]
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
            if i == len(clauses) - 1 and isinstance(datum_exprs, Symbol) and datum_exprs.name == "else":
                else_exprs = exprs
                continue
            datum_exprs_lst = to_python_list(_ensure_list(datum_exprs, True))
            for datum_expr in datum_exprs_lst:
                datum = scheme_evaluate(env, datum_expr)
                if datum in seen_data:
                    raise SchemeError   # TODO
                seen_data[datum] = exprs
        if key in seen_data:
            execute_exprs = to_python_list(_ensure_list(seen_data[key], False))
            return [scheme_evaluate(env, expr) for expr in execute_exprs][-1]
        elif else_exprs is not None:
            execute_exprs = to_python_list(_ensure_list(else_exprs, False))
            return [scheme_evaluate(env, expr) for expr in execute_exprs][-1]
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