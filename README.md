# onedata-errors

`onedata-errors` holds the definitions of the errors that Onedata services
report, and the generators that turn them into error-handling code. An error
is defined once, in a YAML file: its ID, its description, its HTTP status
code, and, when it has them, its arguments and its POSIX error code. Every
service then handles the error and reports it in its REST API the same
way.

A definition reaches a service in three steps:

1. You define the error in a YAML file under `definitions/`; see
   [Defining an error](#defining-an-error).
2. A generator turns the definitions into code; see
   [Generating the code](#generating-the-code). Erlang is the only target,
   in `generators/erlang/`.
3. You take the change to ctool, the library that the Erlang services share:
   its build runs the generator, and its repository holds the generated
   code; see [Taking a change to ctool](#taking-a-change-to-ctool). A service
   gets the error when it moves to that commit of ctool.

## Generating the code

You need:

- **[uv](https://docs.astral.sh/uv/)** — creates `.venv` with the
  dependencies.
- **`git`** — the generator stamps the repository's commit into
  `od_error.erl`, and writes `unknown` without it.
- **Docker** — runs the builder image of `make builder-check`; nothing else
  needs it.

```bash
make sync                             # create .venv (uv sync)
make erlang PYTHON=.venv/bin/python   # generate with the Python of .venv
```

`make erlang` without `PYTHON` runs the `python3` on your `PATH`, which then
needs PyYAML, the generator's only dependency. ctool's build runs it that
way.

The generator reads `definitions/` and writes to `generated/erlang/`, both
relative to the repository root. Git ignores the output here: it's committed
in ctool. You don't have to run the generator to add a definition, because
`make check` runs it too; run it to see what a definition turns into.

| Output | Holds |
|---|---|
| `errno.hrl` | a macro per POSIX error code (`?EXXX`) |
| `error_attrs.hrl` | the ID of every error and the name of its module, as macros, and a map from ID to module |
| `errors.hrl` | the error macros (`?ERR_*`) and the record definitions |
| `errors.erl` | the interface that a service calls: `to_json/1`, `from_json/1`, `to_http_code/1`, `to_errno/1`, `is_known_error/1`, `is_posix_code/1`, and `posix_codes/0` |
| `od_error.erl` | the behaviour specification, the common types, and utility functions |
| `types/` | a module per error, in a directory per category; each implements the `od_error` behaviour for its error, and a [deprecated](#erlang-specific-keys) error has none |

## Development

ruff lints and formats the generator, mypy type-checks it, and pytest tests
it, all through uv:

```bash
make format          # autofix + format (run before committing)
make check           # lint, type-check, and test
make builder-check   # generator output on the builder's Python 3.8 (requires docker)
```

`make help` lists all targets. The tests in `tests/` check the consistency of
the error definitions (unique IDs and names, known HTTP codes, resolvable
description placeholders) and run the generator end to end.

### The generator's code and Python 3.8

ctool's build runs the generator with the system `python3` of the builder
image, without uv, and that's Python 3.8. For the generator's code this
means:

- **`make erlang` doesn't use uv.** It runs plain `$(PYTHON)`, which is
  `python3` by default.
- **The code stays runnable on Python 3.8.** Modern typing syntax works in
  annotations, thanks to `from __future__ import annotations`, which ruff
  enforces. Where Python evaluates such syntax, as in a type alias or a base
  class, it fails on 3.8, and so do newer standard library APIs. `make check`
  catches neither, because it runs on the Python of `.venv`.
- **A new runtime dependency goes into the builder image first.** The
  `dockers-devel` repo builds the image.

So a change to the generator's code needs `make builder-check` as well as
`make check`. `make builder-check` runs the generator in the builder image that
the Makefile names (`BUILDER_IMAGE`) and compares the output with the output of
the Python of `.venv`. A change to a definition alone needs `make check`.

## Defining an error

An error is one YAML file. To add one:

1. Create the file. The subsections below say where it goes and what it
   holds.
2. Run `make check`: its tests load every definition and run the generator
   on them.
3. Commit, and [take the change to ctool](#taking-a-change-to-ctool).

### Where the file goes

Definitions live in `definitions/`, in a directory per category, such as
`auth/token/` or `op_worker/storage/`. Put a new definition in the category
it belongs to, and name the file for what the error is about, in
`snake_case`, with the extension `.yaml`, for example
`definitions/auth/bad_basic_credentials.yaml`. The generator stops on a
file in `definitions/` that isn't a `.yaml` file.

The file name becomes the name of the error's macro (`?ERR_<NAME>`) and of
its module (`od_error_<name>`), so it has to be unique across the categories.
The `id` is separate: most definitions use the file name in `camelCase`, and
nothing requires it.

You may add a category, and move a definition to another one. Don't change
the `id` of an existing error: an error is decoded by its `id`, and errors
travel between services, so a changed `id` breaks their compatibility.

### Fields

The model definition below shows the fields that every generator reads. The
keys that only the Erlang generator reads are
[further down](#erlang-specific-keys).

```yaml
# (required) Unique ID of the error (camelCase)
id: invalidCredentials

# (optional) List of arguments used in description and returned in error details
args:
  # (required) Argument name; may be referenced in description
  - name: token
    # (required) Argument type (see "Argument types" for the available types)
    type: TokenType
    # (optional, defaults to false) Specifies if argument can be null/missing
    nullable: true
    # (optional, requires nullable: true) Text to show in description when value
    # is null/missing
    print_if_null: no details available

# (required) Human-readable error description with {argumentName} placeholders
description: >-
  Invalid credentials provided. Token: {token}

# (required) HTTP status code for REST API responses, one of the keys of
# `HTTP_CODE_TO_MACRO` in `generators/erlang/constants.py`. A code that isn't
# there needs a new entry, and its macro in `ctool/include/http/codes.hrl`.
http_code: 401

# (optional) POSIX error code, one of `ERRNOS` (see "POSIX error codes").
# Without it the error has no POSIX error code: when such an error reaches
# Oneclient, op-worker sends EINVAL and logs an error.
errno: EACCES
```

### Examples

An error without arguments, `definitions/general/service_unavailable.yaml`:

```yaml
id: serviceUnavailable
description: >-
  The service required for this operation is currently unavailable (offline, unreachable, or disrupted).
http_code: 503
errno: EAGAIN
```

An error with an argument that can be null,
`definitions/auth/unauthorized.yaml`:

```yaml
id: unauthorized
args:
  - name: authError
    type: OnedataError
    nullable: true
    print_if_null: no details available.
description: >-
  You must authenticate yourself to perform this operation: {authError}
http_code: 401
errno: EACCES
```

From the second definition the generator makes two macros in `errors.hrl`,
one to match the error and one to create it with its context:

```erlang
-define(ERR_UNAUTHORIZED(AuthError), ?ERR(?ERR_UNAUTHORIZED_TYPE, {AuthError})).
-define(ERR_UNAUTHORIZED(ErrorCtx, AuthError), ?ERR(?ERR_UNAUTHORIZED_TYPE, {AuthError}, ErrorCtx)).
```

It also makes the module `types/auth/od_error_unauthorized.erl`, whose
`to_json/1` builds the error's JSON form:

```erlang
#{
    <<"id">> => ?ERR_UNAUTHORIZED_ID,
    <<"ctx">> => od_error:ctx_to_json(ErrorCtx),
    <<"details">> => #{
        <<"authError">> => AuthErrorJson
    },
    <<"description">> => od_error:format_description(
        "You must authenticate yourself to perform this operation: ~ts",
        [AuthErrorPrint]
    )
}.
```

### Writing the description

- Prefer `>-`, which folds the text block into a single line: newlines become
  spaces.
- Use `|-` for a description of several lines: it keeps the newlines.
- Refer to an argument as `{argumentName}`. Its value is inserted the way
  that the `print_encoding_strategy` of the argument's type says; the type's
  class is in `generators/erlang/error_args/types/`.
- Put a quoted value in double quotes, not in single ones:
  `Unknown caveat: "{caveat}".`

### Erlang-specific keys

A few definitions go beyond the fields above: they carry keys that only the
Erlang generator reads, or Erlang code in place of the number of `http_code`.
What each does to the error's module:

| Key | Holds | Example in `definitions/` |
|---|---|---|
| `x-erl-to_json` | the source of `to_json/1`, in place of the generated function; the `description` may then be `null` | `data_validation/bad_data.yaml` |
| `x-erl-from_json` | the source of `from_json/1`, in place of the generated function | `data_validation/bad_data.yaml` |
| `x-erl-to_errno` | the source of `to_errno/1` with its spec, in place of `errno` | `posix/posix.yaml` |
| `http_code` | in place of a number: the source of `to_http_code/1` with its spec | `onepanel/on_nodes.yaml` |
| `x-erl-headers` | `include`, the header files that the module includes, and `macros`, the macros that the description refers to | `data_validation/value/bad_value_username.yaml` |
| `deprecated` | `true` for one of the four errors that the generator skips | `general/not_found.yaml` |

`definitions/data_validation/value/bad_value_username.yaml`, with comments
added:

```yaml
id: badValueUsername
x-erl-headers:
  # the header files that the error's module includes
  include:
    - validation.hrl
  macros:
    # the name by which the description refers to the macro
    - alias: requirements
      # the macro itself
      ref: ?USERNAME_REQUIREMENTS_DESCRIPTION
      # (optional) fmt_control_sequence: how the value is printed, ~ts by default
description: >-
  Bad value: {requirements}
http_code: 400
errno: EINVAL
```

`deprecated` marks the four errors that still have their old form, such as
`{error, not_found}`: `alreadyExists`, `notFound`, `notSupported`, and
`timeout`. The generator skips them, so they get no module and no
`?ERR_<NAME>` macro. Their macros, such as `?ERROR_NOT_FOUND`, are written by
hand in the templates (`generators/erlang/templates/`), and their modules in
`ctool/src/errors/deprecated_types/`, so a change to one of these four
definitions changes nothing. Set on another error, the key would take its
macro and its module away from the services that use them.

<!-- FLAG: VFS-12637 changes this: the four errors are generated like the others, and `deprecated` goes -->

## Argument types

An argument's `type` says how the generated code encodes its value to JSON,
decodes it from JSON, and prints it in the description. Each type has to be
implemented in every generator. The Erlang generator's implementations are
in `generators/erlang/error_args/types/`, a class per type.

### Available types

| Type | Value |
|---|---|
| `AaiService` | AAI (Authentication and Authorization Infrastructure) service type |
| `AaiSubject` | AAI subject type |
| `AtmDataType` | automation data type |
| `AtmDataTypes` | list of automation data types |
| `AtmStoreTypes` | list of automation store types |
| `AtmTaskArgumentValueBuilderType` | automation task argument value builder type |
| `AtmTaskArgumentValueBuilderTypes` | list of automation task argument value builder types |
| `AtmWorkflowSchemaIds` | list of automation workflow schema IDs |
| `Atom` | Erlang atom |
| `Binaries` | list of binary strings |
| `Binary` | binary string |
| `DnsServers` | list of DNS servers |
| `GriEntityType` | GRI entity type |
| `Integer` | integer number |
| `InviteTokenType` | invite token type |
| `Json` | JSON value |
| `MetricConfig` | time series collection metric configuration |
| `OnedataError` | Onedata error |
| `Path` | file system path |
| `ProviderSupportStage` | provider support stage |
| `StorageSupportStage` | storage support stage |
| `TokenType` | token type |
| `TscLayout` | time series collection layout |
| `UnverifiedCaveat` | unverified caveat |

<!-- FLAG: VFS-12587 changes this: `AtmDataTypes` and `AtmTaskArgumentValueBuilderTypes` are replaced with a list of `AtmDataType` and of `AtmTaskArgumentValueBuilderType` -->
<!-- FLAG: VFS-12588 changes this: `Atom` is replaced with an enum type with a concrete set of values -->
<!-- FLAG: VFS-12589 changes this: `Path` is removed -->

### Adding a type

For the Erlang generator:

1. Create a file in `generators/erlang/error_args/types/`.
2. Define in it a class that inherits from `ErrorArgType`:

   ```python
   from __future__ import annotations

   from typing import ClassVar

   from ..base import ErrorArgType
   from ..translation.expressions import SimpleExpression
   from ..translation.strategies import CustomStrategy, JsonEncodingStrategy


   class MyType(ErrorArgType):
       """My custom type."""

       fmt_control_sequence: ClassVar[str] = "~ts"
       json_encoding_strategy: ClassVar[JsonEncodingStrategy] = CustomStrategy(
           SimpleExpression("my_module:to_json({erl_var})")
       )
   ```

3. Add the type to the table of [available types](#available-types).
4. Run `make check` and `make builder-check`: a type is part of the
   generator's code; see
   [The generator's code and Python 3.8](#the-generators-code-and-python-38).
5. Commit, and [take the change to ctool](#taking-a-change-to-ctool).

The generator finds the types by itself, so a new type needs no registration.
The name of the class is the type's name in definitions.

A class sets what differs from the defaults of `ErrorArgType`:

| Attribute | Decides | Default |
|---|---|---|
| `fmt_control_sequence` | the Erlang format control sequence that prints the value in the description | `~w` |
| `json_encoding_strategy` | how the value is encoded to JSON | `DirectStrategy()` |
| `json_decoding_strategy` | how the value is decoded from JSON | `DirectStrategy()` |
| `print_encoding_strategy` | how the value is turned into what the description prints | `DirectStrategy()` |

The strategies are in `generators/erlang/error_args/translation/strategies.py`:

- **`DirectStrategy()`** — uses the value unchanged.
- **`CustomStrategy(expression)`** — passes the value through an Erlang
  expression, such as the call of a function.
- **`FromJsonStrategy()`** — for printing alone: prints the JSON form of the
  value.
- **`CSVPrintEncodingStrategy`** — a ready-made `CustomStrategy` for
  printing that calls `od_error:format_csv/1` on the JSON form.

Of the strategies, the example above sets only `json_encoding_strategy`.
`generators/erlang/error_args/types/token_type.py` is a type that sets all
three strategies.

## POSIX error codes

`ERRNOS` in `generators/erlang/constants.py` holds the POSIX error codes
known to Onedata: a name for every error number of Linux, and two second names,
`EWOULDBLOCK` for `EAGAIN` and `ENOTSUP` for `EOPNOTSUPP`. It's the single
source of what the generated Erlang code knows about them:

- **`errno.hrl`** — a `?EXXX` macro per code, plus the aliases of
  `ERRNO_ALIASES`: other names of these codes, such as `?ENOATTR` for
  `?ENODATA`; no other generated list holds the aliases.
- **`od_error:errno()`** — the type of these codes (and `?OK`).
- **`errors:is_posix_code/1`** — `true` for exactly these codes.
- **`errors:posix_codes/0`** — the list of these codes, without `?OK`.

The generator validates the `errno` field of an error definition against the
same list.

A new code has to reach each place below by hand. On its way from a storage
helper to Oneclient it passes the NIF, `errors:is_posix_code/1`, the enum, and
helpers' translation, in this order.

> [!WARNING]
> **A Oneclient that doesn't know a value of `Status.Code` waits until its
> timeout.** The field is `required`, so such a Oneclient drops the whole
> message that holds the value.

- [ ] `ERRNOS`, and then ctool; see
      [Taking a change to ctool](#taking-a-change-to-ctool).
- [ ] The code's HTTP status in `definitions/posix/posix.yaml`. The file
      gives 400 to a code that it doesn't name, so add a clause when another
      status there fits the code better.
- [ ] `op-worker/c_src/helpers/helpers_nif.cc#error_to_atom`, which names the
      error that a storage helper raises. It holds one name per number, the
      one that the error definitions use: `eagain` and `enotsup`, not
      `ewouldblock` and `eopnotsupp`. No test checks that it holds every code:
      a number that it doesn't find reaches op-worker as an atom made of the
      error's message text, which isn't a POSIX code, and fslogic answers
      Oneclient with `EAGAIN`.
- [ ] The `Status.Code` enum in `clproto/proto/common_messages.proto`. An
      eunit test of op-worker compares the enum with `errors:posix_codes/0`.
- [ ] `helpers/src/messages/status.cc#GetTranslation`, which maps a value of
      the enum to a `std::errc` on the client's side. A unit test of helpers
      checks that every value of the enum has a translation.

Other lists translate the codes for their users, and none of them needs every
code:

- **OneS3** — for a code that it lacks,
  `oneclient/s3/s3Exception.cc#S3Exception::raiseFromSystemError` answers
  `InternalServerError`.
- **OnedataRESTFS** — for a code that it lacks,
  `onedatarestfs/fs/onedatarestfs/errors.py#POSIX_TO_PYFS_ERROR_MAP` gives
  `FSError`.
- **The GUI** — its texts are in
  `onedata-gui-common/app/locales/en/onedata-gui-common/errors/backend-errors.js`,
  and a code that they lack gets none.

## Taking a change to ctool

ctool keeps this repository as its `onedata_errors` submodule and tracks the
generated files in git. Its build runs `ctool/scripts/generate_errors.sh`,
which calls `make erlang` when the submodule's commit differs from the one
that the files were last generated from. So a change to this repository
reaches ctool as one commit, the bump of the submodule with the regenerated
files:

1. Commit the change here and push it: ctool's submodule fetches from this
   repository's remote. `generate_errors.sh` compares commits, so it doesn't
   regenerate from an uncommitted change in the submodule.
2. In ctool, move the `onedata_errors` submodule to that commit and stage it:

   ```bash
   git add onedata_errors
   ```

   The build first checks the submodule out at the commit that ctool records,
   which undoes a bump that isn't staged.
3. Build ctool with `make`. The build regenerates the errors and copies them
   over the tracked files.
4. For a new error, add its test case to `testcases/0` of
   `ctool/test/errors_tests.erl`: the suite fails on an error that it
   doesn't test.
5. Commit the bump together with the regenerated files.

A service gets the change when it moves its ctool ref, in `rebar.config` and
`rebar.lock`.
