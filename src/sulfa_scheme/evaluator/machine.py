from ..exception import NATIVE_ERRORS, SchemeError, InvalidValue, translate_native
from .core import KontFrame, Control, Transition, ResolveOpCtrl, WindUnwindCtrl
from ..datatypes import DataType
from .. import trace, winds


from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..datatypes.invokable import Continuation


class _TraceMarker(KontFrame):
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance


class Machine:
    def __init__(self):
        self.kont: list[KontFrame] = []

    def run(self, control: Control) -> DataType:
        with winds.context():
            while True:
                try:
                    result = control.execute(self)
                except BaseException as exc:
                    control = self._recover(exc)
                    continue
                if isinstance(result, DataType):
                    return result
                control = self._apply(result)

    def deliver(self, values: tuple[DataType, ...]) -> Transition | DataType:
        self.drop_trace_markers()
        if not self.kont:
            if len(values) != 1:
                raise InvalidValue(f"expected 1 value, got {len(values)}")
            return values[0]
        frame = self.kont[-1]
        transition = frame.accept(values)
        self.kont.pop()
        return transition

    def drop_trace_markers(self) -> None:
        while self.kont and isinstance(self.kont[-1], _TraceMarker):
            self.kont.pop()
            trace.pop()

    def snapshot_kont(self) -> tuple[KontFrame, ...]:
        return tuple(self.kont)

    def clear_kont(self) -> None:
        self.kont.clear()
        trace.clear()

    def restore_kont(self, continuation: Continuation) -> None:
        self.kont[:] = list(continuation.frames)
        trace.restore(continuation.trace)

    def _apply(self, transition: Transition) -> Control:
        new_control = transition.control
        if isinstance(new_control, ResolveOpCtrl):
            trace.push(new_control.source)
            self.kont.append(_TraceMarker())
        self.kont.extend(transition.kontframes)
        return new_control

    def _recover(self, exc: BaseException) -> Control:
        self._abort_kont()
        if isinstance(exc, SchemeError):
            error = exc
        elif isinstance(exc, NATIVE_ERRORS):
            error = translate_native(exc)
        else:
            raise
        current = winds.snapshot()
        if current:
            return WindUnwindCtrl(error, tuple(reversed(current)))
        if error is exc:
            raise error
        raise error from exc

    def _abort_kont(self) -> None:
        while self.kont:
            frame = self.kont.pop()
            if isinstance(frame, _TraceMarker):
                trace.pop()
            else:
                frame.on_error()


def cek_machine(control: Control) -> DataType:
    return Machine().run(control)
