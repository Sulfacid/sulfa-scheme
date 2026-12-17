from .datatypes import DataType, Unspecified, evaluate_seq
from .environment import Environment


# ====== API ======

def scheme_evaluate(env: Environment, val: DataType) -> DataType:
    return val._evaluate(env)


def scheme_render(val: DataType) -> str:
    return val._render()


def scheme_evaluate_seq(env: Environment, lst: list[DataType], empty_val: DataType=Unspecified()) -> DataType:
    return evaluate_seq(env, lst, empty_val)
