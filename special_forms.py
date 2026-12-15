from evaluater import special_form, Environment, Pair, Nil, Symbol, LambdaProcedure, to_python_list, Value
from exception import *
from typing import cast


@special_form("define")
def _sf_define(env: Environment, expr: Pair | Nil) -> Symbol:
    lst = to_python_list(expr)
    if len(lst) != 2:
        raise WrongOperandsNumber("define", 2, len(lst))
    assert isinstance(expr, Pair) and isinstance(expr.snd, Pair)

    sign = expr.fst
    if not isinstance(sign, Symbol):
        raise NonSymbol(sign)
    val = expr.snd.fst
    env.bind(sign.name, val)
    return sign


@special_form("lambda")
def _sf_lambda(env: Environment, expr: Pair | Nil) -> LambdaProcedure:
    lst = to_python_list(expr)
    if len(lst) < 2:
        raise WrongOperandsNumber("lambda", 2, len(lst))
    
    assert isinstance(expr, Pair)

    if not isinstance(expr.fst, (Pair, Nil)):
        raise WrongOperandType("lambda", 0, expr.fst)

    return LambdaProcedure(expr.fst, cast(Pair, expr.snd), env)


@special_form("quote")
def _sf_quote(env: Environment, expr: Pair | Nil) -> Value:
    lst = to_python_list(expr)
    if len(lst) != 1:
        raise WrongOperandsNumber("quote", 1, len(lst))
    assert isinstance(expr, Pair)
    return expr.fst