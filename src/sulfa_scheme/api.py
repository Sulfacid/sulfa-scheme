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
