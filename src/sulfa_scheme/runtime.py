from .bootstrap import scheme_init
from .reader import scheme_read
from .datatypes import DataType, Unspecified
from .evaluator import scheme_evaluate, scheme_render
from .exception import SchemeError, UnclosedError
from . import __version__


import sys


def _shell_display(val: DataType):
    if not isinstance(val, Unspecified):
        print(scheme_render(val))


def report_error(error: SchemeError):
    print(error.desc(), file=sys.stderr)


def shell(show_banner=False, global_env=None):
    if show_banner:
        print(f"Sulfa Scheme (Acidified) {__version__}\nType (about) for more information.")
    if global_env is None:
        global_env = scheme_init()
    while True:
        try:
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
        for expr in scheme_read(program):
            scheme_evaluate(global_env, expr)
    except SchemeError as error:
        report_error(error)
    except KeyboardInterrupt:
        print("\nKeyboardInterrupt")
    return global_env
