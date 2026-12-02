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

An argument's `type` says how the generated code encodes its value to JSON,
decodes it from JSON, and prints it in the description. A list or an enum
needs no type of its own: a definition writes `{List: <type>}` or
`{Enum: [<value>, …]}`; see the
[reference](../reference.md#argument-types). A named type is in two places:
`NAMED_TYPES` in `generators/erlang/definitions.py`, the names that the
format knows, and `ARG_TYPES` in `generators/erlang/arg_types.py`, the Erlang
code of each. To add one:

1. Add its name to `NAMED_TYPES`, and an entry to `ARG_TYPES`: the name, and
   an `ArgType` that sets the [attributes](#type-attributes) in which the type
   differs from the defaults. A test checks that `NAMED_TYPES` and
   `ARG_TYPES` have the same names.

   ```python
   "MyType": ArgType(
       fmt_control_sequence="~ts",
       to_json="my_module:to_json({value})",
       from_json="my_module:from_json({json})",
   ),
   ```

   The functions that its expressions call, such as `my_module:to_json/1`,
   live in ctool, where the generated code runs.
2. Add an argument of the type to
   `tests/golden/definitions/types/all_types.yaml`, with its placeholder in
   the description, and write the expected files anew:
   `uv run pytest tests/test_golden.py --update-golden`. The diff of
   `tests/golden/expected/types/od_error_all_types.erl` shows the code that
   the type generates; `errors.hrl` changes with it. A test checks that
   `all_types.yaml` has an argument of every named type.
3. Add the type to the reference's table of
   [argument types](../reference.md#argument-types), with its JSON form.
   When its `fmt_control_sequence` isn't `~ts`, add it also to the types
   printed as a number or a term in the [rules](../reference.md#a-definition)
   that the generator checks; when [a list can hold it](#lists-of-the-type),
   add it to the types of `List` in the table.
4. Run the checks of [Changing the Erlang
   generator](changing-the-generator.md).
5. Commit, and [submit the change](../../CONTRIBUTING.md#submitting-a-change); the team then [takes it to ctool](taking-a-change-to-ctool.md).

## Type attributes

An `ArgType` sets what differs from these defaults:

| Attribute | Decides | Names the value by | Default |
|---|---|---|---|
| `fmt_control_sequence` | the Erlang format control sequence that prints what `to_print` yields, such as `~ts` for a binary | — | `~w` |
| `to_json` | the JSON form of the value | `{value}` | `{value}`, the value as it is |
| `from_json` | the value, from its JSON form | `{json}` | `{json}`, the JSON form as it is |
| `to_print` | what the description prints | `{value}` or `{json}` | `{value}`, the value as it is |

`TokenType` sets all four attributes.

The type of a `nullable` argument that the description prints needs `~ts` as
its `fmt_control_sequence`: the generator refuses any other there.

The last three attributes are Erlang expressions, in which `{value}` stands
for the variable that holds the value, and `{json}` for the one that holds its
JSON form. An expression:

- **Uses its placeholder and no other `{name}`** — `ArgType` refuses, when
  it's built, an expression without its placeholder or with any other, which
  the generator would leave in the Erlang as it is. The check counts every
  word in braces, so a tuple of one atom takes spaces: `{ error }`.
- **Writes Erlang braces as they are** — as in `{ok, _}`.
- **May span several lines** — the lines after the first keep their
  indentation relative to it.
- **Binds no variable** — a second argument of the type in the same error
  would bind it again in the same function, where Erlang reads the second
  binding as a match or refuses it. Match with `_`, and use the placeholder
  again.
- **Generates no code when it's only its placeholder** — the module then uses
  the variable itself, with no line of its own: `to_print="{json}"` prints the
  JSON form as it is.

`DnsServer`'s `to_json` spans several lines and binds no variable:

```python
to_json="""case {value} of
    default -> <<"system defaults">>;
    _ -> element(2, {ok, _} = ip_utils:to_binary({value}))
end""",
```

## Lists of the type

A list of the type, `{List: MyType}`, needs no entry of its own: it applies the
type's expressions to each element, and prints the elements' JSON forms,
comma-separated. So a list takes only a type whose `fmt_control_sequence` is
`~ts`, and whose `to_print` is `{json}`, or `{value}` with `to_json` at its
default; the generator refuses any other.
