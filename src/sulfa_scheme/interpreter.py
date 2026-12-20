from .environment import Environment
from .datatypes import DataType, Unspecified
from .datatypes.io import InputPort, OutputPort
from .builtins import BUILTIN_CATALOG
from .builtins import load_builtins, builtin_proc, bind_builtin
from .special_forms import load_special_forms
from .evaluator import scheme_evaluate, scheme_render
from .reader import scheme_read
from .exception import SchemeError
from . import trace, io_context
from .streams import InputStream, OutputStream, StdInputStream, StdOutputStream

from dataclasses import dataclass


@dataclass
class EvalResult:
    """Result of one scheme evaluation.
    
    - `value`: the last evaluated value on success and `None` on error.
    - `error`: the raised `SchemeError`, or `None` on success.
    """
    value: DataType | None = None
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
        result = interp.try_eval_source("(+ 1 1)")
    
    Each instance owns its global environment, builtin configuration and I/O ports.
    Configuration methods must be called before `boot()`.
    """
    def __init__(self, input_stream: InputStream | None = None, output_stream: OutputStream | None = None):
        """Create an unbooted interpreter.
        
        `input_stream` and `output_stream` are Python-level streams used for Scheme I/O.
        If omitted, per-instance wrappers around stdin/stdout are created.
        """
        self.booted = False

        self.global_env = None

        self._builtin_table = {}
        for k, v in BUILTIN_CATALOG.items():
            self._builtin_table[k] = v

        in_stream = input_stream if input_stream is not None else StdInputStream()
        out_stream = output_stream if output_stream is not None else StdOutputStream()
        self._input_port = InputPort(in_stream)
        self._output_port = OutputPort(out_stream)

    def _ensure_not_booted(self):
        if self.booted:
            raise RuntimeError("interpreter already booted")

    def _ensure_booted(self):
        if not self.booted:
            raise RuntimeError("interpreter not booted. call boot()")

    def exclude_builtin(self, *names: str):
        """Remove builtin procedures from this interpreter before boot.

        Unknown names are ignored. Special forms cannot be excluded.
        Raises RuntimeError if the interpreter has already booted.
        """
        self._ensure_not_booted()
        for name in names:
            if name in self._builtin_table:
                self._builtin_table.pop(name)

    def install_builtin(self, name: str, datum: DataType):
        """Bind a Scheme value as a builtin under `name` before boot.

        Overrides any catalog builtin with the same name.
        Raises RuntimeError if the interpreter has already booted.
        """
        self._ensure_not_booted()
        bind_builtin(name, datum, self._builtin_table)

    def builtin_proc_installer(self, name: str, min_args: int, max_args: int | None):
        """Return a decorator installing a Python callable as a builtin proc.
        
        The decorated function is called as `fn(env, *args)`, 
        and must return a Scheme `DataType`
        Raises RuntimeError if the interpreter has already booted.
        """
        self._ensure_not_booted()
        return builtin_proc(name, min_args, max_args, self._builtin_table)

    def boot(self):
        """Initialize the global environment and install builtins/special forms.
        """
        self._ensure_not_booted()
        env = Environment(None)
        load_builtins(env, self._builtin_table)
        load_special_forms(env)
        self.global_env = env
        self.booted = True

    def eval_source(self, source: str) -> DataType:
        self._ensure_booted()
        assert self.global_env is not None
        with trace.context(), io_context.use_ports(self._input_port, self._output_port):
            res: DataType = Unspecified()
            for expr in scheme_read(source):
                res = scheme_evaluate(self.global_env, expr)
            return res

    def eval_datum(self, datum: DataType) -> DataType:
        self._ensure_booted()
        assert self.global_env is not None
        with trace.context(), io_context.use_ports(self._input_port, self._output_port):
            return scheme_evaluate(self.global_env, datum)

    def try_eval_source(self, source: str) -> EvalResult:
        try:
            return EvalResult(value=self.eval_source(source))
        except SchemeError as error:
            return EvalResult(error=error)

    def render(self, value: DataType) -> str:
        return scheme_render(value)
