from ..exception import NATIVE_ERRORS, translate_native
from .core import KontFrame, Control, Transition, ValueCtrl, ApplyCtrl, JumpCtrl, CallCCCtrl
from ..datatypes.applicable import Continuation


from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..datatypes import DataType


def cek_machine(control: Control) -> DataType:
    kont: list[KontFrame] = []
    try:
        try:
            while True:
                if isinstance(control, ValueCtrl):
                    if not kont:
                        break
                    frame = kont[-1]
                    transition = frame.resume(control.value)
                    kont.pop()
                elif isinstance(control, JumpCtrl):
                    kont[:] = list(control.continuation.frames)
                    transition = Transition.value(control.value)
                elif isinstance(control, CallCCCtrl):
                    cont = Continuation(tuple(kont))
                    transition = Transition(ApplyCtrl(control.env, control.proc, (cont,)), ())
                else:
                    transition = control.execute()
                kont.extend(transition.kontframes)
                control = transition.control
            return control.value
        except BaseException:
            for kf in reversed(kont):
                kf.on_error()
            raise
    except NATIVE_ERRORS as exc:
        raise translate_native(exc) from exc