# GR-roboracer-trajectory_planning_helpers

GR-roboracer's fork of TUMFTM/trajectory_planning_helpers (tph). `gr-main`
tracks upstream `master` at 0.80 (`aa950f6`); the fork's version is `0.80+gr2`.
It exists to add small, opt-in hooks to tph for GR-roboracer's
raceline tooling (first: an `iqp_handler` per-iteration callback, issue
G-S-Rodrigues/GR-roboracer#114). Consumers: the TUM fork
(GR-roboracer-global_racetrajectory_optimization) and GR-roboracer `raceline/`.

## The one trap

Min-curvature results must stay byte-identical to upstream when a new hook is
not used. Never reformat, re-lint or re-wrap upstream files: change only the
lines a feature needs, add every new parameter as a trailing keyword whose
default reproduces upstream behaviour, and prove it with a test against stored
upstream outputs (TPH-1010's fixture comes from PyPI 0.78; `iqp_handler.py` is
unchanged through 0.80).

The one owner-approved exception is a bug fix, on by default: `calc_vel_profile`'s
closed solver keeps the first lap of its doubled backward pass, so the lap's end
brakes for its start. Output changes only where a braking zone crosses the start;
TPH-1050 proves a lap starting mid-straight is byte-identical to upstream 0.80.

## Branches and PRs

- `gr-main` is the owner's main branch and the fork's GitHub default. Work lands
  on it only through PRs the owner merges; never push to it directly.
- Never open, propose or draft a PR, issue or comment against upstream
  TUMFTM/trajectory_planning_helpers. PRs target
  G-S-Rodrigues/GR-roboracer-trajectory_planning_helpers `gr-main`. The gh
  default repo is the fork; pass
  `--repo G-S-Rodrigues/GR-roboracer-trajectory_planning_helpers --base gr-main`
  explicitly anyway.

## Tests

Python 3.8 with the pinned lock; there is no dev image. From the repo root:

```sh
docker run --rm -e OPENBLAS_NUM_THREADS=1 -e OMP_NUM_THREADS=1 -e MKL_NUM_THREADS=1 -e OPENBLAS_CORETYPE=Prescott -v "$PWD":/ws -w /ws python:3.8-slim bash -lc 'pip install -q -r requirements-lock.txt pytest && pip install -q --no-deps -e . && pytest tests'
```

CI (`.github/workflows/ci.yaml`) runs the same command. Keep the OpenBLAS
pins (`*_NUM_THREADS=1`, `OPENBLAS_CORETYPE=Prescott`): byte-identity holds
only at one thread on one kernel, and TPH-1010..1030 fail without them. Test IDs and
conventions: `docs/agents/testing.md`.

`requirements-lock.txt` is the numpy/scipy/quadprog subset of the TUM fork's
`docker/requirements-lock.txt`. Its quadprog 0.1.12 satisfies `setup.py`'s
`quadprog~=0.1.11`; the package installs with `--no-deps` so the lock alone
(no matplotlib, no unpinned upgrades) defines the environment.
Do not change a pin without saying so in the PR.
