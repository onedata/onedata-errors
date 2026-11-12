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
  onedata-errors: d42d587
  ctool: cc431355
---

# The Erlang generator

The generator is a function from the definitions to text:
`generate(definitions_dir, version)` loads and checks every definition, and
returns each generated file as a path and its content. Nothing is written
until all of it is built, so a definition that the loader refuses leaves the
previous output as it was. `make erlang` writes the result to
`generated/erlang/`, and ctool's build copies it into ctool, where the
services' code uses it.

The modules of `generators/erlang/` that build each file, and the path the files
take to ctool; `errno.py` and `errors_module.py` take no definition, only the
POSIX codes of `constants.py`. It leaves out `gen_erl.py`, which runs the loader
and the builders and writes the files, and `render.py`, through which each
builder fills its template in `templates/`.

```mermaid
---
config:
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
`onedata-errors/generators/erlang/definitions.py#load_definitions`</sub>

`load_definitions` reads `definitions/` into error groups, one per category
directory, each holding an `OdError` per definition with its `ErrorArg`s. The
checks that refuse a definition, listed in the
[reference](../reference.md#a-definition), are all here. A refused definition
stops `make erlang` with a Python traceback, whose last line names the check
and the definition's file, such as:

```text
ValueError: Invalid class 'NO_SUCH_CLASS' in definitions/general/service_unavailable.yaml. Must be one of: …
```

A missing required key ends the traceback with the key alone, such as
`KeyError: 'id'`, without the file. So does a placeholder of the description
that is neither an argument nor a macro, such as a misspelled `authError` in
`KeyError: 'authErorr'`, which the loader lets through and the error module's
builder stops on; the tests of `make check` catch it first, but ctool's build
runs no tests.

## Files and templates

<sub>source: `onedata-errors/generators/erlang/gen_erl.py#generate`,
`onedata-errors/generators/erlang/render.py#fill_template`</sub>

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

`version` is the first eight characters of the repository's commit, from
`git rev-parse HEAD`, or `unknown` when git can't give the commit: without git,
or when git can't reach the repository's `.git`, as in a container that mounts
a worktree alone. `od_error.erl` carries it, and the `ctx` of every generated
error that the service raises reports it as `onedataErrorsRevision`.

## Argument types and their code

<sub>source: `onedata-errors/generators/erlang/arg_types.py#ARG_TYPES`,
`onedata-errors/generators/erlang/args_code.py#encode_arg`</sub>

A type is a row of `ARG_TYPES`: a format control sequence and three Erlang
expressions, whose rules are in CONTRIBUTING's [Type
attributes](../../CONTRIBUTING.md#type-attributes). `args_code.py` turns an
argument into the lines of the error module's `to_json/1` and `from_json/1`: it
puts the argument's variables in the expressions' placeholders, and gives an
expression that is only its placeholder no line of its own.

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
fail; the loader refuses such an argument in the description.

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
| `deprecated` | none: the definition is dropped after the checks of its `x-erl-to_json`, `x-erl-from_json`, and `x-erl-to_errno`, each argument, and its class; the other rules aren't checked for it |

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

When `make erlang` fails, as on a definition that the loader refuses, the script
prints `Error: make erlang failed with code`, followed by the exit code, and
stops: it copies nothing and records no commit in `.errors_generated_from`, so
ctool keeps the files of the last generation, and the next build tries again.

## Tests

<sub>source:
`onedata-errors/tests/test_golden.py#test_generated_files_match_expected`</sub>

The golden test, which the [checks in
CONTRIBUTING](../../CONTRIBUTING.md#changing-the-erlang-generator) run, compares
with `tests/golden/expected/` every file generated from
`tests/golden/definitions/`: the error modules and the files that all errors
share. In the definitions, `types/all_types.yaml` holds an argument of every
type. The definitions under `variants/` cover the ways in which an
argument's code can differ: its JSON form is the value as it is, or computed;
and the description doesn't print it, prints the value, prints the JSON form, or
prints what a computation gives.

| The argument | Its definitions | Combinations |
|---|---|---|
| plain | `plain.yaml` | all eight |
| `nullable` | `nullable.yaml`, `nullable_json.yaml` | all eight |
| with `print_if_null` | `print_if_null.yaml` | the six that print it |

No real type has its JSON form as it is and prints that form, so the test adds
a type of its own for that combination, `FixtureJsonPrinted`. The real
definitions are checked by `tests/test_definitions.py`.
