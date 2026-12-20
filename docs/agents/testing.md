# Testing

## Run

From the repo root (Python 3.8, pinned lock, no dev image):

```sh
docker run --rm -v "$PWD":/ws -w /ws python:3.8-slim bash -lc 'pip install -q -r requirements-lock.txt pytest && pip install -q --no-deps -e . && pytest tests'
```

One test: append `-k tph_1000` to the `pytest tests` part. The command exits
non-zero when a test fails. CI runs the same command.

## Test IDs

Every test carries an ID `TPH-<tier><nnn>`, in its docstring and, lower-case
with an underscore, in its function name (`test_tph_1000_...`), so `-k` selects
it.

| Tier | Meaning |
|---|---|
| 1 | Unit: pure Python, runs in the command above in seconds |

| ID | Test |
|---|---|
| TPH-1000 | `tests/test_import.py`: the package imports under the lock |
| TPH-1010 | `tests/test_iqp_handler.py`: `iqp_handler` without a callback equals upstream's 7 arrays on the oval (`tests/fixtures/iqp_oval_0.78.npz`, written once with PyPI 0.78 by `make_iqp_oval.py` beside it; `iqp_handler` is unchanged through 0.80) |
| TPH-1020 | same: the callback sees iter 1..k, scaled alpha, the breaking iteration, copied arrays |
| TPH-1030 | same: a callback that zeroes its arrays cannot change the result |

`tests/` has no `__init__.py`: `setup.py` uses `find_packages()`, which would
otherwise ship `tests` as a package.
