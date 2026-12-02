---
audience: maintainer
source_modules:
  - ctool/scripts/generate_errors.sh
  - ctool/test/errors_tests.erl
source_commits:
  ctool: ebf6aefb
---

# Taking a change to ctool

This is the team's step: a contributor from outside the team stops at the pull
request, and the team prepares the matching bump in ctool and merges the two
pull requests together.

ctool keeps this repository as its `onedata_errors` submodule, tracks the
generated files in git, and regenerates them in its build when the
submodule's commit differs from the one it last generated from; see
[The way to ctool](../internals/erlang-generator.md#the-way-to-ctool). So a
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

A service gets the change when it moves its ctool ref.
