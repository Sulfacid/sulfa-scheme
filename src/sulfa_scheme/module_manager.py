from __future__ import annotations
from .datatypes import DataType, Unspecified
from .datatypes.syntax import SyntaxTransformer
from .environment import Environment, IdentifierKey, Binding
from .evaluator.core import Transition, make_seq_transition, KontFrame
from .exception import ModuleError
from .streams import FileInputStream
from .reader import read_all


from contextvars import ContextVar
from contextlib import contextmanager
from pathlib import Path
from dataclasses import dataclass, field
from typing import Callable, Sequence
import importlib.util
import sys


MODULE_LIBS = Path(__file__).parent / "libs"


@dataclass
class ModuleData:
    name: str
    env: ModuleEnv | None = None
    export_names: list[str] = field(default_factory=list)
    exports: dict[str, Binding] = field(default_factory=dict)


MODULE_CATALOG: dict[str, Callable[[Environment], None]] = {}


class ModuleEnv(Environment):
    def __init__(self, parent: Environment | None, *, is_scope_top=False, module_data: ModuleData):
        super().__init__(parent, is_scope_top=is_scope_top)
        self.module_data = module_data
        module_data.env = self


class ModuleManager:
    def __init__(self, base_env: Environment, *, user_paths: Sequence[Path] = ()):
        self.base_env = base_env
        self.user_paths = user_paths
        self._cache: dict[str, ModuleData] = {}
        self._loading: list[str] = []

    def import_module(self, name: str, importing_env: Environment) -> Transition:
        if not name or "/" in name or "\\" in name or name in (".", ".."):
            raise ModuleError(f"invalid module name: {name}")

        target = importing_env.scope_top()
        cached = self._cache.get(name)
        if cached is not None:
            self.bind_exports(cached, target)
            return Transition.one_value(Unspecified())

        if name in self._loading:
            raise ModuleError("circular module import: " + " -> ".join([*self._loading, name]))

        for base in self.user_paths:
            path = base / f"{name}.scm"
            if path.is_file():
                return self._do_import_scm(name, path, target)

        scm_path = MODULE_LIBS / f"{name}.scm"
        py_path = MODULE_LIBS / f"{name}.py"

        if scm_path.is_file():
            return self._do_import_scm(name, scm_path, target)
        if py_path.is_file() or name in MODULE_CATALOG:
            res = self._do_import_python(name, py_path, target)
            if res is not None:
                return res

        raise ModuleError(f"unknown module: {name}")

    def _new_module(self, name: str) -> ModuleData:
        env = ModuleEnv(self.base_env, is_scope_top=True, module_data=ModuleData(name))
        return env.module_data

    def _do_import_scm(self, name: str, path: Path, target: Environment) -> Transition:
        stream = FileInputStream(str(path))
        try:
            exprs = read_all(stream)
        finally:
            stream.close()

        data = self._new_module(name)
        self._loading.append(name)
        assert data.env is not None
        seq = make_seq_transition(data.env, tuple(exprs), Unspecified())
        return Transition(
            seq.control,
            (_ImportFinishFrame(self, data, target),) + seq.kontframes,
        )

    def _do_import_python(self, name: str, path: Path, target: Environment) -> Transition | None:
        if name not in MODULE_CATALOG:
            full_name = f"{__package__}.libs.{name}"
            py_spec = importlib.util.spec_from_file_location(full_name, path)
            assert py_spec is not None and py_spec.loader is not None
            module = importlib.util.module_from_spec(py_spec)
            sys.modules[full_name] = module
            try:
                py_spec.loader.exec_module(module)
            except BaseException:
                sys.modules.pop(full_name, None)
                raise

        installer = MODULE_CATALOG.get(name)
        if installer is None:
            return None

        data = self._new_module(name)
        self._loading.append(name)
        try:
            assert data.env is not None
            installer(data.env)
            data.export_names.extend(key.name for key in data.env.table)
            self._finish_import(data, target)
        except BaseException:
            self._abort_import(name)
            raise
        return Transition.one_value(Unspecified())

    def _finish_import(self, data: ModuleData, target: Environment) -> None:
        try:
            result: dict[str, Binding] = {}
            for export_name in dict.fromkeys(data.export_names):
                assert data.env is not None
                binding = data.env.table.get(IdentifierKey.base(export_name))
                if binding is None:
                    raise ModuleError(f"module `{data.name}` exports undefined name: {export_name}")
                result[export_name] = binding
            data.exports = result
        finally:
            self._abort_import(data.name)
        self._cache[data.name] = data
        self.bind_exports(data, target)

    def _abort_import(self, name: str) -> None:
        if name in self._loading:
            self._loading.remove(name)

    def bind_exports(self, data: ModuleData, target: Environment) -> None:
        for export_name, binding in data.exports.items():
            key = IdentifierKey.base(f"{data.name}/{export_name}")
            target.bind(key, binding.value, kind=binding.kind, doc=binding.doc)


class _ImportFinishFrame(KontFrame):
    def __init__(self, manager: ModuleManager, data: ModuleData, target: Environment):
        self.manager = manager
        self.data = data
        self.target = target

    def resume(self, value) -> Transition:
        try:
            self.manager._finish_import(self.data, self.target)
        except BaseException:
            self.manager._abort_import(self.data.name)
            raise
        return Transition.one_value(Unspecified())

    def on_error(self) -> None:
        self.manager._abort_import(self.data.name)


_current_modulemgr: ContextVar[ModuleManager | None] = ContextVar("module_manager", default=None)


def current_module_mgr() -> ModuleManager:
    mgr = _current_modulemgr.get()
    if mgr is None:
        raise RuntimeError("no current module manager. use context()")
    return mgr


@contextmanager
def context(mgr: ModuleManager):
    token = _current_modulemgr.set(mgr)
    try:
        yield
    finally:
        _current_modulemgr.reset(token)


def module_installer(name: str):
    def reg(fn: Callable[[Environment], None]):
        MODULE_CATALOG[name] = fn
        return fn
    return reg


def module_export(env: Environment, name: str, val: DataType, *, doc: str | None=None):
    assert isinstance(val, DataType)
    kind = "syntax" if isinstance(val, SyntaxTransformer) else "value"
    env.bind(IdentifierKey.base(name), val, kind=kind, doc=doc)
