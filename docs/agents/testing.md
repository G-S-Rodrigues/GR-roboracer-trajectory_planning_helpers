# Testing

## Run

From the repo root (Python 3.8, pinned lock, no dev image):

```sh
docker run --rm -e OPENBLAS_NUM_THREADS=1 -e OMP_NUM_THREADS=1 -e MKL_NUM_THREADS=1 -e OPENBLAS_CORETYPE=Prescott -v "$PWD":/ws -w /ws python:3.8-slim bash -lc 'pip install -q -r requirements-lock.txt pytest && pip install -q --no-deps -e . && pytest tests'
```

The four OpenBLAS pins are required: OpenBLAS's results depend on its thread
count and on the kernel it picks for the CPU (0.3.7, in the lock's numpy, falls
back to Prescott on CPUs it does not know, e.g. an i7-12700H, and picks Haswell
on CI's runner), so TPH-1010..1030's byte-for-byte comparison would otherwise
depend on the host. The fixture was written under the same pins; Prescott's
SSE3 kernels run on any x86-64. The pins must be set before numpy imports, so
`tests/test_iqp_handler.py` cannot set them itself; it fails every test in the
module with a message naming the missing pins instead.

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
| TPH-1040 | `tests/test_calc_vel_profile.py`: a closed lap starting at a corner brakes for it at the lap's end within the limit, and the profile does not depend on where the lap starts (ggv and loc_gg) |
| TPH-1050 | same: a closed lap starting mid-straight equals upstream 0.80 byte for byte (`tests/fixtures/vel_profile_0.80.npz`, written once by `make_vel_profile.py` beside it, before the fix) |

`tests/` has no `__init__.py`: `setup.py` uses `find_packages()`, which would
otherwise ship `tests` as a package.
