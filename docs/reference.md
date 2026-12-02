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
  - onedata-errors/generators/erlang/headers.py
  - onedata-errors/generators/erlang/render.py
  - onedata-errors/generators/erlang/templates
  - ctool/src/auth/aai.erl
  - ctool/src/auth/token_type.erl
  - ctool/src/auth/caveats.erl
  - ctool/src/graph_sync/gri.erl
  - ctool/src/space_support/support_stage.erl
  - ctool/src/time/time.erl
  - ctool/src/time_series/metric_config.erl
  - ctool/src/automation/automation.erl
  - ctool/src/automation/data/atm_data_type.erl
  - ctool/src/automation/workflow_schema/atm_task_argument_value_builder.erl
  - ctool/src/utils/ip_utils.erl
  - onepanel/src/modules/clusters.erl
  - onepanel/src/services/modules/service_onepanel.erl
  - onepanel/src/services/modules/service_oneprovider.erl
source_commits:
  onedata-errors: 84b6edf
  ctool: ebf6aefb
  onepanel: 3d096625a4
---

# Error definitions

Every error that a Onedata service reports is defined once, in a YAML file
under `definitions/`. The definition names the error with its `id`, says with
its `class` what the client has to do about it, lists the values it carries
as `args`, and gives the text that a person reads: a `description` and,
sometimes, a `hint`. A service builds the error's JSON from the definition,
and a client recognizes the error by its `id`. How to add or change a
definition is in [CONTRIBUTING](../CONTRIBUTING.md).

