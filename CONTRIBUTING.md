# Contributing to onedata-errors

How to add or change an error definition: the setup and its checks, the rules
that a definition follows, and how to submit the change. What each field of a
definition means is in the [reference](docs/reference.md). The table sends
each task to its section, or to its guide in `docs/guides/`.

| To | Read |
|---|---|
| add an error | [Defining an error](#defining-an-error) |
| change an existing error | [Changing an existing error](#changing-an-existing-error) |
| change the Erlang generator | [Changing the Erlang generator](docs/guides/changing-the-generator.md) |
| add an argument type | [Adding an argument type](docs/guides/adding-an-argument-type.md) |
| take a change to the services | [Taking a change to ctool](docs/guides/taking-a-change-to-ctool.md) |
| add a POSIX error code | [Adding a POSIX error code](docs/guides/adding-a-posix-error-code.md) |
| submit a change | [Submitting a change](#submitting-a-change) |

## Setup

Clone the repository. You need:

- **[uv](https://docs.astral.sh/uv/)** — creates `.venv` with the
  dependencies.
- **`git`** — the generator stamps the repository's commit into the
  generated code, and writes `unknown` when git can't give the commit.
- **GNU `make`** — runs the commands below.

The generator is linted and formatted by ruff, type-checked by mypy, and tested
by pytest, all through uv:

```bash
make sync                             # create .venv (uv sync)
make erlang PYTHON=.venv/bin/python   # generate into generated/erlang/
make format                           # autofix + format (run before committing)
make check                            # lint, type-check, and test
```

`PYTHON=.venv/bin/python` runs the generator with the Python of `.venv`; without
it, `make erlang` runs the `python3` on your `PATH`. That Python then needs
PyYAML, the generator's only dependency.

`make help` lists all targets.

## Defining an error

An error is defined in one YAML file. To add one:

1. Create the file where [it belongs](#where-the-file-goes), with the
   [fields](docs/reference.md#a-definition) of the error.
2. [Choose its class](#choosing-a-class).
3. [Write its description](#writing-the-description), and
   [a hint](#writing-a-hint) when there's a known action.
4. Run `make check`: its tests load every definition and run the generator
   on them.
5. Commit, and [submit the change](#submitting-a-change). [Taking a change to
   ctool](docs/guides/taking-a-change-to-ctool.md) says how it reaches the
   services.

An ordinary error needs nothing more. An
[override](#overriding-the-http-status-code-or-errno) of the class's HTTP
status code or errno, and the [keys that only the Erlang generator
reads](#erlang-specific-keys), are for the few errors that a plain definition
can't express.

### Where the file goes

Definitions live in `definitions/`, in a directory per category, such as
`auth/token/` or `op_worker/storage/`. Put a new definition in the category it
belongs to. Name the file for what the error is about, in snake case, with the
extension `.yaml`, for example `definitions/auth/bad_basic_credentials.yaml`.
The generator refuses a file in `definitions/` that isn't a `.yaml` file.

The file name becomes the name of the error's macro (`?ERR_<NAME>`) and of its
module (`od_error_<name>`). So the file name has to be unique across the
categories. The `id` is separate. It has to be unique too. The generator refuses
an `id` that isn't camelCase. Use the file name converted to camelCase, as most
definitions do, though nothing checks that the two match.

Each error also has the macros `?ERR_<NAME>_ID` and `?ERR_<NAME>_TYPE`. So the
generator refuses a file named after another error's file with `_id` or `_type`
added: next to `bad_value_token.yaml`, `bad_value_token_type.yaml` would make
`?ERR_BAD_VALUE_TOKEN_TYPE`, a macro that `badValueToken` already has. For the
same kind of clash it refuses `unrecognized_error.yaml` and
`unrecognized_error_type.yaml`: the generated headers already define
`?ERR_UNRECOGNIZED_ERROR` and `?ERR_UNRECOGNIZED_ERROR_TYPE`, for an error that
a service doesn't know.

You may add a category, and move a definition to another one. Each category is
also an Erlang type, such as `od_error:auth_error()`. The services use these
types in their specs: moving an error out of a category changes the category's
type.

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

It also makes the module `types/auth/od_error_unauthorized.erl`. The module
encodes the error to its [JSON](docs/reference.md#the-errors-json).

A new error leaves `frozen` out: the key marks an error that Oneproviders older
than 26.0 match in their code; see [Changing an existing
error](#changing-an-existing-error).

### Choosing a class

Choose the class by what the client has to do, not by the subsystem that
reports the error. The [classes](docs/reference.md#classes), with what each
asks of the client and the codes it gives, are in the reference.

When several classes fit, take the most specific: `NOT_FOUND`,
`ALREADY_EXISTS`, and `RESOURCE_EXHAUSTED` before `FAILED_PRECONDITION`. A few
cases recur:

- **An operation that the service doesn't support**, at all or for the storage
  backend, the space, or the file at hand, is `UNIMPLEMENTED`. Examples are an
  operation on a symlink, storage import on a storage backend that can't have
  it, and basic authentication in a Onezone that doesn't offer it.
- **A state that the system reaches by itself, but not within a backoff**,
  such as directory statistics that are still being calculated, is
  `FAILED_PRECONDITION`.

A token or a credential takes its class by whose it is and what's wrong with it:

| The token or the credential | Class | Such as |
|---|---|---|
| an invalid, revoked, or expired token that the request passes as an argument, to verify it or to accept an invitation with it | `INVALID_ARGUMENT`, as OAuth's `invalid_grant` ([RFC 6749, section 5.2](https://www.rfc-editor.org/rfc/rfc6749.html#section-5.2)) | `tokenRevoked`, `tokenCaveatUnverified` |
| a valid token that its subject or the caller may not use | `PERMISSION_DENIED` | `tokenServiceForbidden`, `inviteTokenSubjectNotAuthorized` |
| the caller's own credentials | `UNAUTHENTICATED` | `badBasicCredentials` |

A Onedata token that is the caller's credential fails with the errors of the
first two rows. An access token that its identity provider refuses fails with
`badIdpAccessToken`, of the third. Each reaches the client wrapped in
`unauthorized`. The wrapper gives the response its 401.

### Writing the description

The description is read by the developer of a REST client and by an operator
reading a log; see the
[reference](docs/reference.md#the-description-and-the-hint).

- **One sentence, with a capital letter and a full stop** — what failed and
  why, with the value it concerns. ctool's tests check that every error's
  description ends with a full stop. A description that ends with a
  placeholder may leave it out: the generated code adds it, as it does for
  `unauthorized` above.
- **Values only from the arguments** — as `{argumentName}`. The generator checks
  that each placeholder names an argument or a macro of
  [`x-erl-headers`](#erlang-specific-keys).
- **A name in double quotes, with its kind** — `space "{spaceId}"`, not
  `"{spaceId}"` alone, and `POSIX error "{errno}"`. A kind (such as the kind of
  a token in `an {received}`), a number, a list, and a nested error go without
  quotes.
- **"Could not" when the attempt failed and may succeed later; "cannot" when
  it's impossible.** No "unable", "bad", "illegal", or "may"; "unrecognized"
  with the value rather than "unknown"; no contractions, and no "please" or
  "sorry".
- **No names of modules, functions, or system calls** — say what the system
  tried to do.
- **The indicative and the active voice** — the system doesn't say "I".
- **A nested error** (an argument of the type `OnedataError`) — its
  description comes after a colon and keeps its capital letter.
- **A `nullable` argument in the description** — its type can't be one that the
  Erlang code prints as a number or a term; the
  [rules](docs/reference.md#a-definition) that the generator checks list those
  types.

How the text goes into the YAML:

- Prefer `>-`. It folds the text block into a single line: newlines become
  spaces. A space at the end of a line then doubles the space in the text.
- Use `|-` for a description of several lines: it keeps the newlines.

### Writing a hint

A hint is what the client or the user can do about the error.

- **Only when there's a known action.** No general advice, such as "Contact
  the administrator.", unless it's the only action there is.
- **An `UNAVAILABLE` error without a better hint gets "Retry the request
  later."** The class isn't in the JSON. So the reader doesn't learn from the
  JSON that a retry may help.
- **One sentence in the imperative** — with a capital letter and a full stop:
  "Assign another owner first." When the action is risky, a second sentence
  warns of it: "Delete all handles of the handle service first. WARNING:
  Public Data records are meant to be persistent."
- **Advice that doesn't always fit says so** — "If the space exists, send the
  request to a Oneprovider that supports it."
- **Fixed text** — a hint takes no `{placeholders}`. An error with
  `x-erl-to_json` can't have a hint.
- **Only in the definition.** A hint never comes from the place where the error
  is raised. When the client needs different actions for those places, split the
  error.

### Overriding the HTTP status code or errno

An error takes the HTTP status code and the errno of its class. A definition may
override either with `http_code` or `errno`. It then says why in `reason`:

```yaml
id: noConnectionToOnezone
class: UNAVAILABLE
# ...
errno: ENETUNREACH
reason: >-
  After EAGAIN, Oneclient retries a read or a write for up to a few minutes. With
  ENETUNREACH, the application gets the network failure at once.
```

Write the `reason` in short, plain sentences, each with one subject and one
predicate, as above.

An override is an exception. So ask first whether the class is the right one.
The generator refuses an override without a `reason`, a `reason` without an
override, and an override equal to the class's default.

Every override is also listed in `tests/overrides.yaml`. A test compares the
file with the definitions. Add the line in the same change: the review then sees
it. The overrides there are of three kinds; another kind needs a reason that the
review accepts, like any override:

- **The errno that an application on a Oneclient mount needs**, such as
  `ENETUNREACH` for a lost connection, or `EAGAIN` for `internalServerError`.
  After `EAGAIN`, Oneclient retries a read or a write with a delay, as it does
  after `ECANCELED` for a read and `ETIMEDOUT` for a write
  (`oneclient/src/fslogic/fsLogic.cc#FsLogic::readInternal`, `#FsLogic::write`);
  for an operation on metadata, Oneclient returns the errno to the application
  at once. So `EAGAIN` keeps a read or a write waiting. The wait helps only when
  the error may pass by itself.
- **An HTTP status code that another Onedata service reads**, a contract with
  that service's older versions, such as the 400 of `badValueIdNotFound`; see
  the reference's [Stability](docs/reference.md#stability).
- **The HTTP status code of a POSIX error that the error reports**, such as the
  507 of `quotaExceeded`: the error reports the `ENOSPC` of a space whose
  support is full. `posix` gives 507 to `ENOSPC`.

A new HTTP status code for an override needs an entry in `HTTP_CODE_TO_MACRO` in
`generators/erlang/constants.py`. The status code's macro goes into
`ctool/include/http/codes.hrl` with the change's [bump in
ctool](docs/guides/taking-a-change-to-ctool.md).

### Erlang-specific keys

An ordinary error needs none of these keys. They serve the few definitions that
a plain one can't express. You meet them when you change one of those. The
[reference](docs/reference.md#errors-partly-written-in-erlang) says what each
holds, and which errors have it.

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
`{error, not_found}`. The generator skips them. Their code is written by hand;
see [The Erlang
generator](docs/internals/erlang-generator.md#erlang-specific-keys). So a change
to one of these four definitions changes no generated code. The change is made
by hand in the error's module in ctool, with the change's [bump in
ctool](docs/guides/taking-a-change-to-ctool.md). Set on another error, the key
would take its macro and its module away from the services that use them.

<!-- FLAG: VFS-12637 changes this: the four errors are generated like the others, and `deprecated` goes -->

## Changing an existing error

The rules of [Defining an error](#defining-an-error) hold for what you
change. A change also keeps what the reference's
[Stability](docs/reference.md#stability) promises a client between versions.
What that takes here:

- **A removed error's `id` goes to `retired.yaml`.** A test refuses a
  definition that uses a retired `id`.
- **An argument is added only as `nullable`, and renamed or removed only when
  the older services have it `nullable`.** A `frozen` error keeps its arguments
  as they are: a test compares `tests/frozen_errors.yaml` with the definitions
  marked `frozen: true`.
- **A value may be added to an `Enum`, and a code of the type `Errno` to
  `ERRNOS`.** A code takes the steps of [Adding a POSIX error
  code](docs/guides/adding-a-posix-error-code.md). A value of either is removed
  or renamed only in a release that breaks compatibility, or with a note in the
  release notes; see the reference's [Stability](docs/reference.md#stability).
- **An argument's type stays as it is when a change would give the argument
  other values in the JSON.** A needed change takes the terms of a removed
  value: a release that breaks compatibility, or a note in the release notes.
- **A change of an HTTP status code, an errno, a description, or a hint** that
  REST clients or applications on a Oneclient mount see goes into the release
  notes: describe it in the pull request. An HTTP status code that another
  service reads doesn't change; see [Overriding the HTTP status code or
  errno](#overriding-the-http-status-code-or-errno).

## Docs

The docs are in `docs/`:

- **[`reference.md`](docs/reference.md)** — describes the definitions for
  whoever consumes the errors or generates code from them.
- **`internals/`** — says how the Erlang generator works.
- **`guides/`** — holds the procedures.

Each doc names its reader in the `audience` field at its top: `integrator` for
the reference, `maintainer` for the generator's internals and the guides.

A change to what a definition means, or to what the generator does, updates the
doc that states it in the same pull request. A doc lists the files it describes
under `source_modules`. So a search finds the docs of a file:

```bash
grep -rl "generators/erlang/arg_types.py" docs/
```

A doc's `source_commits` names the commits that the doc was last checked
against. Bump it only when you re-read the whole doc against the code of your
change.

## Submitting a change

1. Create a branch from `develop`.
2. Make your change, and run `make format` and `make check`. For a change to the
   generator's code, run the checks of [Changing the Erlang
   generator](docs/guides/changing-the-generator.md).
3. Open a pull request against `develop`. A matching bump in ctool merges
   together with it; see [Taking a change to
   ctool](docs/guides/taking-a-change-to-ctool.md).

## Reporting issues

Open an [issue on GitHub](https://github.com/onedata/onedata-errors/issues)
with what you were doing, what happened instead, and the steps to reproduce
it. To propose a change first, such as a new dependency, say what you'd change
and why.

## License

By contributing you agree that your contributions are licensed under the MIT
license; see [LICENSE.txt](LICENSE.txt).
