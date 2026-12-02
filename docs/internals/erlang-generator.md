---
audience: maintainer
source_modules:
  - onedata-errors/generators/erlang/gen_erl.py
  - onedata-errors/generators/erlang/definitions.py
  - onedata-errors/generators/erlang/arg_types.py
  - onedata-errors/generators/erlang/args_code.py
  - onedata-errors/generators/erlang/render.py
  - onedata-errors/generators/erlang/constants.py
  - onedata-errors/generators/erlang/error_module.py
  - onedata-errors/generators/erlang/headers.py
  - onedata-errors/generators/erlang/od_error.py
  - onedata-errors/generators/erlang/errors_module.py
  - onedata-errors/generators/erlang/errno.py
  - onedata-errors/generators/erlang/templates
  - ctool/scripts/generate_errors.sh
source_commits:
  onedata-errors: 6539e92
  ctool: ece285af
---

# The Erlang generator

The generator is a function from the definitions to text:
`generate(definitions_dir, version)` loads and checks every definition, and
returns each generated file as a path and its content. Nothing is written
until all of it is built, so a definition that the generator refuses leaves the
previous output as it was. `make erlang` writes the result to
`generated/erlang/`, and ctool's build copies it into ctool, where the
services' code uses it.

The modules of `generators/erlang/` that build each file, and the path the files
take to ctool; `errno.py` and `errors_module.py` use no definition, only the
POSIX codes of `constants.py`. The diagram leaves out `gen_erl.py`, the entry
point that runs the loader and the builders and writes the files, and
`render.py`, the filler of each builder's [template](#files-and-templates) in
`templates/`.

```mermaid
---
config:
  layout: dagre
  look: classic
  flowchart:
    nodeSpacing: 15
    rankSpacing: 40
---
flowchart TD
    %% Layout: the files are listed in the subgraph in the order of their row,
    %% which keeps the three builders of the error groups together and the
    %% frame's title between two edges; the edge to ctool leaves under the first
    %% of them. The long edge to ctool makes room for its label, and
    %% `direction TB` sets ctool's two folders side by side. Mermaid 10.9
    %% starts an edge that leaves a frame straight down a rank below it, so
    %% its label says that the edge carries all six files.
    Defs[("📄 definitions/<br/>#lt;category#gt;/#lt;name#gt;.yaml")] --> Loader[["🧩 definitions.py<br/>loads and checks"]]
    Loader --> Groups["🧾 error groups<br/>one per category"]
    Errno[["🧩 errno.py"]] --> ErrnoHrl
    ErrorsModule[["🧩 errors_module.py"]] --> ErrorsErl
    Groups --> ErrorModule[["🧩 error_module.py<br/>with args_code.py, arg_types.py"]]
    Groups --> OdErrorPy[["🧩 od_error.py"]]
    Groups --> Headers[["🧩 headers.py"]]
    Errno -->|"errno() type"| OdErrorPy
    Errno -->|"is_posix_code/1,<br/>posix_codes/0 clauses"| ErrorsModule
    ErrorModule --> TypesErl
    OdErrorPy --> OdErrorErl
    Headers --> ErrorAttrsHrl
    Headers --> ErrorsHrl
    subgraph Out["📁 generated/erlang/"]
        ErrorAttrsHrl[("📄 error_attrs.hrl")]
        ErrorsHrl[("📄 errors.hrl")]
        TypesErl[("📄 types/#lt;category#gt;/<br/>od_error_#lt;name#gt;.erl")]
        OdErrorErl[("📄 od_error.erl<br/>with the version")]
        ErrorsErl[("📄 errors.erl")]
        ErrnoHrl[("📄 errno.hrl")]
    end
    Out --->|"all six files,<br/>copied by generate_errors.sh"| Ctool
    subgraph Ctool["ctool"]
        direction TB
        Include[("📁 include/<br/>the headers")]
        Src[("📁 src/errors/<br/>the modules")]
    end

    classDef module fill:#ffffff,stroke:#59636e,stroke-width:1.5px,color:#000000,font-weight:600
    classDef data fill:#ddc7ff,stroke:#5d3888,stroke-width:1.5px,color:#000000,font-weight:600
    classDef neutral fill:#ffffff,stroke:#59636e,stroke-width:1.5px,color:#000000,font-weight:600
    classDef group fill:none,stroke:#848d97,stroke-width:1px
    class Loader,Headers,OdErrorPy,ErrorModule,Errno,ErrorsModule module
    class Groups neutral
    class Defs,ErrorAttrsHrl,ErrorsHrl,OdErrorErl,TypesErl,ErrnoHrl,ErrorsErl,Include,Src data
    class Out,Ctool group
```

