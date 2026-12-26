from .environment import Environment
from .datatypes.io import InputPort, OutputPort
from .builtins import BUILTIN_CATALOG
from .builtins import load_builtins, builtin_proc, bind_builtin
from .special_forms import load_special_forms
from .api import scheme_evaluate, scheme_render, scheme_read
from .exception import SchemeError
from . import trace, io_context, module_manager
from .streams import InputStream, OutputStream, StdInputStream, StdOutputStream

from dataclasses import dataclass
from contextlib import contextmanager
from pathlib import Path


from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .datatypes import DataType


@dataclass
class ErrorScope:
    """Errors captured by Interpreter.catch_scheme_errors()."""
    error: SchemeError | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


class Interpreter:
    """An isolated Scheme interpreter instance. Separate instances can run concurrently.
    
    Typical lifecycle:

        interp = Interpreter(input_stream=..., output_stream=...)
        interp.exclude_builtin("exit")
        interp.boot()
        exprs = interp.read("(+ 1 1)")
        results = [interp.eval(expr) for expr in exprs]
        for result in results:
            print(interp.render(result))
    
    Each instance owns its global environment, builtin configuration and I/O ports.
    Configuration methods must be called before `boot()`.
    """
    def __init__(self, input_stream: InputStream | None = None, output_stream: OutputStream | None = None):
        """Create an unbooted interpreter.
        
        `input_stream` and `output_stream` are Python-level streams used for Scheme I/O.
        If omitted, per-instance wrappers around stdin/stdout are created.
        """
        self.booted = False

        self.base_env = None
        self.global_env = None

        self._builtin_table = {}
        for k, v in BUILTIN_CATALOG.items():
            self._builtin_table[k] = v

        in_stream = input_stream if input_stream is not None else StdInputStream()
        out_stream = output_stream if output_stream is not None else StdOutputStream()
        self._input_port = InputPort(in_stream)
        self._output_port = OutputPort(out_stream)
        self._module_manager = None
        self._user_module_paths = []

    def _ensure_not_booted(self):
        if self.booted:
            raise RuntimeError("interpreter already booted")

    def _ensure_booted(self):
        if not self.booted:
            raise RuntimeError("interpreter not booted. call boot()")

    def exclude_builtin(self, *names: str):
        """Remove builtin procedures from this interpreter before boot.

        Unknown names are ignored. Special forms cannot be excluded.
        Raises `RuntimeError` if the interpreter has already booted.
        """
        self._ensure_not_booted()
        for name in names:
            if name in self._builtin_table:
                self._builtin_table.pop(name)

    def install_builtin(self, name: str, datum: DataType, *, doc: str | None=None):
        """Bind a Scheme value as a builtin under `name` before boot.

        Overrides any catalog builtin with the same name.
        Raises `RuntimeError` if the interpreter has already booted.
        """
        self._ensure_not_booted()
        bind_builtin(name, datum, table=self._builtin_table, doc=doc)

    def builtin_proc_installer(self, name: str, min_args: int, max_args: int | None, *, aliases=(), returns_transition=False, 
                               display_params: tuple[str, ...] | None=None, doc: str | None=None):
        """Return a decorator installing a Python callable as a builtin proc.
        
        The decorated function is called as `fn(env, *args)`.
        By default, it must return a Scheme `DataType`.
        when `returns_transition` is on, it must handle the CEK itself by returning a `Transition`. 
        (for more, see `evaluator.core.Transition`)

        Raises `RuntimeError` if the interpreter has already booted.
        """
        self._ensure_not_booted()
        return builtin_proc(name, min_args, max_args, table=self._builtin_table, 
                            aliases=aliases, returns_transition=returns_transition,
                            display_params=display_params, doc=doc)

    def add_user_module_path(self, *paths: Path):
        """Add a user path for module searching."""
        self._ensure_not_booted()
        for p in paths:
            self._user_module_paths.append(p)

    def boot(self):
        """Initialize the global environment and install builtins/special forms.
        """
        self._ensure_not_booted()
        base = Environment(None)
        load_builtins(base, table=self._builtin_table)
        load_special_forms(base)
        base.freeze()
        file_env = Environment(base, is_scope_top=True)
        self.base_env = base
        self.global_env = file_env
        self.booted = True
        self._module_manager = module_manager.ModuleManager(base, user_paths=self._user_module_paths)

    def read(self, source: str) -> list[DataType]:
        self._ensure_booted()
        assert self.global_env is not None
        with trace.context(), io_context.use_ports(self._input_port, self._output_port):
            return scheme_read(source)

    def eval(self, datum: DataType) -> DataType:
        self._ensure_booted()
        assert self.global_env is not None
        assert self._module_manager is not None
        with (
            trace.context(), 
            io_context.use_ports(self._input_port, self._output_port),
            module_manager.context(self._module_manager)
        ):
            return scheme_evaluate(self.global_env, datum)

    def render(self, res: DataType) -> str:
        self._ensure_booted()
        assert self.global_env is not None
        return scheme_render(res)

    @contextmanager
    def catch_scheme_errors(self):
        """Capture a SchemeError raised inside the block.

        `KeyboardInterrupt`, `SystemExit`, `RuntimeError` and other Python errors
        are not captured.
        """
        scope = ErrorScope()
        try:
            yield scope
        except SchemeError as error:
            scope.error = error
