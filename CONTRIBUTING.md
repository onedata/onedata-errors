# Contributing to onedata-errors

How to change onedata-errors: its rules, its checks, and the way a change
reaches the services. What each field of a definition means is in the
[reference](docs/reference.md); this file says how to write and change one.

| To | Read |
|---|---|
| add or change an error | [Defining an error](#defining-an-error), then [Changing an existing error](#changing-an-existing-error) |
| change the Erlang generator | [Changing the Erlang generator](docs/guides/changing-the-generator.md) |
| add an argument type | [Adding an argument type](docs/guides/adding-an-argument-type.md) |
| take a change to the services (the team) | [Taking a change to ctool](docs/guides/taking-a-change-to-ctool.md) |
| add a POSIX error code (the team) | [Adding a POSIX error code](docs/guides/adding-a-posix-error-code.md) |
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
[Changing the Erlang generator](docs/guides/changing-the-generator.md).

## Defining an error

An error is one YAML file. To add one:

1. Create the file where [it belongs](#where-the-file-goes), with the
   [fields](docs/reference.md#a-definition) of the error.
2. [Choose its class](#choosing-a-class).
3. [Write its description](#writing-the-description), and
   [a hint](#writing-a-hint) when there's one thing the client can do.
4. Run `make check`: its tests load every definition and run the generator
   on them.
5. Commit, and [submit the change](#submitting-a-change); the team then
   [takes it to ctool](docs/guides/taking-a-change-to-ctool.md).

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
  [Adding a POSIX error code](docs/guides/adding-a-posix-error-code.md). A
  value is removed or renamed only in a release that breaks compatibility with
  the older ones, or with a note in the release notes on what a service of the
  other version does with the value; see the reference's
  [Stability](docs/reference.md#stability).
- **An argument's type stays as it is when a change would give the argument
  other values in the JSON.** If the change is needed, it goes to the team,
  to be made in a release that breaks compatibility or with a note in the
  release notes on what a service of the other version does with the new
  values; see the reference's [Stability](docs/reference.md#stability).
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

A new HTTP status code for an override needs an entry in
`HTTP_CODE_TO_MACRO` in `generators/erlang/constants.py`, and its macro
in `ctool/include/http/codes.hrl`.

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

## Docs

The docs are in `docs/`: [`reference.md`](docs/reference.md) describes the
definitions for whoever consumes the errors or generates code from them,
`internals/` says how the Erlang generator works, and `guides/` holds the
procedures. Each doc names its reader in the `audience` field at its top:
`integrator` for the reference, `maintainer` for the generator's internals
and the guides.

A change to what a definition means, or to what the generator does, updates the
doc that states it in the same pull request. A doc lists the files it describes
under `source_modules`, so a search finds the docs of a file. A doc's
`source_commits` names the commits that the doc was last checked against: bump
it only when you re-read the whole doc against the code of your change.

```bash
grep -rl "generators/erlang/arg_types.py" docs/
```

## Submitting a change

1. Fork the repository and create a branch from `develop`.
2. Make your change, and run `make format` and `make check`; for a change
   to the generator's code, the checks of
   [Changing the Erlang generator](docs/guides/changing-the-generator.md).
3. Open a pull request against `develop`. The team prepares the matching bump in
   ctool and merges it together with your pull request; see
   [Taking a change to ctool](docs/guides/taking-a-change-to-ctool.md).

## Reporting issues

Open an [issue on GitHub](https://github.com/onedata/onedata-errors/issues)
with what you were doing, what happened instead, and the steps to reproduce
it. To propose a change first, such as a new dependency, say what you'd change
and why.

## License

By contributing you agree that your contributions are licensed under the MIT
license; see [LICENSE.txt](LICENSE.txt).
