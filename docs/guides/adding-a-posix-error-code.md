---
audience: maintainer
source_modules:
  - onedata-errors/generators/erlang/constants.py
  - onedata-errors/definitions/posix/posix.yaml
  - ctool/test/errors_tests.erl
  - clproto/proto/common_messages.proto
  - helpers/src/messages/status.cc
  - helpers/test/unit/status_test.cc
  - op-worker/c_src/helpers/helpers_nif.cc
  - op-worker/rebar.config
  - op-worker/test/fslogic_errors_test.erl
source_commits:
  onedata-errors: 84b6edf
  ctool: ebf6aefb
  op-worker: 9ad4de41f5
  clproto: 57546dbf40
  helpers: 59e9b6d23f
---

# Adding a POSIX error code

From a new Linux error number to a code that every place on its way from a
storage helper to Oneclient knows: `errors:is_posix_code/1`, the `Status.Code`
enum, helpers' translation, and the NIF of op-worker.

## When to use this

A code is added only when Linux adds an error number: `ERRNOS` in
`generators/erlang/constants.py` names every one up to the last that the
[reference](../reference.md#a-definition) names.

An argument of the type `Errno`, such as `posix`'s, encodes and decodes only
the codes that `errors:is_posix_code/1` accepts. So a service of 26.0 or newer
whose `ERRNOS` lacks a new code reads a `posix` error with it as unrecognized;
see the reference's [Stability](../reference.md#stability).

## 1. Add the code to this repository

- Add the code to `ERRNOS` in `generators/erlang/constants.py`, the source of
  `errors:is_posix_code/1`. In the reference's
  [A definition](../reference.md#a-definition), update the sentence on
  `ERRNOS` that names the last code.
- `definitions/posix/posix.yaml` gives 400 to a code that it doesn't name.
  When another HTTP status code fits the new code better, add a clause for it
  there, and the code to the reference's [table for
  `posix`](../reference.md#errors-partly-written-in-erlang).
- Write the golden test's expected files anew: a new code changes
  `errno.hrl`, `errors.erl`, and `od_error.erl`.

```bash
uv run pytest tests/test_golden.py --update-golden
make check
```

`make check` passes. The diff of `tests/golden/expected/` shows the code in
those three files. Commit, and [submit the
change](../../CONTRIBUTING.md#submitting-a-change).

## 2. Take the change to ctool

Move ctool's `onedata_errors` submodule to the change, as [Taking a change to
ctool](taking-a-change-to-ctool.md) says. For a code that `posix.yaml` gives a
clause, add a row to `posix_http_code_test_/0` in `ctool/test/errors_tests.erl`.
ctool's `errors_tests` suite passes.

## 3. Add the code to `Status.Code` in clproto

Add a value for the code to the `Status.Code` enum in
`clproto/proto/common_messages.proto`: the code's name in lowercase, with a
number that no other value and no `reserved` line of the enum takes.

> [!WARNING]
> A Oneclient that doesn't know a value of `Status.Code` **waits until its
> timeout**. The field is `required`. So such a Oneclient drops the whole
> message that holds the value.

clproto doesn't test the enum itself: op-worker's test in step 5 compares it
with `errors:posix_codes/0`.

## 4. Translate the code in helpers

`helpers/src/messages/status.cc#GetTranslation` maps a value of the enum to a
`std::errc` on the client's side. Map the new value to its `std::errc` there. A
code that `std::errc` doesn't name maps to `static_cast<std::errc>(<CODE>)`, as
`ehwpoison` does. The `<CODE>` macro, and the NIF's in step 5, come from the
builder image's system headers: a code that they lack doesn't compile. Move
helpers' `clproto` submodule to the commit of step 3.

helpers' unit test `test/unit/status_test.cc` checks that every value of the
enum has a translation: it passes.

## 5. Name the code in op-worker, and move its pins

Add the code's name to `op-worker/c_src/helpers/helpers_nif.cc#error_to_atom`.
This function names the error that a storage helper raises. It holds one name
per number, the one that the error definitions use: `eagain` and `enotsup`, not
`ewouldblock` and `eopnotsupp`. A number that it doesn't find reaches op-worker
as an atom made of the error's message text. That atom isn't a POSIX code. So
op-worker answers Oneclient with `EAGAIN`. To Oneclient's request for a storage
test file, op-worker gives no answer. Oneclient then waits until its timeout. No
test checks that the NIF holds every code.

Move op-worker's `ctool`, `clproto`, and `helpers` in `rebar.config` and
`rebar.lock` to the commits of steps 2 to 4. Without the bump of `ctool`,
op-worker's `errors:is_posix_code/1` refuses the code. So op-worker answers
Oneclient with `EAGAIN`.

Run `./make.py eunit SUITES=fslogic_errors_test`: its
`status_enum_holds_every_posix_code_test/0` compares the enum with
`errors:posix_codes/0`, and passes.

## 6. Move Oneclient's helpers

Move Oneclient's `helpers` submodule to the commit of step 4: Oneclient then
translates the new value.

## Checklist

The places that a new code reaches, in the order of the steps.

### `onedata-errors`

- [ ] the code in `ERRNOS`
- [ ] the reference's sentence on `ERRNOS`, naming the new code as the last
- [ ] for an HTTP status code other than 400, a clause in
      `definitions/posix/posix.yaml` and a row in the reference's table for
      `posix`
- [ ] `tests/golden/expected/`, written anew

### `ctool`

- [ ] the bump of the `onedata_errors` submodule
- [ ] for a code with a clause in `posix.yaml`, a row in
      `posix_http_code_test_/0`

### `clproto`

- [ ] a value of `Status.Code` for the code

### `helpers`

- [ ] the value's translation in `GetTranslation`
- [ ] the `clproto` submodule at the commit with the value

### `op-worker`

- [ ] the code's name in the NIF's `error_to_atom`
- [ ] `ctool`, `clproto`, and `helpers` in `rebar.config` and `rebar.lock`, at
      the commits of steps 2 to 4

### `oneclient`

- [ ] the `helpers` submodule at the commit with the translation

## Other components

Other components translate the codes for their users. None of them needs every
code. So a new code needs no change there: a code that a component lacks gets
the answer in the last column.

| Component | Where it translates the codes | For a code that it lacks |
|---|---|---|
| OneS3 | `oneclient/s3/s3Exception.cc#S3Exception::raiseFromSystemError` | answers `InternalServerError` |
| OnedataRESTFS | `onedatarestfs/fs/onedatarestfs/errors.py#POSIX_TO_PYFS_ERROR_MAP`, read only for a `posix` error with HTTP 400 | gives `FSError` |
| the GUI | `onedata-gui-common/app/locales/en/onedata-gui-common/errors/backend-errors.js` | shows the error's JSON instead of a text |

<!-- FLAG: VFS-14003 changes this: onedatarestfs's branch `feature/VFS-14003-fix-mode-and-posix-permissions-api-use` (`06555a1`) reads the map for a `posix` error of any HTTP code. -->
