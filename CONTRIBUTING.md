# Contributing to onedata-errors

How to change onedata-errors: its rules, its checks, and the way a change
reaches the services. What each field of a definition means is in the
[reference](docs/reference.md); this file says how to write and change one.

| To | Read |
|---|---|
| add or change an error | [Defining an error](#defining-an-error), then [Changing an existing error](#changing-an-existing-error) |
| change the Erlang generator, or add an argument type | [Changing the Erlang generator](#changing-the-erlang-generator) |
| take a change to the services (the team) | [Taking a change to ctool](#taking-a-change-to-ctool) |
| add a POSIX error code (the team) | [Adding a POSIX error code](#adding-a-posix-error-code) |
| contribute from outside the team | [Submitting a change](#submitting-a-change) |

## Setup

Clone the repository, or your fork of it when you plan a pull request; see
[Submitting a change](#submitting-a-change). You need:

- **[uv](https://docs.astral.sh/uv/)** — creates `.venv` with the
  dependencies.
- **`git`** — the generator stamps the repository's commit into the
  generated code, and writes `unknown` when git can't give the commit.

ruff lints and formats the generator, mypy type-checks it, and pytest tests
it, all through uv:

```bash
make sync                             # create .venv (uv sync)
make erlang PYTHON=.venv/bin/python   # generate into generated/erlang/
make format                           # autofix + format (run before committing)
make check                            # lint, type-check, and test
```

`PYTHON=.venv/bin/python` runs the generator with the Python of `.venv`; without
it, `make erlang` runs the `python3` on your `PATH`, which then needs PyYAML,
the generator's only dependency, as ctool's build also needs. The generator
reads `definitions/` and writes to `generated/erlang/`, both relative to the
working directory, which under `make` is the repository root.

`make help` lists all targets. The tests check the error definitions, run the
generator end to end, and, in the golden test, compare the files that it
generates from the definitions in `tests/golden/` with the expected ones. A
change to the generator's code also needs the checks of
[Changing the Erlang generator](#changing-the-erlang-generator).

## Defining an error

An error is one YAML file. To add one:

1. Create the file where [it belongs](#where-the-file-goes), with the
   [fields](docs/reference.md#a-definition) of the error. Each argument of
   the error also gets its type in `tests/stable_values.yaml`; see
   [Changing an existing error](#changing-an-existing-error).
2. [Choose its class](#choosing-a-class).
3. [Write its description](#writing-the-description), and
   [a hint](#writing-a-hint) when there's one thing the client can do.
4. Run `make check`: its tests load every definition and run the generator
   on them.
5. Commit, and [submit the change](#submitting-a-change); the team then
   [takes it to ctool](#taking-a-change-to-ctool).

An ordinary error needs nothing more. An
[override](#overriding-the-http-status-code-or-errno) of the class's HTTP
status code or errno, and the [keys that only the Erlang generator
reads](#erlang-specific-keys), are for the few errors that a plain definition
can't express.

### Where the file goes

Definitions live in `definitions/`, in a directory per category, such as
`auth/token/` or `op_worker/storage/`. Put a new definition in the category it
belongs to, and name the file for what the error is about, in `snake_case`, with
the extension `.yaml`, for example
`definitions/auth/bad_basic_credentials.yaml`. The generator refuses a file in
`definitions/` that isn't a `.yaml` file.

The file name becomes the name of the error's macro (`?ERR_<NAME>`) and of its
module (`od_error_<name>`), so it has to be unique across the categories. The
`id` is separate, and the generator refuses one that isn't camelCase: use the
file name converted to camelCase, as most definitions do, though nothing checks
that the two match.

Each error also has the macros `?ERR_<NAME>_ID` and `?ERR_<NAME>_TYPE`, so the
generator refuses a file named after another error's file with `_id` or
`_type` added: next to `bad_value_token.yaml`, `bad_value_token_type.yaml`
would make the macro `?ERR_BAD_VALUE_TOKEN_TYPE`, which `badValueToken`
already has. For the same kind of clash it refuses `unrecognized_error.yaml`
and `unrecognized_error_type.yaml`: the generated headers already define
`?ERR_UNRECOGNIZED_ERROR` and `?ERR_UNRECOGNIZED_ERROR_TYPE`, for an error
that a service doesn't know.

You may add a category, and move a definition to another one. Each category
is also an Erlang type, such as `od_error:auth_error()`, which the services
use in their specs: moving an error out of a category changes that type.

### Examples

An error without arguments is in the README's
[Definitions](README.md#definitions). An error with an argument that can be null
is `definitions/auth/unauthorized.yaml`:

```yaml
id: unauthorized
frozen: true
class: UNAUTHENTICATED
args:
  - name: authError
    type: OnedataError
    nullable: true
    print_if_null: no details available.
description: >-
  You must authenticate yourself to perform this operation: {authError}
```

From this definition the generator makes two macros in `errors.hrl`,
one to match the error and one to create it with its context:

```erlang
-define(ERR_UNAUTHORIZED(AuthError), ?ERR(?ERR_UNAUTHORIZED_TYPE, {AuthError})).
-define(ERR_UNAUTHORIZED(ErrorCtx, AuthError), ?ERR(?ERR_UNAUTHORIZED_TYPE, {AuthError}, ErrorCtx)).
```

It also makes the module `types/auth/od_error_unauthorized.erl`, which
encodes the error to its [JSON](docs/reference.md#the-errors-json).

### Choosing a class

Choose the class by what the client has to do, not by the subsystem that
reports the error. The [classes](docs/reference.md#classes), with what each
asks of the client and the codes it gives, are in the reference.

When several classes fit, take the most specific: `NOT_FOUND`,
`ALREADY_EXISTS`, and `RESOURCE_EXHAUSTED` before `FAILED_PRECONDITION`. A few
cases recur:

- **An operation that the resource or the configuration doesn't support**, such
  as an operation on a symlink, on a storage backend without import, or an
  attempt at basic authentication in a Onezone that doesn't offer it, is
  `FAILED_PRECONDITION` with the errno `ENOTSUP` (an
  [override](#overriding-the-http-status-code-or-errno)), not `UNIMPLEMENTED`,
  which is for an operation that the service has for no resource and in no
  configuration.
- **A state that the system reaches by itself, but not within a backoff**,
  such as directory statistics that are still being calculated, is
  `FAILED_PRECONDITION`.
- **A token that the request passes as an argument**, to verify it or to accept
  an invitation with it, and that fails verification, revoked or expired
  included, is `INVALID_ARGUMENT`, as OAuth's `invalid_grant` is ([RFC 6749,
  section 5.2](https://www.rfc-editor.org/rfc/rfc6749.html#section-5.2)). An
  error about the caller's own credentials, such as `badBasicCredentials`, is
  `UNAUTHENTICATED`. The error of a token that is the caller's credential
  reaches the client wrapped in `unauthorized`, which gives the response its
  401.

### Writing the description

The description is read by the developer of a REST client and by an operator
reading a log; see the
[reference](docs/reference.md#the-description-and-the-hint).

- **One sentence, with a capital letter and a full stop** — what failed and
  why, with the value it concerns. ctool's tests check that every error's
  description ends with a full stop. A description that ends with a
  placeholder may leave it out: the generated code adds it, as it does for
  `unauthorized` above.
- **Values only from the arguments** — as `{argumentName}`; the generator
  checks that each one is an argument or a macro of `x-erl-headers`.
- **A name in double quotes, with its kind** — `space "{spaceId}"`, not
  `"{spaceId}"` alone.
- **"Could not" when the attempt failed and may succeed later; "cannot" when
  it's impossible.** No "unable", "bad", "illegal", or "may"; "unrecognized"
  with the value rather than "unknown"; no contractions, and no "please" or
  "sorry".
- **No names of modules, functions, or system calls** — say what the system
  tried to do.
- **The indicative and the active voice** — the system doesn't say "I".
- **A nested error** (an argument of the type `OnedataError`) — its
  description comes after a colon and keeps its capital letter.
- **A `nullable` argument in the description** — its type can't be one that
  the Erlang code prints as a number or a term; the
  [rules](docs/reference.md#a-definition) that the generator checks list them.

How the text goes into the YAML:

- Prefer `>-`, which folds the text block into a single line: newlines become
  spaces. A space at the end of a line then doubles the space in the text.
- Use `|-` for a description of several lines: it keeps the newlines.

### Writing a hint

A hint is what the client or the user can do about the error.

- **Only when there's a known action.** No general advice, such as "Contact
  the administrator.", unless it's the only action there is.
- **An `UNAVAILABLE` error without a better hint gets "Retry the request
  later."** — the class isn't in the JSON, so the reader doesn't learn from it
  that a retry may help.
- **One sentence in the imperative** — with a capital letter and a full stop:
  "Assign another owner first."
- **Advice that doesn't always fit says so** — "If the space exists, send the
  request to a Oneprovider that supports it."
- **Fixed text** — a hint takes no `{placeholders}`, and an error with
  `x-erl-to_json` can't have a hint.
- **Only in the definition.** A hint never comes from the place where the error
  is raised. When the client needs different actions for those places, split the
  error.

### Changing an existing error

A change keeps what the reference's [Stability](docs/reference.md#stability)
promises a client between versions. What that takes here:

- **A removed error's `id` goes to `retired.yaml`.** A test refuses a
  definition that uses a retired `id`.
- **An argument is added only as `nullable`**, and renamed or removed only
  when the older services have it `nullable`. A `frozen` error changes
  neither: a test compares `tests/frozen_errors.yaml` with the definitions
  marked `frozen: true`.
- **A value may be added to an `Enum` or to `ERRNOS`**, and a service whose
  definition of the argument has the `Enum` without that value reads an error
  with it as unrecognized; for `ERRNOS`, see
  [Adding a POSIX error code](#adding-a-posix-error-code). A value is removed
  or renamed only in a release that breaks compatibility with the older ones,
  or with a note in the release notes on what a service of the other version
  does with the value; see the reference's
  [Stability](docs/reference.md#stability).
- **An argument's type stays as it is when a change would give the argument
  other values in the JSON.** If the change is needed, it goes to the team,
  to be made in a release that breaks compatibility or with a note in the
  release notes on what a service of the other version does with the new
  values; see the reference's [Stability](docs/reference.md#stability).
- **`tests/stable_values.yaml` records the type of every argument of the
  errors in `definitions/`, and the codes of `ERRNOS`**, and a test compares
  it with the definitions and with `ERRNOS`. The file changes in the same
  pull request as a change to anything it records, where the review sees the
  change:
  - an argument added, removed, or renamed, with its error or alone;
  - an argument's type changed;
  - a value of an `Enum` or of `ERRNOS` added, removed, or renamed.

  Under `arguments`, an argument goes under the error's `id`, by its `name`,
  with its type written as in the definition, an `Enum` with its values:

  ```yaml
  arguments:
    nodeNotCompatible:
      hostname: Binary
      clusterType: {Enum: [onezone, oneprovider]}
  ```

- **A new argument of a type printed as a number or a term stays out of the
  description.** It has to be `nullable`, and the generator refuses an
  argument of such a type in a description, unless the error builds its JSON
  in `x-erl-to_json`; see [Writing the description](#writing-the-description).
- **A change of an HTTP status code, an errno, a description, or a hint** that
  REST clients or applications on a Oneclient mount see is one for the release
  notes: describe it in the pull request. An HTTP status code that another
  service reads doesn't change; see [Overriding the HTTP status code or
  errno](#overriding-the-http-status-code-or-errno).

### Overriding the HTTP status code or errno

An error takes the HTTP status code and the errno of its class. A definition
may override either with `http_code` or `errno`, and it says why in `reason`:

```yaml
id: noConnectionToOnezone
class: UNAVAILABLE
# ...
errno: ENETUNREACH
reason: >-
  An application on a Oneclient mount gets the network failure at once; after
  EAGAIN, Oneclient would retry a read or a write for up to a few minutes.
```

An override is an exception, so ask first whether the class is the right one.
The generator refuses an override without a `reason`, a `reason` without an
override, and an override equal to the class's default.

Every override is also listed in `tests/overrides.yaml`, which a test compares
with the definitions: add the line in the same change, and the review sees
it. The overrides there are of three kinds; another kind needs a reason that
the review accepts, like any override:

- **`ENOTSUP` for an operation that the resource or the configuration
  doesn't support** (see [Choosing a class](#choosing-a-class)), never
  `ENOSYS`. The definitions use the name `ENOTSUP`, not `EOPNOTSUPP`; see the
  [reference](docs/reference.md#a-definition).
- **The errno that a Oneclient application needs**, such as `ENETUNREACH` for
  a lost connection, or `EAGAIN` for `internalServerError`: the errno is what
  an application on a Oneclient mount sees. After `EAGAIN`, Oneclient retries
  a read or a write with a delay, as it does after `ECANCELED` for a read and
  `ETIMEDOUT` for a write
  (`oneclient/src/fslogic/fsLogic.cc#FsLogic::readInternal`,
  `#FsLogic::write`); an operation on metadata returns the errno to the
  application at once. So `EAGAIN` keeps a read or a write waiting, which
  helps only when the error may pass by itself.
- **An HTTP status code that another Onedata service reads**, a contract with
  that service's older versions, such as the 400 of `badValueIdNotFound`; see
  the reference's [Stability](docs/reference.md#stability).

### Erlang-specific keys

An ordinary error needs none of these keys. They serve the few definitions
that a plain one can't express, and you meet them when you change one of
those. The [reference](docs/reference.md#errors-partly-written-in-erlang) says
what each holds, and which errors have it.

`definitions/data_validation/value/bad_value_username.yaml`, with comments
added:

```yaml
id: badValueUsername
class: INVALID_ARGUMENT
x-erl-headers:
  # the header files that the error's module includes
  include:
    - validation.hrl
  macros:
    # the name by which the description refers to the macro
    - alias: requirements
      # the macro itself
      ref: ?USERNAME_REQUIREMENTS_DESCRIPTION
      # (optional) fmt_control_sequence: how the macro's value is printed, ~ts by
      # default
description: >-
  Bad value: {requirements}
```

`deprecated` marks the four errors that still have their old form, such as
`{error, not_found}`. The generator skips them, and their code is written by
hand (see [The Erlang
generator](docs/internals/erlang-generator.md#erlang-specific-keys)), so a
change to one of these four definitions changes nothing. Set on another error,
the key would take its macro and its module away from the services that use
them.

<!-- FLAG: VFS-12637 changes this: the four errors are generated like the others, and `deprecated` goes -->

## Changing the Erlang generator

How the generator works is in [The Erlang
generator](docs/internals/erlang-generator.md). Run these checks on a change to
its code before its pull request:

| Check | How | Required |
|---|---|---|
| the tests, the golden test among them | `make check` | ✓ |
| the builder check | `make builder-check`, or the Python 3.8 diff without Docker; see [Python 3.8](#python-38) | ✓ |
| the tests on Python 3.8 | see [Python 3.8](#python-38) | ✓ |
| the before-and-after diff | see [What the change does to the generated code](#what-the-change-does-to-the-generated-code) | — |

### Python 3.8

ctool's build runs the generator with the system `python3` of the builder
image, without uv, and that's Python 3.8. So:

- **The code stays runnable on Python 3.8.** Newer syntax that Python evaluates,
  as in a type alias or a base class, fails on 3.8, and so do newer standard
  library APIs. `make check` catches neither, because it runs on the Python of
  `.venv`.
- **Run `make builder-check` as well as `make check`.** It needs Docker to run
  the builder image (`BUILDER_IMAGE` in the Makefile), runs the generator there,
  and compares the output with the output of `.venv`. Without Docker, run the
  Python 3.8 diff instead:

  ```bash
  uv python install 3.8   # once
  out=$(mktemp -d)
  make erlang PYTHON=.venv/bin/python && mv generated "$out/venv"
  uv run --no-project --python 3.8 --with 'pyyaml>=6.0' python -m generators.erlang.gen_erl
  diff -r "$out/venv" generated && echo "Python 3.8 output matches"
  ```

  uv's Python and PyYAML aren't the image's, but the Python 3.8 diff fails, as
  `make builder-check` does, on code that needs a newer Python.
- **Run the tests on Python 3.8 too.** The builder check and the Python 3.8 diff
  run only the code that generating the current definitions reaches; the tests
  also reach the code that refuses an invalid definition:

  ```bash
  uv run --no-project --python 3.8 --with 'pyyaml>=6.0' --with pytest \
      python -m pytest
  ```

- **A new runtime dependency goes into the builder image first.** The team
  builds the image in `dockers-devel`. Propose the dependency in an
  [issue](#reporting-issues) before the change that needs it.

### What the change does to the generated code

Two checks show what a change does to the generated code. `make check` runs the
golden test, `tests/test_golden.py`. It generates the files from the
definitions in `tests/golden/definitions/`, compares them with the expected
ones in `tests/golden/expected/`, and fails on any difference. When your change
alters the generated files on purpose, write the expected ones anew; the diff of
`tests/golden/expected/` then shows what it alters:

```bash
uv run pytest tests/test_golden.py --update-golden
```

The before-and-after diff covers what the golden test doesn't: the files
generated from the real definitions. It compares the whole output without your
change and with it. For an uncommitted change:

```bash
out=$(mktemp -d)
git stash -u                          # set your change aside
make erlang PYTHON=.venv/bin/python && mv generated "$out/before"
git stash pop                         # bring it back
make erlang PYTHON=.venv/bin/python
diff -r "$out/before" generated
```

Without an uncommitted change, `git stash -u` saves nothing, and `git stash
pop` brings back an older stash. With your change committed, check out the
commit that it starts from in place of `git stash -u`, and your change again
in place of `git stash pop`; `od_error.erl` then also differs in the commit
that it stamps.

### Classes, codes, and the error's JSON

- **A new class** needs an entry in `ERROR_CLASSES` in
  `generators/erlang/constants.py`, which holds the classes of the reference's
  [class table](docs/reference.md#classes), and a row in that table; say in the
  pull request why no class there fits.
- **A new HTTP status code** for an override needs an entry in
  `HTTP_CODE_TO_MACRO` in the same file, and its macro in
  `ctool/include/http/codes.hrl`.
- **`ctx`** is built where the error is raised, by `od_error.erl`, which the
  generator makes from `generators/erlang/templates/od_error.erl.template`. The
  module and the line stay in responses, since the services' code is public, and
  a stack trace never goes into `ctx`.
- **A new field of the JSON** passes an older service only in `ctx`: a
  service that passes an error on keeps the keys of `ctx` that it doesn't
  know, and drops the top-level keys that it doesn't know; see
  [Decoding](docs/reference.md#decoding).

### Adding an argument type

An argument's `type` says how the generated code encodes its value to JSON,
decodes it from JSON, and prints it in the description. A list or an enum
needs no type of its own: a definition writes `{List: <type>}` or
`{Enum: [<value>, …]}`; see the
[reference](docs/reference.md#argument-types). A named type is in two places:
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
   [argument types](docs/reference.md#argument-types), with its JSON form.
   When its `fmt_control_sequence` isn't `~ts`, add it also to the types
   printed as a number or a term in the [rules](docs/reference.md#a-definition)
   that the generator checks; when [a list can hold it](#lists-of-the-type),
   add it to the types of `List` in the table.
4. Run the checks of [Changing the Erlang
   generator](#changing-the-erlang-generator).
5. Commit, and [submit the change](#submitting-a-change); the team then
   [takes it to ctool](#taking-a-change-to-ctool).

#### Type attributes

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

#### Lists of the type

A list of the type, `{List: MyType}`, needs no entry of its own: it applies the
type's expressions to each element, and prints the elements' JSON forms,
comma-separated. So a list takes only a type whose `fmt_control_sequence` is
`~ts`, and whose `to_print` is `{json}`, or `{value}` with `to_json` at its
default; the generator refuses any other.

## Docs

The docs are in `docs/`: [`reference.md`](docs/reference.md) describes the
definitions for whoever consumes the errors or generates code from them, and
`internals/` says how the Erlang generator works. Each doc names its reader in
the `audience` field at its top: `integrator` for the reference,
`maintainer` for the generator's internals.

A change to what a definition means, or to what the generator does, updates the
doc that states it in the same pull request. A doc lists the files it describes
under `source_modules`, so a search finds the docs of a file. A doc's
`source_commits` names the commits that the doc was last checked against: bump
it only when you re-read the whole doc against the code of your change.

```bash
grep -rl "generators/erlang/arg_types.py" docs/
```

## Taking a change to ctool

This is the team's step: a contributor from outside the team stops at the pull
request, and the team prepares the matching bump in ctool and merges the two
pull requests together.

ctool keeps this repository as its `onedata_errors` submodule, tracks the
generated files in git, and regenerates them in its build when the
submodule's commit differs from the one it last generated from; see
[The way to ctool](docs/internals/erlang-generator.md#the-way-to-ctool). So a
change to this repository reaches ctool as one commit, the bump of the
submodule with the regenerated files:

1. Take the head commit of the change's pull request, once it's pushed: the
   merge keeps it on `develop`, as the merge commit's second parent. The build
   compares commits, so it doesn't regenerate from an uncommitted change in the
   submodule.
2. In ctool, move the `onedata_errors` submodule to that commit, `COMMIT`,
   and stage it:

   ```bash
   git -C onedata_errors fetch
   git -C onedata_errors checkout COMMIT
   git add onedata_errors
   ```

   The build first checks the submodule out at the commit that ctool records,
   which undoes a bump that isn't staged.
3. Build ctool with `make` in its root. The build regenerates the errors with
   the `python3` on your `PATH`, which needs PyYAML, and copies them over the
   tracked files.
4. Update `ctool/test/errors_tests.erl`:
   - For a new error, add its test case to `testcases/0`: the suite fails on
     an error that it doesn't test.
   - For an error whose HTTP status code or errno changes, add a row to
     `http_code_and_errno_test_/0` with the new code and errno.
5. Commit the bump together with the regenerated files.

A service gets the change when it moves its ctool ref, in `rebar.config` and
`rebar.lock`.

## Adding a POSIX error code

A code is added only when Linux adds an error number: `ERRNOS` in
`generators/erlang/constants.py` already names every one; see the
[reference](docs/reference.md#a-definition). `ERRNOS` is the single source of
what the generated Erlang code knows about the codes: the macros of `errno.hrl`
(plus the aliases of `ERRNO_ALIASES`, such as `?ENOATTR` for `?ENODATA`, as
macros only), the type `od_error:errno()`, `errors:is_posix_code/1`, and
`errors:posix_codes/0`. The generator also validates the `errno` field of a
definition against it.

An argument of the type `Errno`, such as `posix`'s, encodes and decodes only
the codes that `errors:is_posix_code/1` accepts. So a service of 26.0 or newer
whose `ERRNOS` lacks a new code reads a `posix` error with it as unrecognized;
see the reference's [Stability](docs/reference.md#stability).

Beyond this repository, a new code has to reach each place below by hand. On
its way from a storage helper to Oneclient it passes the NIF,
`errors:is_posix_code/1`, the enum, and helpers' translation, in this order.

> [!WARNING]
> **A Oneclient that doesn't know a value of `Status.Code` waits until its
> timeout.** The field is `required`, so such a Oneclient drops the whole
> message that holds the value.

- [ ] `op-worker/c_src/helpers/helpers_nif.cc#error_to_atom`, which names the
      error that a storage helper raises. It holds one name per number, the one
      that the error definitions use: `eagain` and `enotsup`, not `ewouldblock`
      and `eopnotsupp`. No test checks that it holds every code: a number that
      it doesn't find reaches op-worker as an atom made of the error's message
      text. That atom isn't a POSIX code, and op-worker answers Oneclient with
      `EAGAIN`.
- [ ] `ERRNOS`, which `errors:is_posix_code/1` is generated from; its copy
      under `errnos` in `tests/stable_values.yaml`; and the code's HTTP
      status code in `definitions/posix/posix.yaml`, described in
      the reference's [table for
      `posix`](docs/reference.md#errors-partly-written-in-erlang). The file
      gives 400 to a code that it doesn't name, so add a clause when another
      status fits the code better. A new code changes the expected
      `errno.hrl`, `errors.erl`, and `od_error.erl` of the golden test: write
      them anew with `uv run pytest tests/test_golden.py --update-golden`.
      The change then goes to ctool, with a row for
      the code in `posix_http_code_test_/0` in `ctool/test/errors_tests.erl`;
      see [Taking a change to ctool](#taking-a-change-to-ctool).
- [ ] The `Status.Code` enum in `clproto/proto/common_messages.proto`. An
      eunit test of op-worker compares the enum with `errors:posix_codes/0`.
- [ ] `helpers/src/messages/status.cc#GetTranslation`, which maps a value of
      the enum to a `std::errc` on the client's side. A unit test of helpers
      checks that every value of the enum has a translation.
- [ ] The pins that carry the enum and the translation: helpers' `clproto`
      submodule, op-worker's `clproto` and `helpers` in `rebar.config` and
      `rebar.lock`, and Oneclient's `helpers` submodule.

Other components translate the codes for their users, and none of them needs
every code:

| Component | Where it translates the codes | For a code that it lacks |
|---|---|---|
| OneS3 | `oneclient/s3/s3Exception.cc#S3Exception::raiseFromSystemError` | answers `InternalServerError` |
| OnedataRESTFS | `onedatarestfs/fs/onedatarestfs/errors.py#POSIX_TO_PYFS_ERROR_MAP`, read only for a `posix` error with HTTP 400 | gives `FSError` |
| the GUI | `onedata-gui-common/app/locales/en/onedata-gui-common/errors/backend-errors.js` | shows no text |

## Submitting a change

1. Fork the repository and create a branch from `develop`.
2. Make your change, and run `make format` and `make check`; for a change
   to the generator's code, the checks of
   [Changing the Erlang generator](#changing-the-erlang-generator).
3. Open a pull request against `develop`. The team prepares the matching bump in
   ctool and merges it together with your pull request; see
   [Taking a change to ctool](#taking-a-change-to-ctool).

## Reporting issues

Open an [issue on GitHub](https://github.com/onedata/onedata-errors/issues)
with what you were doing, what happened instead, and the steps to reproduce
it. To propose a change first, such as a new dependency, say what you'd change
and why.

## License

By contributing you agree that your contributions are licensed under the MIT
license; see [LICENSE.txt](LICENSE.txt).
