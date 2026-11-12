# Contributing to onedata-errors

How to change onedata-errors: add or change an error, an argument type, or a
POSIX error code, and take the change to the services. The development setup,
which `make check` below needs, is in the
[README](README.md#generating-the-code).

An error's **class** says what the client has to do about it, and gives the
error its HTTP status code and its POSIX error code. So most of defining an
error is choosing its class and writing what the client reads: its
description and, when there's one thing to do, a hint.

## Defining an error

An error is one YAML file. To add one:

1. Create the file where [it belongs](#where-the-file-goes), with the
   [fields](#fields) of the error.
2. [Choose its class](#choosing-a-class).
3. [Write its description](#writing-the-description), and
   [a hint](#writing-a-hint) when there's one thing the client can do.
4. Run `make check`: its tests load every definition and run the generator
   on them.
5. Commit, and [submit the change](#submitting-a-change); the team then
   [takes it to ctool](#taking-a-change-to-ctool).

An ordinary error needs nothing more. An override of the class's HTTP status
code or errno, and the keys that only the Erlang generator reads, are for the
few errors that a plain definition can't express.

### Where the file goes

Definitions live in `definitions/`, in a directory per category, such as
`auth/token/` or `op_worker/storage/`. Put a new definition in the category
it belongs to, and name the file for what the error is about, in
`snake_case`, with the extension `.yaml`, for example
`definitions/auth/bad_basic_credentials.yaml`. The generator stops on a
file in `definitions/` that isn't a `.yaml` file.

The file name becomes the name of the error's macro (`?ERR_<NAME>`) and of
its module (`od_error_<name>`), so it has to be unique across the categories.
The `id` is separate: use the file name in `camelCase`, as most definitions
do, though nothing enforces it.

You may add a category, and move a definition to another one. What you may
change in an existing error is in
[Changing an existing error](#changing-an-existing-error).

### Fields

The model definition below shows the fields that don't depend on the generator.
The keys that only the Erlang generator reads are
[further down](#erlang-specific-keys).

```yaml
# (required) Unique ID of the error (camelCase); never changes
id: invalidCredentials

# (optional) true for an error that older Oneproviders match in their code:
# its id and the keys of its details don't change (see "Changing an existing
# error")
frozen: true

# (required) The class: what the client has to do; it gives the HTTP status
# code and the POSIX error code (see "Choosing a class")
class: INVALID_ARGUMENT

# (optional) Arguments, returned in the error's details and used in the
# description
args:
  # (required) Argument name; the description refers to it as {name}
  - name: token
    # (required) Argument type (see "Argument types")
    type: TokenType
    # (optional, false by default) The value may be null or missing
    nullable: true
    # (optional, requires nullable: true) What the description shows for a
    # null or missing value
    print_if_null: no details available

# (required) What failed and why, in one sentence (see "Writing the
# description")
description: >-
  The credentials in the token "{token}" are not valid.

# (optional) What the client can do about it, in one sentence (see "Writing
# a hint")
hint: >-
  Ask the creator of the token for a new one.

# (optional) An override of the class's HTTP status code or POSIX error code,
# with its reason (see "Overriding the HTTP code or errno")
errno: EACCES
reason: >-
  Why this error's errno differs from its class's.
```

The model shows every field at once; no real error has all of them, and the
loader refuses some combinations, such as an override without a reason.

### Examples

An error without arguments, `definitions/general/service_unavailable.yaml`:

```yaml
id: serviceUnavailable
class: UNAVAILABLE
description: >-
  The service required for this operation is currently unavailable (offline, unreachable, or disrupted).
hint: >-
  Retry the request later.
```

An error with an argument that can be null,
`definitions/auth/unauthorized.yaml`:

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

From the second definition the generator makes two macros in `errors.hrl`,
one to match the error and one to create it with its context:

```erlang
-define(ERR_UNAUTHORIZED(AuthError), ?ERR(?ERR_UNAUTHORIZED_TYPE, {AuthError})).
-define(ERR_UNAUTHORIZED(ErrorCtx, AuthError), ?ERR(?ERR_UNAUTHORIZED_TYPE, {AuthError}, ErrorCtx)).
```

It also makes the module `types/auth/od_error_unauthorized.erl`, whose
`to_json/1` gives the error's JSON form, which a REST response carries under
the key `error`. Raised in a module
`my_module` with
`?ERR_UNAUTHORIZED(?err_ctx(), ?ERR_TOKEN_INVALID(?err_ctx()))`, the error is:

```json
{
  "id": "unauthorized",
  "details": {
    "authError": {
      "id": "tokenInvalid",
      "description": "The token is not valid.",
      "ctx": {
        "timestamp": 1794407955885,
        "serviceReleaseVersion": null,
        "serviceId": null,
        "serviceDomain": null,
        "serviceBuildVersion": null,
        "service": null,
        "onedataErrorsRevision": "64ea752c",
        "module": "my_module",
        "line": 5
      }
    }
  },
  "description": "You must authenticate yourself to perform this operation: The token is not valid.",
  "ctx": {
    "timestamp": 1794407955886,
    "serviceReleaseVersion": null,
    "serviceId": null,
    "serviceDomain": null,
    "serviceBuildVersion": null,
    "service": null,
    "onedataErrorsRevision": "64ea752c",
    "module": "my_module",
    "line": 5
  }
}
```

The class isn't in the JSON: a REST client gets it as the HTTP status code,
401 here, and Oneclient as the errno, `EACCES`. An error with a hint has a
`hint` key next to its description.

`ctx` is built where the error is raised: the revision of onedata-errors, the
module and the line, the time, and the service. When the error is raised in a
service, `service` names that service (`"opw"`, `"ozw"`, `"opp"`, `"ozp"`),
and `serviceId`, `serviceDomain`, `serviceReleaseVersion`, and
`serviceBuildVersion` hold its ID, domain, and versions; outside a service,
as above, they're all null. The module
and the line stay in responses, since the services' code is public, and a
stack trace never goes into `ctx`: both are rules for the code that builds it,
`od_error.erl` from `generators/erlang/templates/od_error.erl.template`.

### Erlang-specific keys

An ordinary error needs none of these keys. They serve the few definitions
that a plain one can't express, and you meet them when you change one of
those: keys that only the Erlang generator reads, or Erlang code in place of
the number of `http_code`. What each does to the error's module:

| Key | Holds | Example in `definitions/` |
|---|---|---|
| `x-erl-to_json` | the source of `to_json/1`, in place of the generated function; the `description` may then be `null`, and the error can't have a `hint` | `data_validation/bad_data.yaml` |
| `x-erl-from_json` | the source of `from_json/1`, in place of the generated function | `data_validation/bad_data.yaml` |
| `x-erl-to_errno` | the source of `to_errno/1` with its spec, in place of `errno`; only next to Erlang code in `http_code`, since an error with a class can't have this key | `posix/posix.yaml` |
| `http_code` | in place of a number: the source of `to_http_code/1` with its spec; the error then has no class | `onepanel/on_nodes.yaml` |
| `x-erl-headers` | `include`, the header files that the module includes, and `macros`, the macros that the description refers to | `data_validation/value/bad_value_username.yaml` |
| `deprecated` | `true` for one of the four errors that the generator skips | `general/not_found.yaml` |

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
`{error, not_found}`: `alreadyExists`, `notFound`, `notSupported`, and
`timeout`. The generator skips them, so they get no module and no
`?ERR_<NAME>` macro. Their macros, such as `?ERROR_NOT_FOUND`, are written by
hand in the templates (`generators/erlang/templates/`), and their modules in
`ctool/src/errors/deprecated_types/`, so a change to one of these four
definitions changes nothing. Set on another error, the key would take its
macro and its module away from the services that use them.

<!-- FLAG: VFS-12637 changes this: the four errors are generated like the others, and `deprecated` goes -->

## Choosing a class

Choose the class by what the client has to do, not by the subsystem that
reports the error. The classes are named after
[gRPC's status codes](https://github.com/googleapis/googleapis/blob/master/google/rpc/code.proto),
and the client's action decides as it does there: to retry the same call is
`UNAVAILABLE`, to retry the whole operation one level up is `ABORTED`, and
not to retry until someone changes the state is `FAILED_PRECONDITION`.

| Class | When | HTTP | errno | The client | Such as |
|---|---|---|---|---|---|
| `INVALID_ARGUMENT` | a value in the request is wrong whatever the state of the system, a value too large included | 400 | `EINVAL` | fixes the request | `badValueEmail`, `tokenTooLarge` |
| `FAILED_PRECONDITION` | the system isn't in the state that the operation needs, a resource of the wrong kind or configuration included | 409 | `EPERM` | retries after the state changes | `cannotRemoveLastOwner`, `autoCleaningDisabled` |
| `ABORTED` | a concurrent change of state got in the way | 409 | `EAGAIN` | retries the whole operation | `atmJobBatchWithdrawn` |
| `NOT_FOUND` | the resource doesn't exist | 404 | `ENOENT` | retries after the state changes | `notFound` |
| `ALREADY_EXISTS` | the resource that the client creates exists | 409 | `EEXIST` | doesn't retry | `relationAlreadyExists` |
| `UNAUTHENTICATED` | the proof of identity is missing, wrong, or expired | 401 | `EACCES` | retries with renewed credentials | `unauthorized` |
| `PERMISSION_DENIED` | the identity is known, and it lacks the right | 403 | `EACCES` | doesn't retry | `forbidden` |
| `RESOURCE_EXHAUSTED` | a quota or a limit is reached | 409 | `ENOSPC` | retries after the state changes | `quotaExceeded`, `limitReached` |
| `UNAVAILABLE` | a service or a dependency is out of reach for a while, an internal wait that timed out included | 503 | `EAGAIN` | retries the same call, with a backoff | `serviceUnavailable`, `timeout` |
| `UNIMPLEMENTED` | the service has the operation for no resource at all | 501 | `ENOTSUP` | doesn't retry | `notImplemented` |
| `INTERNAL` | the server failed, or an invariant broke | 500 | `EIO` | doesn't retry by itself | `internalServerError`, `cannotDeleteEntity` |
| `UNKNOWN` | the error can't be classified, such as one that only a newer peer knows | 500 | `EIO` | doesn't retry by itself | an `id` that the service doesn't know, decoded as `?ERR_UNRECOGNIZED_ERROR` by the generated `errors.erl` |

`ERROR_CLASSES` in `generators/erlang/constants.py` holds the same classes:
only those that the catalog uses, so gRPC's `OUT_OF_RANGE` and `DATA_LOSS`
have no error here. A new class needs an entry in `ERROR_CLASSES` and a row
in the table above, with the reason why no class here fits.

When several classes fit, take the most specific: `NOT_FOUND`,
`ALREADY_EXISTS`, and `RESOURCE_EXHAUSTED` before `FAILED_PRECONDITION`. A few
cases recur:

- **An operation that the resource or the configuration doesn't support**, such
  as an operation on a symlink, on a storage backend without import, or basic
  authentication in a Onezone that doesn't offer it, is `FAILED_PRECONDITION`
  with the errno `ENOTSUP` (an
  [override](#overriding-the-http-status-code-or-errno)), not
  `UNIMPLEMENTED`, which is for an operation that the service has for no
  resource and in no configuration.
- **A state that the system reaches by itself, but not within a backoff**,
  such as directory statistics that are still being calculated, is
  `FAILED_PRECONDITION`.
- **A token that the request passes as an argument**, to verify it or to
  accept an invitation with it, and that fails verification, revoked or
  expired included, is `INVALID_ARGUMENT`, as OAuth's `invalid_grant` is
  ([RFC 6749, section 5.2](https://www.rfc-editor.org/rfc/rfc6749.html#section-5.2)).
  An error about the caller's own credentials, such as `badBasicCredentials`,
  is `UNAUTHENTICATED`. The error of a token that is the caller's credential
  reaches the client wrapped in `unauthorized`, which gives the response its
  401.

Where the table differs from gRPC:

- **`FAILED_PRECONDITION` is 409, not 400.** gRPC sends the class itself in
  the error; the JSON here doesn't, so only the HTTP status code tells a REST
  client what to change: 400 the request, 409 the state. A client doesn't
  read 409 as "already exists" without the `errno` or the `id`.
- **`RESOURCE_EXHAUSTED` is 409, not 429.** No error in the catalog is
  throttling; the first one gets 429 by an override or a class of its own.
- **A timeout is `UNAVAILABLE`.** The waits that time out are the service's
  own, not a deadline that the caller set, so there's no `DEADLINE_EXCEEDED`.
- **POSIX `ECANCELED` is `ABORTED`.** In Oneprovider it means a concurrent
  change, not a cancellation by the caller, so there's no `CANCELLED`.
- **`UNIMPLEMENTED` is narrower.** gRPC's covers an operation that isn't
  enabled; here that's `FAILED_PRECONDITION` with `ENOTSUP`.

## Overriding the HTTP status code or errno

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
The loader refuses an override without a `reason`, a `reason` without an
override, and an override equal to the class's default. An `http_code` is one
of the keys of `HTTP_CODE_TO_MACRO` in `generators/erlang/constants.py`; a
code that isn't there needs a new entry, and its macro in
`ctool/include/http/codes.hrl`.

Every override is also listed in `tests/overrides.yaml`, which a test compares
with the definitions: add the line in the same change, and the review sees
it. The overrides there are of three kinds; another kind needs a reason that
the review accepts, like any override:

- **`ENOTSUP`** for an operation that the resource or the configuration
  doesn't support (see [Choosing a class](#choosing-a-class)).
- **The errno that a Oneclient application needs**, such as `ENETUNREACH` for
  a lost connection, or `EAGAIN` for `internalServerError` (see
  [The errno](#the-errno)).
- **An HTTP status code that another Onedata service reads.** Such a code is
  a contract with the service's older versions: every version of Onepanel
  finds out that Onezone lacks a GUI version from the 400 of
  `badValueIdNotFound`, so the error keeps 400 although it's `NOT_FOUND`.

## The errno

The errno is what an application on a Oneclient mount sees. It comes from
the class, and an override changes it for one error.

- **An operation that isn't supported gets `ENOTSUP`, never `ENOSYS`.** On
  Linux, `ENOTSUP` and `EOPNOTSUPP` are the same number, and the catalog uses
  the name `ENOTSUP`.
- **Choose it with Oneclient in mind.** After `EAGAIN`, Oneclient retries a
  read or a write with a delay, as it does after `ECANCELED` for a read and
  `ETIMEDOUT` for a write
  (`oneclient/src/fslogic/fsLogic.cc#FsLogic::readInternal`,
  `#FsLogic::write`); an operation on metadata returns the errno to the
  application at once. So `EAGAIN` keeps a read or a write waiting, which
  helps only when the error may pass by itself.

## Writing the description

The description, in English, is read by the developer of a REST client and by
an operator reading a log. The GUI shows its own texts, which it finds by the
`id`, and the error's JSON among the details; for an `id` that it has no text
for, the JSON, description included, is all the user sees.

- **One sentence, with a capital letter and a full stop** — what failed and
  why, with the value it concerns. ctool's tests check that every error's
  description ends with the full stop. A description that ends with a
  placeholder may leave it out: the generated code adds it, as it does for
  `unauthorized` above.
- **Values only from the arguments** — as `{argumentName}`; `make check`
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

How the text goes into the YAML:

- Prefer `>-`, which folds the text block into a single line: newlines become
  spaces. A space at the end of a line then doubles the space in the text.
- Use `|-` for a description of several lines: it keeps the newlines.
- A value goes into the text as its argument's type prints it, by the type's
  `to_print` and `fmt_control_sequence`; a null value of a nullable argument
  prints the argument's `print_if_null`, or `null` without one. A nullable
  argument that the description prints needs a type whose
  `fmt_control_sequence` is `~ts`: the null prints with it too, and the
  generator refuses any other. See [Argument types](#argument-types).

## Writing a hint

A hint is what the client or the user can do about the error. It goes to the
JSON as a key of its own, `hint`, next to the description.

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
  `x-erl-to_json` can't have one.
- **Only in the definition.** A hint never comes from the place where the
  error is raised. When those places need different actions from the client,
  they are different errors: split the error.

## Changing an existing error

Errors travel between services of different versions, and a service decodes
an error by its `id`. So:

- **The `id` never changes, and neither does what the error means.**
- **A removed error's `id` goes to `retired.yaml`** at the repository root.
  A test refuses a definition that uses a retired `id`: a service of an older
  version would decode it as the removed error.
- **A `frozen` error keeps its `id` and the keys of its details.** Older
  Oneproviders match these errors in their code. `tests/frozen_errors.yaml`
  lists them with their keys, and a test compares the list with the
  definitions marked `frozen: true`.
- **An argument is a key of the error's details.** A service decodes the
  error by the arguments of its own copy of the definition. It ignores a key
  that it doesn't know. It reads a key that it lacks as null when the
  argument is `nullable` there; otherwise it can't decode the error, and
  treats it as an error it doesn't know (see `UNKNOWN` in
  [Choosing a class](#choosing-a-class)). So an argument added to an
  existing error is `nullable`, and an argument is renamed or removed only
  when the older services have it `nullable`. A `frozen` error changes
  neither.
- **A new field of the JSON is compatible** — a decoder finds the error by its
  `id` and reads the keys it knows. A service of 22.02 or later that passes
  the error on keeps the fields of `ctx` that it doesn't know and drops new
  top-level fields, so a field that has to pass through an older Oneprovider
  goes into `ctx`.
- **The HTTP status code, the errno, the description, and the hint may
  change** — each service computes them from its own copy of the definitions.
  A code that another service reads is the exception; see
  [Overriding the HTTP status code or errno](#overriding-the-http-status-code-or-errno).
  A change that REST clients or applications on a mount see goes into the
  release notes.

## Changing the generator's code

A change to the generator's code has to run on Python 3.8, and two
comparisons show what it does to the generated code.

ctool's build runs the generator with the system `python3` of the builder
image, without uv, and that's Python 3.8. So:

- **The code stays runnable on Python 3.8.** Modern typing syntax works in
  annotations, thanks to `from __future__ import annotations`, which ruff
  enforces. Where Python evaluates such syntax, as in a type alias or a base
  class, it fails on 3.8, and so do newer standard library APIs. `make check`
  catches neither, because it runs on the Python of `.venv`.
- **Run `make builder-check` as well as `make check`.** It runs the
  generator in the builder image and compares the output with the output of
  the Python of `.venv`; see the README's
  [Development](README.md#development), which also gives a way without
  Docker. It runs only the code that generating the current definitions
  reaches, so run the tests on Python 3.8 too: they also reach the code that
  refuses an invalid definition.

  ```bash
  uv run --no-project --python 3.8 --with 'pyyaml>=6.0' --with pytest \
      python -m pytest
  ```

- **A new runtime dependency goes into the builder image first.** The team
  builds the image in `dockers-devel`. Propose the dependency in an
  [issue](#reporting-issues) before the change that needs it.

`make check` runs the first of the two comparisons, `tests/test_golden.py`,
and fails on any difference. It generates the error modules of the definitions
in `tests/golden/definitions/`, and compares them with the expected ones in
`tests/golden/expected/`. These definitions hold an argument of every type,
and an argument for each combination of a [`to_json` and a
`to_print`](#type-attributes), each plain and nullable, and with
`print_if_null` where it's printed. When your change alters the error modules
on purpose, write the expected ones anew; the diff of `tests/golden/expected/`
then shows what it alters:

```bash
uv run pytest tests/test_golden.py --update-golden
```

The second comparison covers what the first doesn't: the other generated
files, such as `errors.hrl` and `od_error.erl`, and the modules of the real
definitions. It compares the whole output without your change and with it:

```bash
out=$(mktemp -d)
git stash -u                          # set your change aside
make erlang PYTHON=.venv/bin/python && mv generated "$out/before"
git stash pop                         # bring it back
make erlang PYTHON=.venv/bin/python
diff -r "$out/before" generated
```

With your change committed, check out the commit that it starts from in place
of `git stash -u`, and your change again in place of `git stash pop`;
`od_error.erl` then also differs in the commit that it stamps.

## Argument types

An argument's `type` says how the generated code encodes its value to JSON,
decodes it from JSON, and prints it in the description. A generator has to
implement each type. The Erlang generator's implementations are the entries of
`ARG_TYPES` in `generators/erlang/arg_types.py`, an entry per type.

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
| `GriEntityType` | GRI (Graph Resource Identifier) entity type |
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

1. Add an entry to `ARG_TYPES` in `generators/erlang/arg_types.py`: the name
   of the type, as the definitions write it, and an `ArgType` that sets the
   [attributes](#type-attributes) in which the type differs from the
   defaults.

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
   the description, and write the expected modules anew:
   `uv run pytest tests/test_golden.py --update-golden`. The diff of
   `tests/golden/expected/types/od_error_all_types.erl` shows the code that
   the type generates.
3. Add the type to the table of [available types](#available-types).
4. Run `make check` and `make builder-check`: a type is part of the
   [generator's code](#changing-the-generators-code).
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

The last three are Erlang expressions, in which `{value}` stands for the
variable that holds the value, and `{json}` for the one that holds its JSON
form. An expression:

- **Uses its placeholder and no other `{name}`** — a test refuses any other,
  which the generator would leave in the Erlang as it is. The test counts
  every word in braces, so a tuple of one atom takes spaces: `{ error }`.
- **Writes Erlang braces as they are** — as in `{ok, _}`.
- **May span several lines** — each indented relative to the first, as in
  `DnsServers`.
- **Generates no code when it's only its placeholder** — the module then uses
  the variable itself, with no line of its own: `to_print="{json}"` prints the
  JSON form as it is.

A list type prints its JSON form as comma-separated values:
`to_print="od_error:format_csv({json})"`. `TokenType` is a type that sets all
four attributes.

## Adding a POSIX error code

`ERRNOS` in `generators/erlang/constants.py` holds the POSIX error codes
known to Onedata: a name for every error number of Linux, and two second
names that are codes of their own, `EWOULDBLOCK` for `EAGAIN` and `ENOTSUP`
for `EOPNOTSUPP`. It's the single
source of what the generated Erlang code knows about them:

- **`errno.hrl`** — a `?EXXX` macro per code, plus the aliases of
  `ERRNO_ALIASES`: other names of these codes, as macros only, such as
  `?ENOATTR` for `?ENODATA`; no other generated list holds the aliases.
- **`od_error:errno()`** — the type of these codes (and `?OK`).
- **`errors:is_posix_code/1`** — `true` for exactly these codes.
- **`errors:posix_codes/0`** — the list of these codes, without `?OK`.

The generator validates the `errno` field of an error definition against the
same list. A code is added when Linux adds an error number: the list
already names every one.

A new code has to reach each place below by hand. On its way from a storage
helper to Oneclient it passes the NIF, `errors:is_posix_code/1`, the enum, and
helpers' translation, in this order.

> [!WARNING]
> **A Oneclient that doesn't know a value of `Status.Code` waits until its
> timeout.** The field is `required`, so such a Oneclient drops the whole
> message that holds the value.

- [ ] `op-worker/c_src/helpers/helpers_nif.cc#error_to_atom`, which names the
      error that a storage helper raises. It holds one name per number, the
      one that the error definitions use: `eagain` and `enotsup`, not
      `ewouldblock` and `eopnotsupp`. No test checks that it holds every code:
      a number that it doesn't find reaches op-worker as an atom made of the
      error's message text, which isn't a POSIX code, and op-worker answers
      Oneclient with `EAGAIN`.
- [ ] `ERRNOS`, which `errors:is_posix_code/1` is generated from, and the
      code's HTTP status in `definitions/posix/posix.yaml`, by the table
      [below](#the-posix-error). The file gives 400 to a code that
      it doesn't name, so add a clause when another status fits the code
      better. The change then goes to ctool, with a row for the code in
      `posix_http_code_test_/0` in `ctool/test/errors_tests.erl`; see
      [Taking a change to ctool](#taking-a-change-to-ctool).
- [ ] The `Status.Code` enum in `clproto/proto/common_messages.proto`. An
      eunit test of op-worker compares the enum with `errors:posix_codes/0`.
- [ ] `helpers/src/messages/status.cc#GetTranslation`, which maps a value of
      the enum to a `std::errc` on the client's side. A unit test of helpers
      checks that every value of the enum has a translation.
- [ ] The pins that carry the enum and the translation: helpers' `clproto`
      submodule, op-worker's `clproto` and `helpers` in `rebar.config` and
      `rebar.lock`, and Oneclient's `helpers` submodule.

Other lists translate the codes for their users, and none of them needs every
code:

- **OneS3** — for a code that it lacks,
  `oneclient/s3/s3Exception.cc#S3Exception::raiseFromSystemError` answers
  `InternalServerError`.
- **OnedataRESTFS** — it reads
  `onedatarestfs/fs/onedatarestfs/errors.py#POSIX_TO_PYFS_ERROR_MAP` only
  for a `posix` error with HTTP 400, so the map matters for the codes that
  `posix.yaml` gives 400; for a code that the map lacks, it gives `FSError`.
- **The GUI** — its texts are in
  `onedata-gui-common/app/locales/en/onedata-gui-common/errors/backend-errors.js`,
  and a code that they lack gets none.

### The `posix` error

`posix` (`definitions/posix/posix.yaml`) carries the errno as its argument,
so its HTTP status code comes from the errno: the definition holds
`to_http_code/1` as Erlang code, by the classes below, and has no class
itself. `errorOnNodes` (`onepanel/on_nodes.yaml`) is the other definition
without a class: it takes the HTTP status code of the error inside it.

| errno | Class | HTTP |
|---|---|---|
| `ENOENT` | `NOT_FOUND` | 404 |
| `EACCES`, `EPERM`, `EROFS` | `PERMISSION_DENIED` | 403 |
| `EEXIST` | `ALREADY_EXISTS` | 409 |
| `ENOTEMPTY`, `EBUSY`, `EINPROGRESS`, `ENOTSUP`, `EOPNOTSUPP`, `ENOSYS` | `FAILED_PRECONDITION` | 409 |
| `ENOSPC`, `EDQUOT` | `RESOURCE_EXHAUSTED` | 409 |
| `ECANCELED` | `ABORTED` | 409 |
| `EAGAIN`, `EWOULDBLOCK`, `ETIMEDOUT`, the network codes (`ENETUNREACH`, `ENETDOWN`, `EHOSTUNREACH`, `ECONNREFUSED`, `ECONNRESET`, `ENOTCONN`, `EHOSTDOWN`, `ENONET`, `ESHUTDOWN`, `ECOMM`), `EKEYEXPIRED` | `UNAVAILABLE` | 503 |
| `EIO`, `EREMOTEIO`, `EUCLEAN`, `EHWPOISON`, `ESTALE`, `ENOKEY`, `EKEYREVOKED`, `EKEYREJECTED`, `ENOMEDIUM`, `EMEDIUMTYPE` | `INTERNAL` | 500 |
| any other, such as `ENODATA` or `EINVAL` | `INVALID_ARGUMENT` | 400 |

The table goes the other way from the [class table](#choosing-a-class), from an errno to a class,
and the two don't mirror each other. `EPERM`, for one, is the errno of
`FAILED_PRECONDITION`: Linux returns it when the state of a file forbids an
operation, as
[unlink(2)](https://man7.org/linux/man-pages/man2/unlink.2.html#ERRORS)
does for an immutable file. A `posix` error with `EPERM` gets 403, as one
with `EACCES` does: op-worker raises it, among other places, for a space
privilege that the user lacks
(`op-worker/src/logic/space_logic.erl#assert_has_eff_privilege/3`).

## Taking a change to ctool

This is the team's step: a contributor from outside the team stops at the
pull request, and the team takes the change to ctool after the merge.

ctool keeps this repository as its `onedata_errors` submodule and tracks the
generated files in git. Its build runs `ctool/scripts/generate_errors.sh`,
which calls `make erlang` when the submodule's commit differs from the one
that the files were last generated from. So a change to this repository
reaches ctool as one commit, the bump of the submodule with the regenerated
files:

1. Commit the change here and push it. `generate_errors.sh` compares
   commits, so it doesn't regenerate from an uncommitted change in the
   submodule. And ctool's `.gitmodules` gives the submodule the relative
   URL `../onedata-errors.git`, which resolves next to the remote that ctool
   was cloned from: in a clone of Onedata's ctool, the submodule fetches
   from Onedata's repository, which has to hold the commit. A merged pull
   request's commits are there already, under their own hashes.
2. In ctool, move the `onedata_errors` submodule to that commit, `COMMIT`,
   and stage it:

   ```bash
   git -C onedata_errors fetch
   git -C onedata_errors checkout COMMIT
   git add onedata_errors
   ```

   The build first checks the submodule out at the commit that ctool records,
   which undoes a bump that isn't staged.
3. Build ctool with `make`. The build regenerates the errors and copies them
   over the tracked files.
4. Update `ctool/test/errors_tests.erl`:
   - For a new error, add its test case to `testcases/0`: the suite fails on
     an error that it doesn't test.
   - For an error whose HTTP status code or errno changes, add a row to
     `http_code_and_errno_test_/0` with the new code and errno.
5. Commit the bump together with the regenerated files.

A service gets the change when it moves its ctool ref, in `rebar.config` and
`rebar.lock`.

## Submitting a change

1. Fork the repository and create a branch from `develop`.
2. Make your change, and run `make format` and `make check`; for a change
   to the [generator's code](#changing-the-generators-code),
   `make builder-check` too.
3. Open a pull request against `develop`. Once it's merged, the team takes
   the change to ctool; see
   [Taking a change to ctool](#taking-a-change-to-ctool).

## Reporting issues

Open an [issue on GitHub](https://github.com/onedata/onedata-errors/issues)
with what you were doing, what happened instead, and the steps to reproduce
it. To propose a change first, such as a new dependency, say what you'd change
and why.

## License

By contributing you agree that your contributions are licensed under the MIT
license; see [LICENSE.txt](LICENSE.txt).
