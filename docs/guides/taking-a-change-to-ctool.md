---
audience: maintainer
source_modules:
  - ctool/Makefile
  - ctool/rebar.config
  - ctool/scripts/generate_errors.sh
  - ctool/test/errors_tests.erl
source_commits:
  ctool: ebf6aefb
---

# Taking a change to ctool

From a pull request in this repository to the matching commit of ctool: the bump
of the `onedata_errors` submodule with the regenerated files, the code of ctool
that they need, and the tests.

## When to use this

A change to this repository reaches the services only through ctool: a bump of
ctool's `onedata_errors` submodule takes it there. The two pull requests merge
together.

## Prerequisites

- A branch of ctool from `develop`, for the bump, with its submodules:
  `make submodules` in ctool's root checks them out. Without them,
  `onedata_errors` is empty; `./make.py` links nowhere.
- How ctool takes the generated files: [The way to
  ctool](../internals/erlang-generator.md#the-way-to-ctool).

## 1. Move the submodule

In ctool, move the `onedata_errors` submodule to the head commit of the
change's pull request, `COMMIT`, once it's pushed: the merge keeps that commit
on `develop`, as the merge commit's second parent. Then stage the submodule:

```bash
git -C onedata_errors fetch
git -C onedata_errors checkout COMMIT
git add onedata_errors
```

The build first checks the submodule out at the commit that ctool records. So
the build undoes a bump that isn't staged. `git status` shows `onedata_errors`
among the changes to be committed.

`git -C onedata_errors status --short` prints nothing. The build generates the
files from the submodule's working tree and records its commit as their source.
So an uncommitted edit there would reach ctool under the commit's name.

## 2. Build ctool

Build ctool with `./make.py` in its root: it runs `make` in the builder image.
The build regenerates the files with the image's `python3`, copies them over the
tracked ones, and then compiles ctool. It prints "Errors generated
successfully". `git status` shows the regenerated files: a new error's module
among the untracked ones, a removed error's as deleted.

The compiler then stops on some of the code of ctool that the change breaks;
step 3 lists all of it.

The build generates only when the submodule's commit differs from the one in
`.errors_generated_from`, in ctool's root. To generate again at the same commit,
delete that file.

## 3. Change the code of ctool

Some changes need the code of ctool too, in the bump's commit or in a commit
before it on the same branch:

- **A new HTTP status code** needs its macro in `include/http/codes.hrl`; see
  CONTRIBUTING's [Overriding the HTTP status code or
  errno](../../CONTRIBUTING.md#overriding-the-http-status-code-or-errno).
- **A removed error, or an error whose arguments change,** changes its macro. So
  the macro's uses in ctool's `include/`, `src/`, and `test/` change with it.
- **A function that the generated code calls** has to exist in ctool. The
  compiler doesn't check a call to another module. So the build passes without
  it.
- **A deprecated error,** `notFound`, `alreadyExists`, `notSupported`, or
  `timeout`, isn't generated: ctool keeps its module by hand in
  `src/errors/deprecated_types/`. A change to the error is made there.

Find the uses of a changed macro by a search, not by the compiler. An error has
two macros of one name. One matches the error. The other creates it, with the
context as its first argument. After an argument is added or removed, an old use
may match the other macro and compile, with its arguments shifted. The build
doesn't compile `test/`: the uses there fail in step 4.

Build ctool again with `./make.py`: the build passes.

## 4. Update the tests of the errors

Update `test/errors_tests.erl`:

- For a new error, add its test case to `testcases/0`: the suite fails on an
  error that it doesn't test.
- For an error whose HTTP status code or errno changes, change its row in
  `http_code_and_errno_test_/0`, or add one if it has none.
- For a POSIX error code whose HTTP status code changes, change its row in
  `posix_http_code_test_/0`, or add one if it has none.
- For a new HTTP status code above 507, raise the bound in
  `http_code_test_/0`.

Run them with `./make.py eunit SUITES=errors_tests`: the suite passes.

## 5. Commit the bump

Commit the bump together with the regenerated files (the new and the deleted
ones included), the code of step 3, and the tests; the [Checklist](#checklist)
lists them. Open a pull request against `develop`. A service gets the change
when it moves its ctool ref.

## Checklist

The places in ctool that a bump touches.

### `ctool`

- [ ] `onedata_errors` at the head commit of the change's pull request,
      staged, with nothing uncommitted in it
- [ ] the regenerated files in `include/` and `src/errors/`, new and
      deleted modules included
- [ ] for a new HTTP status code, its macro in `include/http/codes.hrl`
- [ ] for a removed error, or an error whose arguments change, the uses of its
      macro in `include/`, `src/`, and `test/`, updated
- [ ] the functions that the generated code calls and ctool lacks
- [ ] for a change to a deprecated error, its module in
      `src/errors/deprecated_types/`, changed
- [ ] the rows of `test/errors_tests.erl` that step 4 names, updated
