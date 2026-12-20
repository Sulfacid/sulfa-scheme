from .bootstrap import scheme_init
from .reader import scheme_read
from .datatypes import DataType, Unspecified
from .evaluator import scheme_evaluate, scheme_render
from .exception import SchemeError, UnclosedError, translate_native, NATIVE_ERRORS
from . import __version__


import sys
from contextlib import contextmanager


def _shell_display(val: DataType):
    if not isinstance(val, Unspecified):
        print(scheme_render(val))


def _report_trace(expr):
    print("\tat", scheme_render(expr), file=sys.stderr)


def report_error(error: SchemeError):
    if error.frames:
        print("TRACEBACK:", file=sys.stderr)
    if len(error.frames) > 10:
        for expr in error.frames[:5]:
            _report_trace(expr)
        for _ in range(3):
            print("\t.", file=sys.stderr)
        for expr in error.frames[-5:]:
            _report_trace(expr)
    else:
        for expr in error.frames:
            _report_trace(expr)
    print("ERROR:", error, file=sys.stderr)


@contextmanager
def _guard_native():
    try:
        yield
    except NATIVE_ERRORS as exc:
        raise translate_native(exc) from exc


def shell(show_banner=False, global_env=None):
    if show_banner:
        print(f"Sulfa Scheme (Acidified) {__version__}\nType (about) for more information.")
    if global_env is None:
        global_env = scheme_init()
    while True:
        try:
            with _guard_native():
                read = input("scm> ")
                while True:
                    try:
                        exprs = scheme_read(read)
                    except UnclosedError:
                        read += "\n" + input("...> ")
                    else:
                        break
                for expr in exprs:
                    _shell_display(scheme_evaluate(global_env, expr))
        except SchemeError as error:
            report_error(error)
        except EOFError:
            print()
            break
        except KeyboardInterrupt:
            print("\nKeyboardInterrupt")


def run_source(filename: str, global_env=None):
    try:
        with open(filename, "r", encoding="utf-8") as file:
            program = file.read()
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        sys.exit(-1)
    if global_env is None:
        global_env = scheme_init()
    try:
        with _guard_native():
            for expr in scheme_read(program):
                scheme_evaluate(global_env, expr)
    except SchemeError as error:
        report_error(error)
    except KeyboardInterrupt:
        print("\nKeyboardInterrupt")
    return global_env
