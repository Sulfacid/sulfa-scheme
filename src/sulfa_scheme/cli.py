from .interpreter import Interpreter
from .datatypes import DataType, Unspecified
from .exception import SchemeError, UnclosedError
from . import __version__


import sys
from typing import cast
from pathlib import Path


def _report_error(error: SchemeError):
    print(error.desc(), file=sys.stderr)


def _read_line(prompt):
    try:
        return input(prompt)
    except EOFError:
        return None


def _module_paths(script: str | None) -> list[Path]:
    paths = []
    if script is not None:
        paths.append(Path(script).resolve().parent)
    paths.append(Path.cwd())
    return paths


def shell(show_banner: bool = False, script: str | None = None):
    interp = Interpreter()
    interp.add_user_module_path(*_module_paths(script))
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
            read = _read_line("scm> ")
            if read is None:
                return
            while True:
                with interp.catch_scheme_errors() as scope:
                    exprs = interp.read(read)
                    for expr in exprs:
                        _shell_display(interp.eval(expr))
                if not scope.ok:
                    if isinstance(scope.error, UnclosedError):
                        appendix = _read_line("...> ")
                        if appendix is None:
                            return
                        read += "\n" + appendix
                        continue
                    else:
                        _report_error(cast(SchemeError, scope.error))
                break
        except KeyboardInterrupt:
            print("\nKeyboardInterrupt")


def run_source(script: str):
    interp = Interpreter()
    interp.add_user_module_path(*_module_paths(script))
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
        with interp.catch_scheme_errors() as scope:
            exprs = interp.read(program)
            for expr in exprs:
                interp.eval(expr)
        if not scope.ok:
            _report_error(cast(SchemeError, scope.error))
    except KeyboardInterrupt:
        print("\nKeyboardInterrupt")
