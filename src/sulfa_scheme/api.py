from .evaluator.machine import cek_machine
from .evaluator.core import EvalCtrl
from .exception import guard_native
from .streams import StringInputStream
from .reader import read_all


from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .environment import Environment
    from .datatypes import DataType


@guard_native
def scheme_read(text) -> list[DataType]:
    return read_all(StringInputStream(text))


@guard_native
def scheme_render(val: DataType) -> str:
    return val.render()


@guard_native
def scheme_display(val: DataType) -> str:
    return val.display()


def scheme_evaluate(env: Environment, expr: DataType) -> DataType:
    return cek_machine(EvalCtrl(env, expr))


def scheme_eqv_key(val: DataType) -> tuple:
    return val.eqv_key()


def scheme_eqv(val1: DataType, val2: DataType) -> bool:
    return scheme_eqv_key(val1) == scheme_eqv_key(val2)


def scheme_eq_key(val: DataType) -> tuple:
    return val.eq_key()


def scheme_eq(val1: DataType, val2: DataType) -> bool:
    return scheme_eq_key(val1) == scheme_eq_key(val2)


def scheme_equal(val1: DataType, val2: DataType) -> bool:
    return val1.equal(val2)