A definition and the error's JSON built from it, without the [errors partly
written in Erlang](#errors-partly-written-in-erlang); the [argument
types](#argument-types) and the [keys of `ctx`](#the-errors-json) are in the
tables below. The class, and the definition's `http_code` and `errno` that
override it, decide only the HTTP status code and the errno.

```mermaid
---
config:
  layout: dagre
  look: classic
---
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
    argument ..> error_json : details, description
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
`onedata-errors/generators/erlang/definitions.py#_load_error_definition`,
`onedata-errors/generators/erlang/error_module.py#_check_erlang_vars`,
`onedata-errors/generators/erlang/headers.py#_check_macro_names`</sub>

| Field | Required | Holds | In the JSON |
|---|---|---|---|
| `id` | ✓ | the error's identity, in camelCase, unique across the definitions; it never changes | `id` |
| `class` | ✓, except for the two errors whose HTTP status code depends on an argument; see [Errors partly written in Erlang](#errors-partly-written-in-erlang) | what the client has to do; it gives the error its HTTP status code and errno, unless the definition overrides them; see [Classes](#classes) | not in the JSON |
| `args` | — | the error's [arguments](#an-argument), in order | `details`, a key per argument |
| `description` | ✓; `null` next to `x-erl-to_json` | in English, usually one sentence: what failed and why; `{name}` stands for an argument or a macro; see [The description and the hint](#the-description-and-the-hint) | `description` |
| `hint` | — | what the client can do about the error, in one sentence; a second sentence may warn that the action is risky | `hint` |
| `http_code` | — | an HTTP status code in place of the class's | not in the JSON |
| `errno` | — | a POSIX error code in place of the class's | not in the JSON |
| `reason` | with `http_code` or `errno` | why the error's code differs from its class's | not in the JSON |
| `frozen` | — | `true` for an error that Oneproviders older than 26.0 match in their code; see [Stability](#stability) | not in the JSON |
| `deprecated` | — | `true` for four errors of an older form: `alreadyExists`, `notFound`, `notSupported`, and `timeout`. Their JSON holds only `id` and `description`; see [Errors partly written in Erlang](#errors-partly-written-in-erlang) | not in the JSON |
| `x-erl-…` | — | four keys that only the Erlang generator reads; see [Errors partly written in Erlang](#errors-partly-written-in-erlang) | not in the JSON |

`errno` is a name from `ERRNOS` in `generators/erlang/constants.py`: one for
every error number of
[Linux](https://github.com/torvalds/linux/blob/master/include/uapi/asm-generic/errno.h)
up to 133, `EHWPOISON`, plus `EWOULDBLOCK` and `ENOTSUP`. On Linux these two
share the numbers of `EAGAIN` and `EOPNOTSUPP`, but here each name is a value of
its own: an error carries the name that it was given, and the definitions use
`ENOTSUP`, never `EOPNOTSUPP`. `http_code` is one of the keys of
`HTTP_CODE_TO_MACRO` in the same file.

Every definition in the repository but the four `deprecated` ones keeps the
rules below. The Erlang generator refuses a definition that breaks a rule of
the format, one that:

- lacks `id` or `description`, or has an argument without `name` or `type`;
- isn't a map, or has `args` that isn't a list, an `id` that isn't text or is
  empty, an `http_code` that is neither an integer nor
  [Erlang code](#errors-partly-written-in-erlang) as text, or a
  `description`, a `class`, an `errno`, a `hint`, a `reason`, or a
  `print_if_null` that is neither text nor `null` (a `null` in any of these
  but `description` is the same as leaving the key out, so `class: null` is no
  class);
- has a key that the tables on this page don't name, in the definition or in
  an argument;
- has an `id` or an argument's `name` that isn't camelCase, or two arguments
  of one name;
- has a placeholder in the description that names neither an argument nor a
  macro of `x-erl-headers`;
- has an unknown `class` or `errno`, or an argument type written otherwise
  than in [Argument types](#argument-types);
- overrides a code without a `reason`, has a `reason` without an override, or
  overrides a code with the class's own;
- has a `hint` with a brace, as in a `{placeholder}`;
- has a `frozen` or a `nullable` that isn't `true` or `false`;
- has an argument with `print_if_null` that isn't `nullable`;
- is a file in `definitions/` without the extension `.yaml`.

It also refuses a definition that breaks a limit of its own, one that:

- has an `http_code` that has no macro;
- has no `class`, unless its `http_code` is Erlang code, or has a `class` next
  to an `http_code` that is Erlang code, or next to `x-erl-to_errno`;
- has an `x-erl-to_json`, `x-erl-from_json`, or `x-erl-to_errno` that isn't
  text or is blank, an `http_code` given as blank text, or an `x-erl-headers`
  of a shape other than the one that CONTRIBUTING's
  [Erlang-specific keys](../CONTRIBUTING.md#erlang-specific-keys) shows, where
  `include` and `macros` are each optional;
- has a `deprecated` that isn't `true` or `false`;
- has a `hint` next to `x-erl-to_json`, or a `null` description without
  `x-erl-to_json`;
- has, without `x-erl-to_json`, a `nullable` argument in the description whose
  type the Erlang code prints as a number or a term rather than as a string:
  `Integer`, `ProviderSupportStage`, `StorageSupportStage`;
- has two arguments whose names come out the same when `Json`, `Print`,
  `JsonTmp`, or `PrintTmp` is added to either or to neither, such as `limit`
  and `limitJson`;
- has an argument whose name, with one of those added or none, is
  `errorCtx`, `errorCtxJson`, `odErrorJson`, `detailsJson`, or `element`, such
  as `details`;
- is a file named after another error's file with `_id` or `_type` added, such
  as `bad_value_token_type.yaml` next to `bad_value_token.yaml`, or is
  `unrecognized_error.yaml` or `unrecognized_error_type.yaml`, whose macros
  the generated code already defines; see CONTRIBUTING's
  [Where the file goes](../CONTRIBUTING.md#where-the-file-goes).

## An argument

<sub>source: `onedata-errors/generators/erlang/definitions.py#_load_arg`</sub>

| Field | Required | Holds |
|---|---|---|
| `name` | ✓ | the key of the value in `details`, and the name that the description refers to as `{name}`; in camelCase: a lowercase letter, then letters and digits |
| `type` | ✓ | one of the [argument types](#argument-types): a name, such as `Binary`, or a list or an enum, `{List: <type>}` or `{Enum: [<value>, …]}` |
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
| `FAILED_PRECONDITION` | the system isn't in the state that the operation needs | 409 | `EPERM` | retries after the state changes | `cannotRemoveLastOwner`, `autoCleaningDisabled` |
| `ABORTED` | a concurrent change of state got in the way | 409 | `EAGAIN` | retries the whole operation | `atmJobBatchWithdrawn` |
| `NOT_FOUND` | the resource doesn't exist | 404 | `ENOENT` | retries after the state changes | `notFound` |
| `ALREADY_EXISTS` | the resource that the client creates exists | 409 | `EEXIST` | doesn't retry | `relationAlreadyExists` |
| `UNAUTHENTICATED` | the proof of identity is missing, wrong, or expired | 401 | `EACCES` | retries with renewed credentials | `unauthorized` |
| `PERMISSION_DENIED` | the identity is known, and it lacks the right | 403 | `EACCES` | doesn't retry | `forbidden` |
| `RESOURCE_EXHAUSTED` | a quota or a limit is reached | 409 | `ENOSPC` | retries after the state changes | `limitReached`, `inviteTokenUsageLimitReached` |
| `UNAVAILABLE` | a service or a dependency is out of reach for a while, an internal wait that timed out included | 503 | `EAGAIN` | retries the same call, with a backoff | `serviceUnavailable`, `timeout` |
| `UNIMPLEMENTED` | the service doesn't support the operation, at all or for the storage backend, the space, or the file at hand | 501 | `ENOTSUP` | doesn't retry | `notImplemented`, `notSupportedForSymlinks`, `requiresImportedStorage` |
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
- **`RESOURCE_EXHAUSTED` is 409, not 429.** No error is about throttling. A
  full storage gives 507. `quotaExceeded` overrides the class's code with 507.
  `posix` gives 507 to `ENOSPC` and `EDQUOT`.
- **A timeout is `UNAVAILABLE`.** The waits that time out are the service's
  own, not a deadline that the caller set, so there's no `DEADLINE_EXCEEDED`.
- **POSIX `ECANCELED` is `ABORTED`, and there's no `CANCELLED`.**

An error with `http_code` or `errno` in its definition has that code in place of
its class's, and states why in `reason`.

## Argument types

<sub>source: `onedata-errors/generators/erlang/definitions.py#parse_type`,
`onedata-errors/generators/erlang/arg_types.py#ARG_TYPES`, `#resolve`</sub>

A type says what value an argument holds, its JSON form in `details`, and how
the description prints it. A definition writes it as its name, or, for a list
or an enum, as a map of one key, `List` or `Enum`, which holds the type's
parameter:

```yaml
args:
  - name: hostname
    type: Binary
  - name: clusterType
    type:
      Enum: [onezone, oneprovider]
  - name: servers
    type:
      List: DnsServer
```

Some types encode their value with a function of ctool, the library that the
Erlang services of Onedata share; the table gives the result, and the function
where its set of values is long.

| Type | Value | JSON | Printed |
|---|---|---|---|
| `AaiService` | a Onedata service | object: `type`, one of `oz_worker`, `oz_panel`, `op_worker`, `op_panel`, and `id` | `<type>:<id>` |
| `AaiSubject` | who makes a request | object: `type`, one of `nobody`, `user`, `group`, `oneprovider`, and `id`, `null` for `nobody`; the system's own subject is sent as `nobody` | `<type>:<id>` from the Erlang term: `nobody:undefined`, and `root:undefined` for the system's own subject |
| `AtmDataType` | an automation data type | string: `array`, `boolean`, `dataset`, `file`, `group`, `number`, `object`, `range`, `string`, or `timeSeriesMeasurement` | as in the JSON |
| `AtmStoreType` | an automation store type | string: `auditLog`, `list`, `range`, `singleValue`, `timeSeries`, or `treeForest` | as in the JSON |
| `AtmTaskArgumentValueBuilderType` | how an automation task's argument gets its value | string: `iteratedItem`, `const`, `object`, `storeCredentials`, or `singleValueStoreContent` | as in the JSON |
| `Atom` | a name whose meaning depends on the definition, such as an identity provider in `badIdpAccessToken` | string | as in the JSON |
| `Binary` | a string | string | as it is |
| `DnsServer` | a DNS server | string: an IPv4 address, or `system defaults` | as in the JSON |
| `{Enum: [<value>, …]}` | one of the values that the definition lists (at least one, none twice), each a lowercase letter followed by lowercase letters, digits, and underscores | string: the value | as in the JSON |
| `Errno` | a POSIX error code, one of [`errno`](#a-definition)'s names | string: the name in lowercase, such as `enoent` | as in the JSON |
| `GriEntityType` | the kind of an entity in Onedata's graph of resources | string, such as `space`, `user`, or `file`; the set is in [`gri:serialize_type/2`](https://github.com/onedata/ctool/blob/develop/src/graph_sync/gri.erl) | as in the JSON |
| `Integer` | an integer | number | in decimal |
| `InviteTokenType` | the kind of an invite token, or any kind | string: `any`, `userJoinGroup`, `groupJoinGroup`, `userJoinSpace`, `groupJoinSpace`, `supportSpace`, `harvesterJoinSpace`, `registerOneprovider`, `userJoinCluster`, `groupJoinCluster`, `userJoinHarvester`, `groupJoinHarvester`, `spaceJoinHarvester`, `userJoinAtmInventory`, or `groupJoinAtmInventory` | in snake case, such as `user_join_space` |
| `Json` | any JSON value | the value as it is | as compact JSON text |
| `{List: <type>}` | values of the type; the Erlang generator takes only a type that it prints as in the JSON or as it is: `AtmDataType`, `AtmStoreType`, `AtmTaskArgumentValueBuilderType`, `Atom`, `Binary`, `DnsServer`, `Errno`, `GriEntityType`, or an `Enum` | array of the type's JSON forms | the JSON forms, comma-separated |
| `MetricConfig` | the configuration of a time series metric | object: `resolution` in seconds, 0 for infinity; `retention`, a positive integer; `aggregator`, one of `sum`, `max`, `min`, `first`, `last`, `avg`; a decoder accepts only the resolutions 0, 1, 5, 60, 3600, 86400, 604800, 2592000, and 31536000 | `metric_config{resolution = 60, retention = 1440, aggregator = sum}` |
| `OnedataError` | another error | the other error's JSON, of the [same shape](#the-errors-json) | the other error's description |
| `ProviderSupportStage` | a Oneprovider's stage in supporting a space | string: `none`, `joining`, `active`, `remodelling`, `evictingReplicas`, `purgingStorages`, `purgingDatabase`, or `retired` | in snake case, such as `evicting_replicas` |
| `StorageSupportStage` | a storage's stage in supporting a space | string: `none`, `joining`, `active`, `resizing:<target size>`, `purging`, `retiring`, or `retired` | as an Erlang term, such as `{resizing,1073741824}` |
| `TokenType` | the type of a token | object with one key: `accessToken`, holding `{}` or `{"sessionId": …}`; `identityToken`, holding `{}`; or `inviteToken`, which holds `inviteType`, the target's ID under a key that depends on the type, and `parameters`; see [`token_type:to_json/1`](https://github.com/onedata/ctool/blob/develop/src/auth/token_type.erl) | such as `invite token for a user to join space "s1"` |
| `TscLayout` | the layout of a time series collection | object: the name of each time series, with the array of its metrics' names | `<series> -> [<metric>, …]`, comma-separated |
| `UnverifiedCaveat` | a caveat of a token that failed verification | object with `type`, one of `time`, `ip`, `asn`, `geo.country`, `geo.region`, `service`, `consumer`, `interface`, `api`, `data.readonly`, `data.path`, `data.objectid`, and the caveat's own fields, except the deprecated scope caveat, `{"scope": "identityToken"}`; see [`caveats:to_json/1`](https://github.com/onedata/ctool/blob/develop/src/auth/caveats.erl) | a sentence, such as `unverified time caveat: this token has expired at …` |

A service encodes a value of `Enum` or `Errno` only when the type lists it, and
a decoder reads any other value as an unrecognized error; see
[Decoding](#decoding). The errors with `x-erl-to_json` build their JSON in
Erlang code, which needn't follow their arguments' types; see [Errors partly
written in Erlang](#errors-partly-written-in-erlang).

## The description and the hint

<sub>source:
`onedata-errors/generators/erlang/error_module.py#_generate_description_tokens`,
`onedata-errors/generators/erlang/render.py#binary_literal`,
`onedata-errors/generators/erlang/templates/od_error.erl.template#format_description/2`</sub>

The description, in English and usually one sentence, is read by the developer
of a REST client and by an operator reading a log. `{name}` in it, where the
braces hold only letters, digits, and underscores, stands for the argument of
that name, printed as its [type](#argument-types) prints it; a null value
prints the argument's `print_if_null`, or `null` without one. Other braces,
such as `{}` or `{ x }`, are text. A description with placeholders ends with
exactly one full stop: the generated code trims the full stops at the
description's end and adds one, so a description that ends with a placeholder
needs none of its own.

A few descriptions refer to a macro of the Erlang code in place of an argument;
see [Errors partly written in Erlang](#errors-partly-written-in-erlang).

The hint is fixed text, with no placeholders: what the client can do about the
error, in one sentence, sometimes followed by a warning. It's in the JSON under
its own key, `hint`, next to the description. The GUI shows its own texts,
found by the `id`; for an `id` with no text of its own, the user sees only the
error's JSON, its description included.

The description, the hint, and `print_if_null` may hold any Unicode
characters, which reach the JSON as written.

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

The three errors with `x-erl-to_json` have these keys, with `details` of their
own; see [Errors partly written in Erlang](#errors-partly-written-in-erlang).

`ctx` has nine keys, each `null` when it's unknown:

| Key | Holds |
|---|---|
| `onedataErrorsRevision` | the commit of this repository that the service's code was generated from, its first eight characters |
| `module`, `line` | the place in the code that raised the error |
| `timestamp` | the time, in one of two forms: ISO 8601 text in UTC, to the millisecond, such as `2026-11-11T14:39:15.886Z`; or milliseconds since the Unix epoch as a number, in an error whose JSON was built only by services older than 26.0; see [Decoding](#decoding) |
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
    "timestamp": "2026-11-11T14:39:15.886Z",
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
`onedata-errors/generators/erlang/templates/od_error.erl.template#ctx_from_json/1`,
`onedata-errors/generators/erlang/args_code.py#decode_arg`</sub>

Services of different versions pass errors to one another, so an error may reach
a client through a service that decoded it, by its `id`, with that service's own
copy of the definitions:

- **An `id` that it doesn't know**, and any JSON that it can't decode, it
  keeps as an unrecognized error, class `UNKNOWN`: it passes the JSON on as it
  came, with a `description` added when there's none. Such JSON includes a
  value outside the set of a type, such as a stage or an `Enum` value that a
  newer service added, and a missing key of an argument that isn't
  `nullable`.
- **A key of `details` that it doesn't know**, it ignores.
- **A missing key of a `nullable` argument**, it reads as `null`.
- **A key of `ctx` that it doesn't know**, it keeps and passes on, from
  Oneprovider 21.02.9 and 25.0 onward; a missing `ctx`, it passes on with every
  key `null`.
- **A top-level key that it doesn't know**, it drops from an error that it
  recognizes, whose JSON it builds anew; an unrecognized error passes on as
  it came.

`service` and `timestamp` of `ctx` changed in 26.0, and a service reads them
by its version:

| In `ctx` | A service of 26.0 or newer | A service of 25.x |
|---|---|---|
| a `service` that it doesn't know | reads it as `null`, and passes it on as `null`; the error stays recognized | keeps the error as unrecognized |
| a `timestamp` as ISO 8601 text | reads it, and passes it on as text | passes it on as it came; the error stays recognized |
| a `timestamp` as an integer | reads it as milliseconds since the Unix epoch, and passes it on as text | passes it on as it came |
| a `timestamp` that it can't read | reads it as `null`, and passes it on as `null`; the error stays recognized | passes it on as it came |

## Stability

<sub>source: `onedata-errors/retired.yaml`,
`onedata-errors/tests/frozen_errors.yaml`,
`onedata-errors/tests/test_definitions.py#test_retired_ids_are_not_reused`,
`#test_frozen_errors_keep_their_id_and_details`,
`onepanel/src/services/modules/service_oneprovider.erl#update_version_info/1`,
`onepanel/src/modules/clusters.erl#fetch_remote_provider_info/2`,
`onepanel/src/services/modules/service_onepanel.erl#fetch_and_set_cookie/1`,
`#extend_cluster/1`</sub>

What a client can rely on between versions:

- **An `id` never changes, and neither does what the error means.** A removed
  error's `id` goes to `retired.yaml`, and never comes back: a service of an
  older version would decode it as the removed error.
- **The keys of `details` change only within limits.** An argument is added
  to an existing error only as `nullable`, so an error from an older service
  lacks it and a client reads the missing key as `null`. An argument is
  renamed or removed only when the older services have it `nullable`.
- **A value may be added to an `Enum` or to `Errno`.** A service reads an
  error with the new value as unrecognized when its definition of the
  argument has the `Enum` without that value, or, from 26.0 onward, when its
  `ERRNOS` lacks the new code. A value is removed or renamed only in a
  release that breaks compatibility with the older ones, or with a note in
  the release notes that says what a service of the other version does with
  the value: such a service reads an error with the value as unrecognized,
  whether the argument is `nullable` or not.
- **When a change of an argument's type gives the argument other values in
  the JSON, it is made only in a release that breaks compatibility, or with a
  note in the release notes that says what a service of the other version
  does with the new values.** A service of the other version reads such a
  value as unrecognized, or as another value. 26.0 changed the types of
  entities in the details of `relationDoesNotExist` (`childType`,
  `parentType`) and `cannotRemoveLastOwner` (`entityType`) to
  `GriEntityType`, whose values look like `"space"` where 25.x sent
  `"od_space"`, while Onezone 26.0 still serves Oneproviders of 25.x. Such a
  Oneprovider reads `"space"` as another value, and when it passes
  `relationDoesNotExist` on, it throws `badGRI` instead.
- **A `frozen` error keeps its `id` and the keys of its details for good.**
  Oneproviders older than 26.0 match these errors in their code, by the `id`
  and the keys; `tests/frozen_errors.yaml` lists these errors.
- **The HTTP status code, the errno, the description, and the hint may
  change between versions.** Each service computes them from its own copy of
  the definitions. The exception is an HTTP status code that another service
  reads. Every version of Onepanel finds out from the 400 of
  `badValueIdNotFound` that Onezone lacks a GUI version. So
  `badValueIdNotFound` keeps 400, although it's `NOT_FOUND`. Onepanel also
  reads the 404 and the 403 of Onezone's response about a Oneprovider, and the
  401 and the 403 that one Onepanel gets from another when a host joins a
  cluster.

## Errors partly written in Erlang

<sub>source:
`onedata-errors/generators/erlang/definitions.py#_load_error_definition`</sub>

The keys that start with `x-erl-`, an `http_code` that holds Erlang code, and
`deprecated` are read only by the Erlang generator. A definition with one of
them isn't described by its YAML alone: part of the error is in Erlang code.

| Key | For a reader of the YAML | The errors with it |
|---|---|---|
| `x-erl-to_json` | the JSON is built by Erlang code, with the `details` in the table below; the `description` may then be `null`, and the error has no `hint` | `badData`, `relationAlreadyExists` (these two with a `null` description), `forbiddenForCurrentArchiveState` |
| `x-erl-from_json` | the JSON is decoded by Erlang code | `badData`, `forbiddenForCurrentArchiveState` |
| `http_code` as Erlang code | the HTTP status code depends on an argument, as described below; the error has no class | `posix`, `errorOnNodes` |
| `x-erl-to_errno` | the errno depends on an argument, next to an `http_code` in Erlang | `posix` |
| `x-erl-headers` | the description refers to a macro of the Erlang code by an alias, in place of an argument | `badValueFullName`, `badValueName`, `badValuePassword`, `badValueUsername` |
| `deprecated` | the JSON holds only `id` and `description`; the Erlang generator skips the definition, and the services' code for it is written by hand | `alreadyExists`, `notFound`, `notSupported`, `timeout` |

The three errors with `x-erl-to_json` have `id`, `ctx`, and `description` like
the others, and these `details`:

| Error | `details` |
|---|---|
| `badData` | `key`, a string, and either `specificError`, another error's JSON, or `hint`, a string or `null`, in place of its declared argument `specificErrorOrHint` |
| `relationAlreadyExists` | `childType` and `parentType`, as `GriEntityType` strings; `childId` and `parentId` |
| `forbiddenForCurrentArchiveState` | `currentState` and `allowedStates`, each a string that holds the value's JSON text |

<!-- FLAG: VFS-12637 changes this: the four errors are generated like the others, and `deprecated` goes -->

`posix` carries the errno as its argument `errno`, of the type `Errno`, and its
HTTP status code comes from the errno:

| errno | Class | HTTP |
|---|---|---|
| `ENOENT`, `ENODATA` | `NOT_FOUND` | 404 |
| `EACCES`, `EPERM`, `EROFS` | `PERMISSION_DENIED` | 403 |
| `EEXIST` | `ALREADY_EXISTS` | 409 |
| `ENOTEMPTY`, `EBUSY`, `EINPROGRESS`, `ENOTDIR`, `EISDIR`, `ELOOP` | `FAILED_PRECONDITION` | 409 |
| `EMLINK` | `RESOURCE_EXHAUSTED` | 409 |
| `ECANCELED` | `ABORTED` | 409 |
| `ENOTSUP`, `EOPNOTSUPP`, `ENOSYS` | `UNIMPLEMENTED` | 501 |
| `ENOSPC`, `EDQUOT` | `RESOURCE_EXHAUSTED` | 507 |
| `EAGAIN`, `EWOULDBLOCK`, `ETIMEDOUT`, the network codes (`ENETUNREACH`, `ENETDOWN`, `EHOSTUNREACH`, `ECONNREFUSED`, `ECONNRESET`, `ENOTCONN`, `EHOSTDOWN`, `ENONET`, `ESHUTDOWN`, `ECOMM`), `EKEYEXPIRED`, the codes of a server's exhausted resources (`ENOMEM`, `EMFILE`, `ENFILE`, `ENOBUFS`), `ENXIO` | `UNAVAILABLE` | 503 |
| `EIO`, `EREMOTEIO`, `EUCLEAN`, `EHWPOISON`, `ESTALE`, `ENOKEY`, `EKEYREVOKED`, `EKEYREJECTED`, `ENOMEDIUM`, `EMEDIUMTYPE`, `EBADF` | `INTERNAL` | 500 |
| any other, such as `EINVAL` or `ENAMETOOLONG` | `INVALID_ARGUMENT` | 400 |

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