## Loading and checking

<sub>source:
`onedata-errors/generators/erlang/definitions.py#load_definitions`,
`onedata-errors/generators/erlang/arg_types.py#resolve`,
`onedata-errors/generators/erlang/error_module.py#_error_module`,
`#_check_erlang_vars`, `#_check_printed_nullable_args`,
`onedata-errors/generators/erlang/headers.py#_check_macro_names`,
`onedata-errors/generators/erlang/render.py#template_macros`</sub>

`load_definitions` reads `definitions/` into error groups, one per category
directory, each holding an `OdError` per definition with its `ErrorArg`s. An
argument's type is a `TypeRef`, the type as the definition names it; see
[Argument types and their code](#argument-types-and-their-code). The loader
checks the rules of the format and most of the Erlang generator's own limits
that the [reference](../reference.md#a-definition) lists, and also refuses a
`definitions/` without a definition. The builders check the rest, each where
the Erlang code that it guards arises, and one check of their own, the last
row:

| Check | Function |
|---|---|
| a list of a type that the Erlang code can't print | `resolve`, called by `_error_module` |
| two variables of one name, from the arguments' names and the generated code's own | `_check_erlang_vars` |
| a `nullable` argument in the description whose type isn't printed with `~ts`; see [below](#argument-types-and-their-code) | `_check_printed_nullable_args` |
| an error's macro that is another error's `?ERR_<NAME>_ID` or `?ERR_<NAME>_TYPE`, or one that a template defines, such as `?ERR_UNRECOGNIZED_ERROR` | `_check_macro_names`, with `template_macros` of `render.py` |
| a type without Erlang code, which a test keeps from happening | `resolve` |

`template_macros` collects the macro of every `-define` in every template of
`templates/`, so a macro added to a template is checked without any other
change.

A refused definition stops `make erlang` with a Python traceback, whose last
line names the check and the definition's file, such as:

```text
ValueError: Invalid class 'NO_SUCH_CLASS' in definitions/general/service_unavailable.yaml. Must be one of: …
```

## Files and templates

<sub>source: `onedata-errors/generators/erlang/gen_erl.py#generate`,
`onedata-errors/generators/erlang/render.py#fill_template`, `#escape_text`,
`#binary_literal`, `#substitute`</sub>

| Output | Built by | Holds |
|---|---|---|
| `errno.hrl` | `errno.py` | a macro per POSIX error code (`?EXXX`), and the aliases of `ERRNO_ALIASES` |
| `error_attrs.hrl` | `headers.py` | the `id` of every error and the name of its module, as macros, and a map from `id` to module |
| `errors.hrl` | `headers.py` | the error macros (`?ERR_*`) and the record definitions |
| `errors.erl` | `errors_module.py`, with clauses from `errno.py` | the interface that a service calls: `to_json/1`, `from_json/1`, `to_http_code/1`, `to_errno/1`, `is_known_error/1`, `is_posix_code/1`, and `posix_codes/0` |
| `od_error.erl` | `od_error.py`, with the `errno()` type from `errno.py` | the behaviour specification, the common types, and utility functions, such as the formatting of a description |
| `types/<category>/od_error_<name>.erl` | `error_module.py` | a module per error, which implements the `od_error` behaviour for it |

Each file is built from a template in `templates/` with `{name}` placeholders
that the builder fills. Only the names that the builder gives are replaced, so
the Erlang in a template keeps its braces as written, except a `{name}` of
lowercase letters and underscores, which is read as a placeholder: write a
tuple of one atom with spaces, `{ ok }`. A name that the template lacks stops
the generator with `ValueError: Template <file> has no {<name>}`, and a
placeholder that the builder doesn't give stops it with `ValueError: Template
<file> has {<name>}, which nothing fills`.

A definition's texts, the description, the hint, and `print_if_null`, go into
Erlang literals through `escape_text`, which escapes backslashes, quotes, and
newlines, and `binary_literal`, which adds `/utf8` to a binary of text beyond
ASCII: without it, a binary literal keeps only the low byte of each
character. A description with placeholders becomes the format string of
`od_error:format_description/2` in a pass of its own, before any template
takes it: `substitute` replaces each `{name}` with the control sequence of its
argument or macro, and leaves other braces as text. The template's placeholder
rule never sees a definition's text, since `fill_template` doesn't search a
value that it puts in.

`version` is the first eight characters of the repository's commit, from
`git rev-parse HEAD`, or `unknown` when git can't give the commit: without git,
or when git can't reach the repository's `.git`, as in a container that mounts
a worktree alone. `od_error.erl` carries it, and the `ctx` of every generated
error that the service raises reports it as `onedataErrorsRevision`.

## Argument types and their code

<sub>source: `onedata-errors/generators/erlang/definitions.py#parse_type`,
`onedata-errors/generators/erlang/arg_types.py#ARG_TYPES`, `#resolve`,
`onedata-errors/generators/erlang/args_code.py#encode_arg`</sub>

The loader reads an argument's `type` into a `TypeRef`, which holds the type's
name and its parameter: a name of `NAMED_TYPES`, the types that the format
knows, or `List` with the `TypeRef` of its elements, or `Enum` with its values.
A `TypeRef` names no Erlang, so that a generator for another language can read
the types as the definitions name them. `resolve` in `arg_types.py` turns a
`TypeRef` into an `ArgType`: a format control sequence and three Erlang
expressions; see [The rules of an
expression](../guides/adding-an-argument-type.md#the-rules-of-an-expression).
A named type is a row of `ARG_TYPES`. A test checks that `NAMED_TYPES` and
`ARG_TYPES` have the same names. The other two are built:

- **`List`** — the element's expressions, applied by `lists:map`: as
  `fun automation:store_type_to_json/1` when an expression is a single call on
  its placeholder, and otherwise in a `fun(Element) -> … end`; an expression
  that is only its placeholder gives the list no code. The description
  prints the elements' JSON forms with `od_error:format_csv/1`, so `resolve`
  refuses an element type that prints anything else, or prints with anything
  but `~ts`; a list of lists is refused too.
- **`Enum`** — a `case` with a clause per value, from the atom to the binary
  and back, so that encoding or decoding any other value raises. A value that
  Erlang reads as a keyword, such as `end`, is quoted as an atom: `'end'`.

`args_code.py` turns an argument into the lines of the error module's
`to_json/1` and `from_json/1`: it puts the argument's variables in the
expressions' placeholders, and gives an expression that is only its placeholder
no line of its own.

A `nullable` argument is `undefined` in Erlang and `null` in JSON, and its code
takes one of two forms. When the description doesn't print the argument, or
prints its JSON form with no `print_if_null`, one variable holds the JSON form,
and the description prints that variable. For a type without code for its JSON
form, the code is a single line; for a type with such code, it's a `case` that
gives `null` for `undefined`. The single line:

```erlang
NoJsonValuePrintedJson = utils:undefined_to_null(NoJsonValuePrinted),
```

Otherwise, a `case` binds a pair, the JSON form and the printed form, here
for `print_if_null: nothing`; without `print_if_null`, an `undefined` value
gives `{null, null}`:

```erlang
{NoJsonValuePrintedJson, NoJsonValuePrintedPrint} = case NoJsonValuePrinted of
    undefined ->
        {null, <<"nothing">>};
    _ ->
        {NoJsonValuePrinted, NoJsonValuePrinted}
end,
```

The description prints the null with the type's `fmt_control_sequence`, so a
type printed with anything but `~ts` would print `print_if_null` as bytes, or
fail; the error module's builder refuses such an argument in the description.

## Erlang-specific keys

<sub>source:
`onedata-errors/generators/erlang/error_module.py#_generate_to_json_callback`,
`#_generate_from_json_callback`, `#_generate_to_http_code_callback`,
`#_generate_to_errno_callback`, `#_collect_format_placeholders`,
`#_error_module`,
`onedata-errors/generators/erlang/definitions.py#_load_error_definition`</sub>

Each key that only this generator reads takes the place of a part of the
error's module, or adds to it:

| Key | In the error's module |
|---|---|
| `x-erl-to_json` | `to_json/1`, as written, in place of the generated function |
| `x-erl-from_json` | `from_json/1`, as written |
| `http_code` as Erlang code | `to_http_code/1`, as written; a number gives a clause that returns the number's macro |
| `x-erl-to_errno` | `to_errno/1`, as written; without it, `to_errno/1` returns `{true, ?ERRNO}` for the error's errno, its class's or its override, and `false` for an error with none |
| `x-erl-headers` | `include` gives an `-include` line per header; each alias of `macros` in the description prints the macro, with its `fmt_control_sequence`, `~ts` by default |
| `deprecated` | none: the definition is dropped after these checks: its keys and the kinds of their values, except those of `description` and `frozen`; a camelCase `id`; each argument; its class; its `x-erl-to_json`, `x-erl-from_json`, `x-erl-to_errno`, and `x-erl-headers`; a blank `http_code` given as text. The other rules aren't checked for it |

The four `deprecated` errors are written by hand: their macros, such as
`?ERROR_NOT_FOUND`, and their cases in `errors.erl` are in the templates, and
their modules in `ctool/src/errors/deprecated_types/`.

<!-- FLAG: VFS-12637 changes this: the four errors are generated like the others, and `deprecated` goes -->

## The way to ctool

<sub>source: `ctool/scripts/generate_errors.sh`</sub>

ctool keeps this repository as its `onedata_errors` submodule and tracks the
generated files in git. Its build runs `generate_errors.sh`, which:

1. Compares the submodule's commit with the one in `.errors_generated_from`, a
   file that git ignores; when they're equal, it stops.
2. Otherwise, as in a fresh checkout without the file, runs `make erlang` with
   the system `python3`.
3. Copies the headers to `include/`, `errno.hrl` to `include/posix/`.
4. Copies the modules to `src/errors/`, replacing `types/` whole.
5. Writes the submodule's full commit to `.errors_generated_from`.

When `make erlang` fails, as on a definition that the generator refuses, the
script prints `Error: make erlang failed with code`, followed by the exit code,
and stops: it copies nothing and records no commit in `.errors_generated_from`,
so ctool keeps the files of the last generation, and the next build tries again.

## Tests

<sub>source:
`onedata-errors/tests/test_golden.py#test_generated_files_match_expected`</sub>

The golden test compares with `tests/golden/expected/` every file generated
from `tests/golden/definitions/`: the error modules and the files that all
errors share. The checks of [Changing the Erlang
generator](../guides/changing-the-generator.md) run it. The definitions are in
groups, each covering a part of the generator:

| Group | Covers |
|---|---|
| `types/` | an argument of every named type, in `all_types.yaml`; a test checks that it lacks none |
| `variants/` | the ways in which an argument's code can differ, below |
| `lists/` | `List` of a type without code, of a type whose code is a call, of one whose code needs a `fun`, and a `nullable` list |
| `enums/` | `Enum` with values that are Erlang keywords, a `nullable` `Enum`, and a list of an enum |
| `hooks/` | the Erlang-specific keys: `x-erl-to_json`, `x-erl-from_json`, `x-erl-to_errno`, `http_code` as Erlang code, and `x-erl-headers` with a header file and a macro printed with `~B` |
| `texts/` | backslashes, quotes, and characters beyond ASCII, in a description with placeholders and one without, a hint, and `print_if_null` |

An argument's code can differ in its JSON form, the value as it is or
computed, and in what the description prints: nothing, the value, the JSON
form, or what a computation gives. The variants cover the combinations:

| The argument | Its definitions | Combinations |
|---|---|---|
| plain | `plain.yaml` | all eight |
| `nullable` | `nullable.yaml`, `nullable_json.yaml` | all eight |
| with `print_if_null` | `print_if_null.yaml` | the six that print it |

The variants use types of the test's own, `FIXTURE_TYPES` in
`tests/test_golden.py`, one for each way of encoding and printing, so that a
change to a real type changes no variant's expected module.

The real definitions are checked by `tests/test_definitions.py`.
