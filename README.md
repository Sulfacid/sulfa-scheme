# Sulfa Scheme (Acidified)

A Scheme interpreter based on [R5RS](https://conservatory.scheme.org/schemers/Documents/Standards/R5RS/).

## Differences from R5RS

- No environment specifier, `(eval expr)` evaluates in the current environment. `scheme-report-environment`, `null-environment`, and `interaction-environment` are not provided.
- Provides CS61A-style `define-macro` (unhygienic).
- `string->number` raises an error instead of returning `#f` when a decimal format is used outside radix 10.
- `nil` is a built-in symbol binded with `()`.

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
```
