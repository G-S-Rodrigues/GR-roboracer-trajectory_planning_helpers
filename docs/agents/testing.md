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

`tests/` has no `__init__.py`: `setup.py` uses `find_packages()`, which would
otherwise ship `tests` as a package.
