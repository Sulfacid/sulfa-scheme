from .interpreter import Interpreter
from .datatypes import DataType, Unspecified
from .exception import SchemeError, UnclosedError
from . import __version__


import sys
from typing import cast


def _report_error(error: SchemeError):
    print(error.desc(), file=sys.stderr)


def shell(show_banner: bool = False, script: str | None = None):
    interp = Interpreter()
    interp.boot()

    def _shell_display(val: DataType):
        if not isinstance(val, Unspecified):
            print(interp.render(val))

    if show_banner:
        print(f"Sulfa Scheme (Acidified) {__version__}\nType (about) for more information.")
    if script is not None:
        _do_run_source(script, interp)
    while True:
        try:
            read = input("scm> ")
            while True:
                res = interp.try_eval_source(read)
                if not res.ok and isinstance(res.error, UnclosedError):
                    read += "\n" + input("...> ")
                else:
                    break
            if res.ok:
                _shell_display(cast(DataType, res.value))
            else:
                _report_error(cast(SchemeError, res.error))
        except EOFError:
            print()
            break
        except KeyboardInterrupt:
            print("\nKeyboardInterrupt")


def run_source(script: str):
    interp = Interpreter()
    interp.boot()
    _do_run_source(script, interp)


def _do_run_source(script: str, interp: Interpreter):
    try:
        with open(script, "r", encoding="utf-8") as file:
            program = file.read()
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        sys.exit(-1)
    try:
        res = interp.try_eval_source(program)
        if not res.ok:
            _report_error(cast(SchemeError, res.error))
    except KeyboardInterrupt:
        print("\nKeyboardInterrupt")
