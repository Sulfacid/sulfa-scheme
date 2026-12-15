from evaluater import special_form, scheme_evaluate, Pair, to_python_list
from evaluater import Environment, Pair, Nil, Symbol, LambdaProcedure, Value, Unspecified, Boolean
from exception import *
from typing import cast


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
        _ensure_args("cond", 0, None, expr)
        place = 0
        cur = expr
        while not isinstance(cur, Nil):
            clause = cur.fst
            if isinstance(clause, Nil):
                raise WrongOperandType("cond", place, clause)
            assert isinstance(clause, Pair)
            test_expr = clause.fst
            is_else = False
            if isinstance(cur.snd, Nil) and isinstance(clause.fst, Symbol) and clause.fst.name == "else":
                is_else = True
                test_res = Boolean(True)
            else:
                test_res = scheme_evaluate(env, test_expr)
            if is_else or Boolean.predicate(test_res):
                assert isinstance(clause.snd, (Nil, Pair))

                lst = to_python_list(clause.snd)
                if not is_else and len(lst) == 2:
                    if isinstance(lst[0], Symbol) and lst[0].name == "=>":
                        return scheme_evaluate(env, Pair(lst[1], Pair(test_res, Nil())))

                return [test_res, *[scheme_evaluate(env, expr) for expr in to_python_list(clause.snd)]][-1]
            place += 1
            cur = cast(Pair, cur.snd)
        return Unspecified()

        