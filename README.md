# Sulfa Scheme (Acidified)

A Scheme interpreter based on [R5RS](https://conservatory.scheme.org/schemers/Documents/Standards/R5RS/), available as a CLI and an embeddable Python library.

## Features (differences from R5RS)

- No environment specifier; `(eval expr)` evaluates in the current environment.
  `scheme-report-environment`, `null-environment`, and `interaction-environment` are not provided.
- `string->number` raises an error instead of returning `#f` for invalid number strings.
  Decimal format is only recognized in radix 10.
- `nil` is a builtin variable bound to the empty list `()`.
- `make-string` and `make-vector` without a fill value leave elements uninitialized;
  accessing an uninitialized element raises an error.
- `close-input-port` / `close-output-port` only accept file ports.
- `help` is a special form that prints the type, signature/arity, and documentation of a binding.
  It also documents the auxiliary keywords `syntax-rules`, `else`, `=>`, `unquote`, and `unquote-splicing`.
- Documentation is attached to a binding with `define/doc` and `define-syntax/doc`;
  it belongs to the name in its environment (not to the value itself) and is shown by `help`.
- Extra builtins: `exit`, `about`, `version`, and the alias `call/cc` for `call-with-current-continuation`.
- String literals additionally support the `\n` escape.
- `transcript-on` and `transcript-off` are not provided.
- Character operations are Unicode-aware: character predicates follow Python's Unicode properties,
  case-insensitive comparisons use Unicode case folding, and `char->integer` / `integer->char`
  convert between characters and Unicode code points.
- `import` / `export` provide a simple module system: `(import name)` evaluates the module
  (a `<name>.scm` in user module paths or built-in `libs/`) once in an isolated environment
  and binds its top-level `(export ...)` names as `name/<export>` in the current top-level environment.

### Planned extensions

- `turtle` graphics library

## Installation

Requires Python >= 3.12

```shell
pip install -e .
```

## Usage

```shell
sulfa-scheme                           # start the interactive REPL
sulfa-scheme file.scm                  # run a source file
sulfa-scheme -i file.scm               # run a file, then enter the REPL
sulfa-scheme --interactive file.scm    # same as -i
sulfa-scheme --version                 # print the interpreter version

python -m sulfa_scheme <args>          # alternative
```

## Embedding

`Interpreter` is the public engine API. Each interpreter owns its environment, builtin configuration, and I/O streams; 
instances are independent and can be used concurrently. 
A single instance is not thread-safe and should be evaluated serially.

```python
# example
from sulfa_scheme import Interpreter
from sulfa_scheme.streams import StringInputStream, StringOutputStream

out = StringOutputStream()
interp = Interpreter(
    input_stream=StringInputStream(""),
    output_stream=out,
)
interp.exclude_builtin("exit", "load")
interp.boot()

values = []
with interp.catch_scheme_errors() as scope:
    for expr in interp.read('(display "hello") (+ 1 2)'):
        values.append(interp.eval(expr))

if scope.ok:
    print(interp.render(values[-1]))  # 3
    print(out.getvalue())             # hello
else:
    print(scope.error.desc())
```

- `Interpreter` is created unbooted. Call `exclude_builtin` / `install_builtin` before `boot()`.
- `read(source)` parses Scheme source into top-level datums; 
  `eval(datum)` evaluates one datum; 
  `render(value)` converts a value to its external representation.
- `read` / `eval` raise `SchemeError`. `catch_scheme_errors()` captures a `SchemeError` into an `ErrorScope`; 
  other exceptions such as `KeyboardInterrupt` are not captured.
- `input_stream` / `output_stream` are Python-level `InputStream` / `OutputStream` objects;
  Scheme ports are created internally per evaluation.
