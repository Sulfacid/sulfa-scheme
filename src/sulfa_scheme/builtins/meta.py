import platform

from . import builtin_proc
from .. import io_context
from .. import __version__
from ..datatypes import Unspecified
from ..datatypes.text import String


NAME = "Sulfa Scheme (Acidified)"
DESCRIPTION = "An R5RS-based Scheme interpreter."
NOT_IMPLEMENTED = ""


def about_text() -> str:
    lines = [
        f"{NAME} {__version__}",
        DESCRIPTION,
        f"Running on Python {platform.python_version()} ({platform.system()})",
        f"See README for differences from R5RS, or use (help name)."
    ]
    if NOT_IMPLEMENTED:
        lines.extend(["", f"Not implemented: {NOT_IMPLEMENTED}"])
    return "\n".join(lines) + "\n"


@builtin_proc("version", 0, 0, display_params=(), doc=
    "Return the version of this interpreter as a string.")
def _builtin_version(env) -> String:
    return String.literal(__version__)


@builtin_proc("about", 0, 0, display_params=(), doc=
    "Write information about this interpreter to the current output port.\n"
    "Returns an unspecified value.")
def _builtin_about(env) -> Unspecified:
    io_context.write_current_output(about_text())
    return Unspecified()
