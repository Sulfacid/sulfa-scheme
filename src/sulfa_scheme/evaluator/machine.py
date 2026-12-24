from ..exception import NATIVE_ERRORS, SchemeError, translate_native
from .core import (
    KontFrame, Control, Transition, ValueCtrl, ApplyCtrl, JumpCtrl, CallCCCtrl,
    ResolveOpCtrl, WindTravelCtrl, WindUnwindCtrl,
)
from ..datatypes.applicable import Continuation
from .. import trace, winds
from ..exception import InvalidValue


from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..datatypes import DataType


class _TraceMarker(KontFrame):
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance


class _WindContinueFrame(KontFrame):
    def __init__(self, control: Control):
        self.control = control

    def resume(self, value):
        return self.accept((value, ))

    def accept(self, values):
        return Transition(self.control, ())


class _WindEnterDoneFrame(KontFrame):
    def __init__(self, wind: winds.Wind, control: Control):
        self.wind = wind
        self.control = control

    def resume(self, value):
        return self.accept((value, ))

    def accept(self, values):
        winds.push(self.wind)
        return Transition(self.control, ())


def _abort_kont(kont: list[KontFrame]) -> None:
    while kont:
        frame = kont.pop()
        if isinstance(frame, _TraceMarker):
            trace.pop()
        else:
            frame.on_error()


def _wind_travel(
    current: tuple[winds.Wind, ...],
    target: tuple[winds.Wind, ...],
) -> tuple[tuple[winds.Wind, ...], tuple[winds.Wind, ...]]:
    common = 0
    limit = min(len(current), len(target))
    while common < limit and current[common] is target[common]:
        common += 1
    return tuple(reversed(current[common:])), target[common:]


def cek_machine(control: Control) -> DataType:
    kont: list[KontFrame] = []
    with winds.context():
        try:
            while True:
                try:
                    if isinstance(control, ValueCtrl):
                        if not kont:
                            values = control.values
                            if len(values) != 1:
                                raise InvalidValue(f"expected 1 value, got {len(values)}")
                            return values[0]
                        frame = kont[-1]
                        if isinstance(frame, _TraceMarker):
                            kont.pop()
                            trace.pop()
                            continue
                        transition = frame.accept(control.values)
                        kont.pop()
                    elif isinstance(control, JumpCtrl):
                        cont = control.continuation
                        exits, enters = _wind_travel(winds.snapshot(), cont.winds)
                        kont.clear()
                        trace.clear()
                        transition = Transition(WindTravelCtrl(cont, control.values, exits, enters), ())
                    elif isinstance(control, WindTravelCtrl):
                        # Exiting a wind pops it before calling after;
                        # entering a wind calls before before pushing it.
                        if control.exits:
                            wind = control.exits[0]
                            popped = winds.pop()
                            assert popped is wind
                            next_control = WindTravelCtrl(control.continuation, control.values, control.exits[1:], control.enters)
                            transition = Transition(
                                ApplyCtrl(wind.env, wind.after, ()),
                                (_WindContinueFrame(next_control), ),
                            )
                        elif control.enters:
                            wind = control.enters[0]
                            next_control = WindTravelCtrl(control.continuation, control.values,(), control.enters[1:])
                            transition = Transition(
                                ApplyCtrl(wind.env, wind.before, ()),
                                (_WindEnterDoneFrame(wind, next_control), ),
                            )
                        else:
                            cont = control.continuation
                            kont[:] = list(cont.frames)
                            trace.restore(cont.trace)
                            transition = Transition.values(control.values)
                    elif isinstance(control, WindUnwindCtrl):
                        if control.exits:
                            wind = control.exits[0]
                            popped = winds.pop()
                            assert popped is wind
                            next_control = WindUnwindCtrl(control.error, control.exits[1:])
                            transition = Transition(
                                ApplyCtrl(wind.env, wind.after, ()),
                                (_WindContinueFrame(next_control), ),
                            )
                        else:
                            raise control.error
                    elif isinstance(control, CallCCCtrl):
                        cont = Continuation(tuple(kont), trace.snapshot(), winds.snapshot())
                        transition = Transition(
                            ApplyCtrl(control.env, control.proc, (cont,)), ()
                        )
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
                except BaseException as exc:
                    _abort_kont(kont)
                    if isinstance(exc, SchemeError):
                        error = exc
                    elif isinstance(exc, NATIVE_ERRORS):
                        error = translate_native(exc)
                    else:
                        raise
                    current = winds.snapshot()
                    if current:
                        control = WindUnwindCtrl(error, tuple(reversed(current)))
                        continue
                    if error is exc:
                        raise
                    raise error from exc
        except NATIVE_ERRORS as exc:
            raise translate_native(exc) from exc
