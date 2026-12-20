# Sulfa Scheme (Acidified)

A Scheme interpreter based on [R5RS](https://conservatory.scheme.org/schemers/Documents/Standards/R5RS/), available as a CLI and an embeddable Python library.

## Differences from R5RS

- No environment specifier, `(eval expr)` evaluates in the current environment. `scheme-report-environment`, `null-environment`, and `interaction-environment` are not provided.
- Provides CS61A-style `define-macro` (unhygienic).
- `string->number` raises an error instead of returning `#f` for invalid
  number strings. Decimal format is only recognized in radix 10.
- `nil` is a built-in symbol bound with `()`.

### Not Implemented Yet

- [ ] `define-syntax`, `syntax-rules`, `let-syntax`, `letrec-syntax`
- [ ] `call/cc`, `dynamic-wind`, `values`, `call-with-values`

### Planned extensions

- [ ] `help`
- [ ] `turtle` graphics library

## Installation

Requires Python >= 3.10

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

res = interp.try_eval_source('(display "hello") (+ 1 2)')
if res.ok:
    print(interp.render(res.value))  # 3
    print(out.getvalue())            # hello
else:
    print(res.error.desc())
```

- `Interpreter` is created unbooted. Call `exclude_builtin` / `install_builtin` before `boot()`, 
  then evaluate with `eval_source` / `eval_datum`.
- `eval_source` / `eval_datum` raise `SchemeError`; `try_eval_source` captures it in an `EvalResult`.
- `input_stream` / `output_stream` are Python-level `InputStream` / `OutputStream` objects;
  Scheme ports are created internally per evaluation.
