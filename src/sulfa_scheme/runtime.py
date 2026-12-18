from .bootstrap import scheme_init
from .reader import scheme_read
from .datatypes import DataType, Unspecified, scheme_evaluate, scheme_render
from .exception import SchemeError, UnclosedError


import sys


def _shell_display(val: DataType):
    if not isinstance(val, Unspecified):
        print(scheme_render(val))


def report_error(error: SchemeError):
    if error.frames:
        print("TRACEBACK:")
    for expr in error.frames:
        print("\tat", scheme_render(expr), file=sys.stderr)
    print("ERROR:", error, file=sys.stderr)


def shell():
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
        except OverflowError:
            print("ERROR: numeric overflow", file=sys.stderr)
        except MemoryError:
            print("ERROR: out of memory", file=sys.stderr)
        except EOFError:
            print()
            break
        except KeyboardInterrupt:
            print("\nKeyboardInterrupt")


def run_source(filename: str):
    with open(filename, "r", encoding="utf-8") as file:
        program = file.read()
    global_env = scheme_init()
    try:
        for expr in scheme_read(program):
            scheme_evaluate(global_env, expr)
    except SchemeError as error:
        report_error(error)
    except OverflowError:
        print("ERROR: numeric overflow", file=sys.stderr)
    except MemoryError:
        print("ERROR: out of memory", file=sys.stderr)
    except KeyboardInterrupt:
        print("\nKeyboardInterrupt")
