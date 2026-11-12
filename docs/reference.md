---
audience: integrator
source_modules:
  - onedata-errors/definitions
  - onedata-errors/retired.yaml
  - onedata-errors/generators/erlang/definitions.py
  - onedata-errors/generators/erlang/constants.py
  - onedata-errors/generators/erlang/arg_types.py
  - onedata-errors/generators/erlang/args_code.py
  - onedata-errors/generators/erlang/error_module.py
  - onedata-errors/generators/erlang/templates
  - ctool/src/auth/aai.erl
  - ctool/src/auth/token_type.erl
  - ctool/src/auth/caveats.erl
  - ctool/src/graph_sync/gri.erl
  - ctool/src/space_support/support_stage.erl
  - ctool/src/time_series/metric_config.erl
  - ctool/src/automation/automation.erl
  - ctool/src/automation/data/atm_data_type.erl
  - ctool/src/automation/workflow_schema/atm_task_argument_value_builder.erl
  - ctool/src/utils/ip_utils.erl
source_commits:
  onedata-errors: d42d587
  ctool: cc431355
---

# Error definitions

Every error that a Onedata service reports is defined once, in a YAML file
under `definitions/`. The definition names the error with its `id`, says with
its `class` what the client has to do about it, lists the values it carries
as `args`, and gives the text that a person reads: a `description` and,
sometimes, a `hint`. A service builds the error's JSON from the definition,
and a client recognizes the error by its `id`. How to add or change a
definition is in [CONTRIBUTING](../CONTRIBUTING.md#defining-an-error).

A definition and the error's JSON built from it, without the [errors partly
written in Erlang](#errors-partly-written-in-erlang); the argument types and the
keys of `ctx` are in the tables below. The dashed arrows name the keys of the
JSON that the definition and its arguments fill; the class, and the definition's
`http_code` and `errno` that override it, decide only the HTTP status code and
the errno.

```mermaid
classDiagram
    direction TB
    class definition {
        <<map>>
        id: string
        description: string
        hint: string
        http_code: integer = class's
        errno: string = class's
        reason: string
        frozen: boolean = false
    }
    class argument {
        <<map>>
        name: string
        nullable: boolean = false
        print_if_null: string
    }
    class argument_type {
        <<map>>
    }
    class error_class {
        <<map>>
        http_code: integer
        errno: string
    }
    class error_json {
        <<map>>
        id: string
        description: string
        details: object name → value
        hint: string
    }
    class ctx {
        <<map>>
    }

    %% Layout: the class's edge comes first, which puts the class on the left,
    %% away from the error's JSON on the right.
    definition o-- "1" error_class : class
    definition *-- "*" argument : args
    argument o-- "1" argument_type : type
    definition ..> error_json : id, description, hint
    argument ..> error_json : details, printed in description
    error_json *-- "0..1" ctx : ctx
```

## Files

<sub>source:
`onedata-errors/generators/erlang/definitions.py#load_definitions`</sub>

A definition is a file `definitions/<category>/<name>.yaml`. The category is a
directory, such as `auth/token/` or `op_worker/storage/`, that groups errors;
it doesn't reach the JSON. The file name is unique across the categories. The
error's identity is its `id`, not the file name.

`retired.yaml` at the repository root lists the `id`s of removed errors, which
no definition may use again; see [Stability](#stability).

## A definition

<sub>source:
`onedata-errors/generators/erlang/definitions.py#_load_error_definition`</sub>

| Field | Required | Holds | In the JSON |
|---|---|---|---|
| `id` | ✓ | the error's identity, in camelCase, unique across the definitions; it never changes | `id` |
| `class` | ✓, except for the two errors whose HTTP status code depends on an argument; see [Errors partly written in Erlang](#errors-partly-written-in-erlang) | what the client has to do; it gives the error its HTTP status code and errno, unless the definition overrides them; see [Classes](#classes) | not in the JSON |
| `args` | — | the error's [arguments](#an-argument), in order | `details`, a key per argument |
| `description` | ✓; `null` next to `x-erl-to_json` | in English, usually one sentence: what failed and why; `{name}` stands for an argument or a macro; see [The description and the hint](#the-description-and-the-hint) | `description` |
| `hint` | — | one sentence: what the client can do about the error | `hint` |
| `http_code` | — | an HTTP status code in place of the class's | not in the JSON |
| `errno` | — | a POSIX error code in place of the class's | not in the JSON |
| `reason` | with `http_code` or `errno` | why the error's code differs from its class's | not in the JSON |
| `frozen` | — | `true` for an error that services match in their code; see [Stability](#stability) | not in the JSON |
| `deprecated` | — | `true` for four errors of an older form: `alreadyExists`, `notFound`, `notSupported`, and `timeout`. Their JSON holds only `id` and `description`; see [Errors partly written in Erlang](#errors-partly-written-in-erlang) | not in the JSON |
| `x-erl-…` | — | keys that only the Erlang generator reads; see [Errors partly written in Erlang](#errors-partly-written-in-erlang) | not in the JSON |

`errno` is a name from `ERRNOS` in `generators/erlang/constants.py`: one for
every error number of
[Linux](https://github.com/torvalds/linux/blob/master/include/uapi/asm-generic/errno.h)
up to 133, `EHWPOISON`, plus `EWOULDBLOCK` and `ENOTSUP`. On Linux these two
share the numbers of `EAGAIN` and `EOPNOTSUPP`, but here each name is a value of
its own: an error carries the name that it was given, and the definitions use
`ENOTSUP`, never `EOPNOTSUPP`. `http_code` is one of the keys of
`HTTP_CODE_TO_MACRO` in the same file.

Every definition in the repository but the four `deprecated` ones keeps the
rules below. The items marked *(Erlang)* come from the Erlang generator rather
than from the format. The generator refuses a definition that:

- lacks `id` or `description`, or has an argument without `name` or `type`;
- has an unknown `class`, `errno`, or argument type, or an `http_code` that has
  no macro *(Erlang)*;
- has no `class`, unless its `http_code` is Erlang code, or has a `class` next
  to an `http_code` that is Erlang code, or next to `x-erl-to_errno`
  *(Erlang)*;
- has an `x-erl-to_json`, `x-erl-from_json`, or `x-erl-to_errno` that holds no
  Erlang code *(Erlang)*;
- overrides a code without a `reason`, has a `reason` without an override, or
  overrides a code with the class's own;
- has a `hint` with a brace, as in a `{placeholder}`, or a `hint` next to
  `x-erl-to_json` *(Erlang)*;
- has a `frozen` that isn't `true` or `false`;
- has an argument with `print_if_null` that isn't `nullable`, or, without
  `x-erl-to_json`, a `nullable` argument in the description whose type the
  Erlang code prints as a number or a term rather than as a string: `Integer`,
  `ProviderSupportStage`, `StorageSupportStage` *(Erlang)*;
- is a file in `definitions/` without the extension `.yaml`.

## An argument

<sub>source: `onedata-errors/generators/erlang/definitions.py#_load_arg`</sub>

| Field | Required | Holds |
|---|---|---|
| `name` | ✓ | the key of the value in `details`, and the name that the description refers to as `{name}` |
| `type` | ✓ | one of the [argument types](#argument-types) |
| `nullable` | — | `true` when the value may be null: the key then holds `null`, and a decoder reads a missing key as null; `false` by default |
| `print_if_null` | — | what the description shows for a null value, only with `nullable: true`; without it, `null` |

## Classes

<sub>source: `onedata-errors/generators/erlang/constants.py#ERROR_CLASSES`</sub>

A class says what the client has to do about an error, and gives the error its
HTTP status code and its errno, the POSIX error code that an application on a
Oneclient mount sees. The classes are named after
[gRPC's status codes](https://github.com/googleapis/googleapis/blob/master/google/rpc/code.proto),
and the client's action tells them apart as it does there: to retry the same
call is `UNAVAILABLE`, to retry the whole operation one level up is `ABORTED`,
and not to retry until someone changes the state is `FAILED_PRECONDITION`.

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
| `UNKNOWN` | the error can't be classified, such as one that only a newer service knows | 500 | `EIO` | doesn't retry by itself | an `id` that the service doesn't know |

The class isn't in the JSON. A client learns it from the error's definition, by
the `id`, and treats an `id` that its copy of the definitions lacks as
`UNKNOWN`. Two errors have no class, `posix` and `errorOnNodes`; their codes
come from an argument (see [Errors partly written in
Erlang](#errors-partly-written-in-erlang)). Without the definitions, a REST
client has the HTTP status code, which several classes share, and an application
on a Oneclient mount has the errno. Where the table differs from gRPC:

- **`FAILED_PRECONDITION` is 409, not 400.** Without the class in the JSON, its
  HTTP status code tells a REST client what to change: 400 the request, 409
  the state. 409 alone doesn't mean "already exists": that takes the `id`.
- **`RESOURCE_EXHAUSTED` is 409, not 429.** No error is about throttling.
- **A timeout is `UNAVAILABLE`.** The waits that time out are the service's
  own, not a deadline that the caller set, so there's no `DEADLINE_EXCEEDED`.
- **POSIX `ECANCELED` is `ABORTED`, and there's no `CANCELLED`.**
- **`UNIMPLEMENTED` is narrower.** An operation that the resource or the
  configuration doesn't support is `FAILED_PRECONDITION` with the errno
  `ENOTSUP`, an [override](#a-definition) of the class's errno.

An error with `http_code` or `errno` in its definition has that code in place of
its class's, and states why in `reason`.

## Argument types

<sub>source: `onedata-errors/generators/erlang/arg_types.py#ARG_TYPES`</sub>

A type says what value an argument holds, its JSON form in `details`, and how
the description prints it. Some types encode their value with a function of
ctool, the library that the Erlang services of Onedata share; the table gives
the result, and the function where its set of values is long.

| Type | Value | JSON | Printed |
|---|---|---|---|
| `AaiService` | a Onedata service | object: `type`, one of `oz_worker`, `oz_panel`, `op_worker`, `op_panel`, and `id` | `<type>:<id>` |
| `AaiSubject` | who makes a request | object: `type`, one of `nobody`, `user`, `group`, `oneprovider`, and `id`, `null` for `nobody`; the system's own subject is sent as `nobody` | `<type>:<id>` from the Erlang term: `nobody:undefined`, and `root:undefined` for the system's own subject |
| `AtmDataType` | an automation data type | string: `array`, `boolean`, `dataset`, `file`, `group`, `number`, `object`, `range`, `string`, or `timeSeriesMeasurement` | as in the JSON |
| `AtmDataTypes` | automation data types | array of `AtmDataType` strings | comma-separated |
| `AtmStoreTypes` | automation store types | array of strings, each `auditLog`, `list`, `range`, `singleValue`, `timeSeries`, or `treeForest` | comma-separated |
| `AtmTaskArgumentValueBuilderType` | how an automation task's argument gets its value | string: `iteratedItem`, `const`, `object`, `storeCredentials`, or `singleValueStoreContent` | as in the JSON |
| `AtmTaskArgumentValueBuilderTypes` | several of these | array of `AtmTaskArgumentValueBuilderType` strings | comma-separated |
| `AtmWorkflowSchemaIds` | IDs of automation workflow schemas | array of strings | comma-separated |
| `Atom` | a name whose meaning depends on the definition, such as a POSIX error code in `posix` | string | as in the JSON |
| `Binaries` | strings | array of strings | comma-separated |
| `Binary` | a string | string | as it is |
| `DnsServers` | DNS servers | array of strings, each an IPv4 address or `system defaults` | comma-separated |
| `GriEntityType` | the kind of an entity in Onedata's graph of resources | string, such as `space`, `user`, or `file`; the set is in [`gri:serialize_type/2`](https://github.com/onedata/ctool/blob/develop/src/graph_sync/gri.erl) | as in the JSON |
| `Integer` | an integer | number | in decimal |
| `InviteTokenType` | the kind of an invite token, or any kind | string: `any`, `userJoinGroup`, `groupJoinGroup`, `userJoinSpace`, `groupJoinSpace`, `supportSpace`, `harvesterJoinSpace`, `registerOneprovider`, `userJoinCluster`, `groupJoinCluster`, `userJoinHarvester`, `groupJoinHarvester`, `spaceJoinHarvester`, `userJoinAtmInventory`, or `groupJoinAtmInventory` | in snake case, such as `user_join_space` |
| `Json` | any JSON value | the value as it is | as compact JSON text |
| `MetricConfig` | the configuration of a time series metric | object: `resolution` in seconds, 0 for infinity; `retention`, a positive integer; `aggregator`, one of `sum`, `max`, `min`, `first`, `last`, `avg`; a decoder accepts only the resolutions 0, 1, 5, 60, 3600, 86400, 604800, 2592000, and 31536000 | `metric_config{resolution = 60, retention = 1440, aggregator = sum}` |
| `OnedataError` | another error | the other error's JSON, of the [same shape](#the-errors-json) | the other error's description |
| `Path` | a file system path | string | as in the JSON |
| `ProviderSupportStage` | a Oneprovider's stage in supporting a space | string: `none`, `joining`, `active`, `remodelling`, `evictingReplicas`, `purgingStorages`, `purgingDatabase`, or `retired` | in snake case, such as `evicting_replicas` |
| `StorageSupportStage` | a storage's stage in supporting a space | string: `none`, `joining`, `active`, `resizing:<target size>`, `purging`, `retiring`, or `retired` | as an Erlang term, such as `{resizing,1073741824}` |
| `TokenType` | the type of a token | object with one key: `accessToken`, holding `{}` or `{"sessionId": …}`; `identityToken`, holding `{}`; or `inviteToken`, which holds `inviteType`, the target's ID under a key that depends on the type, and `parameters`; see [`token_type:to_json/1`](https://github.com/onedata/ctool/blob/develop/src/auth/token_type.erl) | such as `invite token for a user to join space "s1"` |
| `TscLayout` | the layout of a time series collection | object: the name of each time series, with the array of its metrics' names | `<series> -> [<metric>, …]`, comma-separated |
| `UnverifiedCaveat` | a caveat of a token that failed verification | object with `type`, one of `time`, `ip`, `asn`, `geo.country`, `geo.region`, `service`, `consumer`, `interface`, `api`, `data.readonly`, `data.path`, `data.objectid`, and the caveat's own fields, except the deprecated scope caveat, `{"scope": "identityToken"}`; see [`caveats:to_json/1`](https://github.com/onedata/ctool/blob/develop/src/auth/caveats.erl) | a sentence, such as `unverified time caveat: this token has expired at …` |

`AtmDataTypes` is in no definition today. The errors with `x-erl-to_json`
build their JSON in Erlang code, which needn't follow their arguments' types;
see [Errors partly written in Erlang](#errors-partly-written-in-erlang).

<!-- FLAG: VFS-12587 changes this: `AtmDataTypes` and `AtmTaskArgumentValueBuilderTypes` are replaced with a list of `AtmDataType` and of `AtmTaskArgumentValueBuilderType` -->
<!-- FLAG: VFS-12588 changes this: `Atom` is replaced with an enum type with a concrete set of values -->
<!-- FLAG: VFS-12589 changes this: `Path` is removed -->

## The description and the hint

<sub>source:
`onedata-errors/generators/erlang/error_module.py#_generate_description_tokens`,
`onedata-errors/generators/erlang/templates/od_error.erl.template#format_description/2`</sub>

The description, in English and usually one sentence, is read by the developer
of a REST client and by an operator reading a log. `{name}` in it stands for the
argument of that name, printed as its [type](#argument-types) prints it; a null
value prints the argument's `print_if_null`, or `null` without one. A
description with placeholders ends with exactly one full stop: the generated
code trims the full stops at the description's end and adds one, so a
description that ends with a placeholder needs none of its own.

A few descriptions refer to a macro of the Erlang code in place of an argument;
see [Errors partly written in Erlang](#errors-partly-written-in-erlang).

The hint is a fixed sentence, with no placeholders: what the client can do about
the error. It's in the JSON under its own key, `hint`, next to the description.
The GUI shows its own texts, which it finds by the `id`; for an `id` with no
text of its own, the user sees only the error's JSON, its description included.

## The error's JSON

<sub>source:
`onedata-errors/generators/erlang/error_module.py#_generate_to_json_callback`,
`onedata-errors/generators/erlang/templates/od_error.erl.template#ctx_to_json/1`</sub>

A service sends an error as a JSON object; a REST response carries it under
the key `error`.

| Key | Present | Holds |
|---|---|---|
| `id` | always | the definition's `id` |
| `description` | always | the description, with the arguments printed in |
| `details` | when the definition has arguments | a key per argument, holding its value in the type's JSON form, or `null` |
| `hint` | when the definition has a hint | the hint |
| `ctx` | always, except in the four `deprecated` errors, and in an unrecognized error passed on without one | where and when the error was raised, or `null` when the code that raised it gave no context |

The six errors with `x-erl-to_json` have these keys, with `details` of their
own; see [Errors partly written in Erlang](#errors-partly-written-in-erlang).

`ctx` has nine keys, each `null` when it's unknown:

| Key | Holds |
|---|---|
| `onedataErrorsRevision` | the commit of this repository that the service's code was generated from, its first eight characters |
| `module`, `line` | the place in the code that raised the error |
| `timestamp` | the time, in milliseconds since the Unix epoch |
| `service` | the service that raised it: `ozw` (Onezone), `opw` (Oneprovider), `ozp` or `opp` (their Onepanels) |
| `serviceId`, `serviceDomain`, `serviceReleaseVersion`, `serviceBuildVersion` | that service's ID, domain, and versions |

An `unauthorized` error with a nested `tokenInvalid`, raised outside any
service, leaves the service's keys `null`. The nested error's `ctx` has the same
keys and is cut short here:

```json
{
  "id": "unauthorized",
  "details": {
    "authError": {
      "id": "tokenInvalid",
      "description": "The token is not valid.",
      "ctx": { "...": "the same keys as below" }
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

### Decoding

<sub>source:
`onedata-errors/generators/erlang/templates/errors.erl.template#from_json/1`,
`onedata-errors/generators/erlang/args_code.py#decode_arg`</sub>

Services of different versions pass errors to one another, so an error may reach
a client through a service that decoded it, by its `id`, with that service's own
copy of the definitions:

- **An `id` that it doesn't know**, and any JSON that it can't decode, it
  keeps as an unrecognized error, class `UNKNOWN`: it passes the JSON on as it
  came, with a `description` added when there's none. Such JSON includes a
  value outside the set of a type, such as a stage that a newer service added,
  a missing key of an argument that isn't `nullable`, and a `service` in `ctx`
  that it doesn't know.
- **A key of `details` that it doesn't know**, it ignores.
- **A missing key of a `nullable` argument**, it reads as `null`.
- **A key of `ctx` that it doesn't know**, it keeps and passes on, from
  Oneprovider 21.02.9 and 25.0 onward; a missing `ctx`, it passes on with every
  key `null`.
- **A top-level key that it doesn't know**, it drops from an error that it
  recognizes, whose JSON it builds anew; an unrecognized error passes on as
  it came.

## Stability

<sub>source: `onedata-errors/retired.yaml`,
`onedata-errors/tests/frozen_errors.yaml`,
`onedata-errors/tests/test_definitions.py#test_retired_ids_are_not_reused`</sub>

What a client can rely on between versions:

- **An `id` never changes, and neither does what the error means.** A removed
  error's `id` goes to `retired.yaml`, and never comes back: a service of an
  older version would decode it as the removed error.
- **The keys of `details` change only within limits.** An argument is added
  to an existing error only as `nullable`, so an error from an older service
  lacks it and a client reads the missing key as `null`. An argument is
  renamed or removed only when the older services have it `nullable`.
- **A `frozen` error keeps its `id` and the keys of its details for good.**
  Services match these errors in their code, by the `id` and the keys;
  `tests/frozen_errors.yaml` lists them.
- **The HTTP status code, the errno, the description, and the hint may
  change between versions.** Each service computes them from its own copy of
  the definitions. The exception is an HTTP status code that another service
  reads: every version of Onepanel finds out that Onezone lacks a GUI version
  from the 400 of `badValueIdNotFound`, so that error keeps 400 although it's
  `NOT_FOUND`.

## Errors partly written in Erlang

<sub>source:
`onedata-errors/generators/erlang/definitions.py#_load_error_definition`</sub>

The keys that start with `x-erl-`, an `http_code` that holds Erlang code, and
`deprecated` are read only by the Erlang generator. A definition with one of
them isn't described by its YAML alone: part of the error is in Erlang code.

| Key | For a reader of the YAML | The errors with it |
|---|---|---|
| `x-erl-to_json` | the JSON is built by Erlang code, with the `details` in the table below; the `description` may then be `null`, and the error has no `hint` | `badData`, `relationAlreadyExists`, `relationDoesNotExist` (these three with a `null` description), `forbiddenForCurrentArchiveState`, `nodeNotCompatible`, `storageTestFailed` |
| `x-erl-from_json` | the JSON is decoded by Erlang code | `badData`, `forbiddenForCurrentArchiveState`, `storageTestFailed` |
| `http_code` as Erlang code | the HTTP status code depends on an argument, as described below; the error has no class | `posix`, `errorOnNodes` |
| `x-erl-to_errno` | the errno depends on an argument, next to an `http_code` in Erlang | `posix` |
| `x-erl-headers` | the description refers to a macro of the Erlang code by an alias, in place of an argument | `badValueFullName`, `badValueName`, `badValuePassword`, `badValueUsername`; also `nodeNotCompatible`, with a header file and no macro |
| `deprecated` | the JSON holds only `id` and `description`; the Erlang generator skips the definition, and the services' code for it is written by hand | `alreadyExists`, `notFound`, `notSupported`, `timeout` |

The six errors with `x-erl-to_json` have `id`, `ctx`, and `description` like
the others, and these `details`:

| Error | `details` |
|---|---|
| `badData` | `key`, a string, and either `specificError`, another error's JSON, or `hint`, a string or `null`, in place of its declared argument `specificErrorOrHint` |
| `relationAlreadyExists` | `childType` and `parentType`, as `GriEntityType` strings; `childId` and `parentId` |
| `relationDoesNotExist` | the same keys, with `childType` and `parentType` as the Erlang names of the entity types, such as `od_space` |
| `nodeNotCompatible` | `hostname` and `clusterType`, as their types give them |
| `forbiddenForCurrentArchiveState` | `currentState` and `allowedStates`, each a string that holds the value's JSON text |
| `storageTestFailed` | `operation`, as its type gives it |

<!-- FLAG: VFS-12637 changes this: the four errors are generated like the others, and `deprecated` goes -->

`posix` carries the errno as its argument, and its HTTP status code comes
from the errno:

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

The table goes from an errno to a class, the reverse of the [class
table](#classes), and the two don't mirror each other. `EPERM`, for one, is the
errno of `FAILED_PRECONDITION`: Linux returns it when the state of a file
forbids an operation, as
[unlink(2)](https://man7.org/linux/man-pages/man2/unlink.2.html#ERRORS) does for
an immutable file. A `posix` error with `EPERM` gets 403, as one with `EACCES`
does: Oneprovider raises `EPERM`, among other places, for a space privilege that
the user lacks.

`errorOnNodes` carries another error as its argument `error`, and takes that
error's HTTP status code.
