# CI history: one red run, one green run

Publish-gate evidence, Dec 10, 2026. The red run was deliberate: we broke one
line on a branch to show CI catches a regression, then restored it.

| Run | Branch | Result | What it shows |
|---|---|---|---|
| 48691586381 | ci-red-demo | FAILED | Personnel check removed from `safe_title`; the new test `test_personnel_word_in_main_title_is_withheld` failed |
| 48691761604 | ci-red-demo | passed | Check restored; 28 tests pass |
| 48691993551 | main | passed | Branch merged by fast-forward (commit 8a0fd65) |

## What we found
Removing the personnel check did not fail any of the original 26 tests, so that
line had no direct test. We wrote `tests/test_sanitize_personnel.py` (2 tests),
confirmed it failed on the broken code, and merged it. The suite is now 28 tests.

## Honest limits
- The red run was staged, not an accident; it shows the test catches this
  regression, not that CI caught an unplanned one.
- The earlier five runs on main were all green.
