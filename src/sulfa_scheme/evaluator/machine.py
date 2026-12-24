from ..exception import NATIVE_ERRORS, translate_native
from .core import KontFrame, Control, Transition, ValueCtrl, ApplyCtrl, JumpCtrl, CallCCCtrl, ResolveOpCtrl
from ..datatypes.applicable import Continuation
from .. import trace


from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..datatypes import DataType


class _TraceMarker(KontFrame):
    _instance = None
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance


def cek_machine(control: Control) -> DataType:
    kont: list[KontFrame] = []
    try:
        try:
            while True:
                if isinstance(control, ValueCtrl):
                    if not kont:
                        break
                    frame = kont[-1]
                    if isinstance(frame, _TraceMarker):
                        kont.pop()
                        trace.pop()
                        continue
                    transition = frame.resume(control.value)
                    kont.pop()
                elif isinstance(control, JumpCtrl):
                    cont = control.continuation
                    kont[:] = list(cont.frames)
                    trace.restore(cont.trace)
                    transition = Transition.value(control.value)
                elif isinstance(control, CallCCCtrl):
                    cont = Continuation(tuple(kont), trace.snapshot())
                    transition = Transition(ApplyCtrl(control.env, control.proc, (cont,)), ())
                else:
                    transition = control.execute()
                    if isinstance(control, ApplyCtrl):
                        while kont and isinstance(kont[-1], _TraceMarker):
                            kont.pop()
                            trace.pop()
                    if isinstance(transition.control, ResolveOpCtrl):
                        trace.push(transition.control.source)
                        kont.append(_TraceMarker())
                kont.extend(transition.kontframes)
                control = transition.control
            return control.value
        except BaseException:
            for kf in reversed(kont):
                if isinstance(kf, _TraceMarker):
                    trace.pop()
                else:
                    kf.on_error()
            raise
    except NATIVE_ERRORS as exc:
        raise translate_native(exc) from exc