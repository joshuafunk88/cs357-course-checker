# README stranger test

Goal: someone who did not write the project follows the README on their own
machine and gets the demo running. Classmates are not named here.

## Attempt 1 (Dec 11, 2026): partial, not README-only
- The classmate ran a command block written by the team (not the README).
- The block used `requirements.txt` where the README says `requirements-dev.txt`
  for tests. Our mistake, not the README's.
- Result: demo ran (`run-20261211-152715: 7 findings`, 0 fallbacks, 0 invalid,
  11 mock model calls); `pytest` was not installed, so the test run failed.
- Fixed: README now says 28 tests (was 13); real clone URL replaces
  `<repo-url>`; model digest row shows the pinned value (it said "fill this in").

## Attempt 2 (Dec 12, 2026): failed on an older machine
- Older laptop, Ubuntu with Python 3.8, no `git`, no `python3-venv` or `pip`.
- Every command failed in turn: clone, venv, pip, demo, tests. Later errors
  followed from the first two.
- The README listed only "Python 3.13", so nothing warned them.
- Fixed (commit 9a72409): Requirements line now lists `git`, Python 3.13 with
  `venv` and `pip`, says older Python is untested, and gives the Ubuntu
  install command.

## Attempt 3: [pending]
- Fresh clone, README only, machine with a current Python.
- Record: date, OS, `python3 --version`, demo output, `28 passed`, anything
  they had to guess.

## Still open
- The README's Docker line points to an image that has not been published.
