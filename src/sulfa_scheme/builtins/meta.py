import platform

from . import builtin_proc, io
from .. import __version__
from ..datatypes import Unspecified
from ..datatypes.text import String


NAME = "Sulfa Scheme (Acidified)"
DESCRIPTION = "An R5RS-based Scheme interpreter."
NOT_IMPLEMENTED = "syntax-rules, call/cc, dynamic-wind, values, eval environment specifiers"


def about_text() -> str:
    return (
        f"{NAME} {__version__}\n"
        f"{DESCRIPTION}\n"
        f"Running on Python {platform.python_version()} ({platform.system()})\n"
        f"\n"
        f"Not implemented: {NOT_IMPLEMENTED}\n"
    )


@builtin_proc("version", 0, 0)
def _builtin_version(env) -> String:
    return String.literal(__version__)


@builtin_proc("about", 0, 0)
def _builtin_about(env) -> Unspecified:
    io.write_current_output(about_text())
    return Unspecified()
