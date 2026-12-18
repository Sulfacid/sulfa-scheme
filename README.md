# Sulfa Scheme (Acidified)

A scheme interpreter based on [R5RS](https://conservatory.scheme.org/schemers/Documents/Standards/R5RS/).

## Differences

- no environment specifier.
- `(eval expr)` has not parameter `env`.
- CS61A `define-macro`.
- `string->number` raises error instead of returns `#f` when meet decimal not in radix 10.