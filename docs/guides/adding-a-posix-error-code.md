---
audience: maintainer
source_modules:
  - onedata-errors/generators/erlang/constants.py
  - onedata-errors/definitions/posix/posix.yaml
  - ctool/test/errors_tests.erl
  - op-worker/c_src/helpers/helpers_nif.cc
  - clproto/proto/common_messages.proto
  - helpers/src/messages/status.cc
source_commits:
  onedata-errors: 84b6edf
  ctool: ebf6aefb
  op-worker: 6fc98fdee3
  clproto: cc449f4488
  helpers: 9816dbae6f
---

# Adding a POSIX error code

A code is added only when Linux adds an error number: `ERRNOS` in
`generators/erlang/constants.py` already names every one; see the
[reference](../reference.md#a-definition). `ERRNOS` is the single source of
what the generated Erlang code knows about the codes: the macros of `errno.hrl`
(plus the aliases of `ERRNO_ALIASES`, such as `?ENOATTR` for `?ENODATA`, as
macros only), the type `od_error:errno()`, `errors:is_posix_code/1`, and
`errors:posix_codes/0`. The generator also validates the `errno` field of a
definition against it.

An argument of the type `Errno`, such as `posix`'s, encodes and decodes only
the codes that `errors:is_posix_code/1` accepts. So a service of 26.0 or newer
whose `ERRNOS` lacks a new code reads a `posix` error with it as unrecognized;
see the reference's [Stability](../reference.md#stability).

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
- [ ] `ERRNOS`, which `errors:is_posix_code/1` is generated from, and the
      code's HTTP status code in `definitions/posix/posix.yaml`, described in
      the reference's [table for
      `posix`](../reference.md#errors-partly-written-in-erlang). The file
      gives 400 to a code that it doesn't name, so add a clause when another
      status fits the code better. A new code changes the expected
      `errno.hrl`, `errors.erl`, and `od_error.erl` of the golden test: write
      them anew with `uv run pytest tests/test_golden.py --update-golden`.
      The change then goes to ctool, with a row for
      the code in `posix_http_code_test_/0` in `ctool/test/errors_tests.erl`;
      see [Taking a change to ctool](taking-a-change-to-ctool.md).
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
