---
audience: maintainer
source_modules:
  - onedata-errors/generators/erlang/definitions.py
  - onedata-errors/generators/erlang/arg_types.py
  - onedata-errors/tests/golden/definitions/types/all_types.yaml
source_commits:
  onedata-errors: 84b6edf
---

# Adding an argument type

From a value that no type of the format fits to a named type that definitions
can give an argument, with the Erlang code that encodes, decodes, and prints the
type's values.

A list or an enum needs no type of its own: a definition writes
`{List: <type>}` or `{Enum: [<value>, …]}`; see the
[reference](../reference.md#argument-types).

## Prerequisites

- A checkout set up as in CONTRIBUTING's [Setup](../../CONTRIBUTING.md#setup).
- How the generator resolves a type: [The Erlang
  generator](../internals/erlang-generator.md).

## 1. Add the type to `NAMED_TYPES` and `ARG_TYPES`

Add the type's name to `NAMED_TYPES`, the names that the format knows, in
`generators/erlang/definitions.py`. Add an entry to `ARG_TYPES` in
`generators/erlang/arg_types.py`: the name, and an `ArgType` that sets the
[attributes](#type-attributes) in which the type differs from the defaults. A
test checks that `NAMED_TYPES` and `ARG_TYPES` have the same names.

```python
"MyType": ArgType(
    fmt_control_sequence="~ts",
    to_json="my_module:to_json({value})",
    from_json="my_module:from_json({json})",
),
```

The type's expressions call functions that exist where the generated code runs,
in OTP or in ctool, such as `my_module:to_json/1`. ctool needs a function once a
definition uses the type; until then, the type's code is only in the expected
files. A function that ctool lacks goes into ctool with the bump; see [Taking a
change to ctool](taking-a-change-to-ctool.md#3-change-the-code-of-ctool).

### Type attributes

An `ArgType` sets what differs from these defaults:

| Attribute | Decides | Names the value by | Default |
|---|---|---|---|
| `fmt_control_sequence` | the Erlang format control sequence that prints what `to_print` yields, such as `~ts` for a binary | — | `~w` |
| `to_json` | the JSON form of the value | `{value}` | `{value}`, the value as it is |
| `from_json` | the value, from its JSON form | `{json}` | `{json}`, the JSON form as it is |
| `to_print` | what the description prints | `{value}` or `{json}` | `{value}`, the value as it is |

For an entry that sets all four attributes, read `TokenType`'s in
`ARG_TYPES`.

A type whose `fmt_control_sequence` isn't `~ts` can't be the type of a
`nullable` argument that the description prints: the generator refuses such
an argument. So step 3 adds such a type to the reference's rule.

### The rules of an expression

The last three attributes are Erlang expressions. In them, `{value}` stands for
the variable that holds the value, and `{json}` for the one that holds its JSON
form. An expression:

- **Uses its placeholder and no other `{name}`** — when an `ArgType` is built,
  it refuses an expression without its placeholder or with any other: the
  generator would leave any other `{name}` in the Erlang as it is. The check
  counts every word in braces. So a tuple of one atom takes spaces: `{ error }`.
- **Writes Erlang braces as they are** — as in `{ok, _}`.
- **May span several lines** — the lines after the first keep their
  indentation relative to it.
- **Binds no variable** — a second argument of the type in the same error would
  bind it again in the same function. Erlang reads the second binding as a
  match, or refuses it. Match with `_`, and use the placeholder again. A fun's
  parameters are its own. But a parameter named as an argument's variable (the
  argument's name with a capital first letter, such as `MyType` for `myType`)
  shadows that variable. The compiler warns of the shadowing.

An expression that is only its placeholder generates no code: the module
uses the variable itself. A `nullable` argument still gets a line in
`to_json`: it turns `undefined` into `null`. So `to_print="{json}"` prints the
JSON form as it is.

`DnsServer`'s `to_json` spans several lines and binds no variable:

```python
to_json="""case {value} of
    default -> <<"system defaults">>;
    _ -> element(2, {ok, _} = ip_utils:to_binary({value}))
end""",
```

### Lists of the type

A list of the type, `{List: MyType}`, needs no entry of its own: it applies the
type's expressions to each element, and prints the elements' JSON forms,
comma-separated. So a list takes only a type whose `fmt_control_sequence` is
`~ts` and whose `to_print` is `{json}` or, with `to_json` at its default,
`{value}`; the generator refuses any other.

## 2. Add the type to the golden definitions

Add an argument of the type to
`tests/golden/definitions/types/all_types.yaml`, with its placeholder in the
description, and write the expected files anew:

```bash
uv run pytest tests/test_golden.py --update-golden
```

The diff of `tests/golden/expected/types/od_error_all_types.erl` shows the
code that the type generates; `errors.hrl` changes with it. A test checks that
`all_types.yaml` has an argument of every named type.

Read the type's code in the diff: nothing in this repository compiles it. ctool
compiles it only once a definition uses the type. Its compiler doesn't check a
call to another module.

## 3. Add the type to the reference

Add the type to the reference's table of [argument
types](../reference.md#argument-types), with its value, its JSON form, and what
the description prints. When its `fmt_control_sequence` isn't `~ts`, add it also
to the reference's [rule](../reference.md#a-definition) on a `nullable` argument
in the description. When [a list can hold it](#lists-of-the-type), add it to the
types of `List` in the table.

## 4. Run the checks

Run the checks of [Changing the Erlang generator](changing-the-generator.md),
from its step 2. `make check` passes, as do the checks on Python 3.8.

## 5. Submit the change

Commit, and [submit the change](../../CONTRIBUTING.md#submitting-a-change).
[Taking a change to ctool](taking-a-change-to-ctool.md) says how it reaches the
services.

## Checklist

The places that a new argument type touches.

### `onedata-errors`

- [ ] the name in `NAMED_TYPES` and the entry in `ARG_TYPES`
- [ ] an argument of the type in `tests/golden/definitions/types/all_types.yaml`
- [ ] `tests/golden/expected/`, written anew
- [ ] the type's row in the reference's table of [argument
      types](../reference.md#argument-types)
- [ ] for a type whose `fmt_control_sequence` isn't `~ts`, the type in the
      reference's [rule](../reference.md#a-definition) on a `nullable` argument
- [ ] for a type [that a list can hold](#lists-of-the-type), the type among the
      types of `List` in the reference's table

### `ctool`

- [ ] the functions that the type's expressions call, once a definition uses
      the type
