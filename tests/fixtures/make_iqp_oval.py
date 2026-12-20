"""Generate iqp_oval_0.78.npz: the TUM oval's IQP inputs and PyPI 0.78's outputs.

Run ONCE, against the PyPI ``trajectory-planning-helpers==0.78`` package (not
this checkout), in python:3.8-slim with the pinned lock, at one BLAS thread and OpenBLAS's
Prescott kernel (its results depend on the thread count and on the kernel it
picks for the CPU, so alpha's last digit would otherwise depend on the host),
from the repo root:

    docker run --rm -e OPENBLAS_NUM_THREADS=1 -e OMP_NUM_THREADS=1 \
      -e MKL_NUM_THREADS=1 -e OPENBLAS_CORETYPE=Prescott \
      -v "$PWD":/ws -w /tmp python:3.8-slim bash -lc \
      'pip install -q -r /ws/requirements-lock.txt && \
       pip install -q --no-deps trajectory-planning-helpers==0.78 && \
       python /ws/tests/fixtures/make_iqp_oval.py /ws/tests/fixtures/iqp_oval_0.78.npz'

The oval and the TUM settings are copied from the TUM fork
(GR-roboracer-global_racetrajectory_optimization tests/fixtures/make_oval.py:
oval_centerline, write_oval_track's half width 1.5, INI_F1TENTH_GYM_LIMITS),
and the preparation follows its prep_track.py and trajectory_optimizer.py's
mincurv_iqp call. Nothing is imported across repos.
"""

import sys

import numpy as np
import trajectory_planning_helpers as tph

# INI_F1TENTH_GYM_LIMITS
K_REG, S_REG = 3, 1
STEPSIZE_PREP, STEPSIZE_REG = 0.05, 0.2
CURVLIM = 1.348436777
WIDTH_OPT = 0.8
ITERS_MIN, CURV_ERROR_ALLOWED = 5, 0.1
HALF_WIDTH = 1.5

RETURNS = ("alpha", "reftrack", "normvectors", "spline_len", "psi", "kappa", "dkappa")


def oval_centerline(straight=8.0, radius=3.0, spacing=0.25):
    """A stadium centerline, counter-clockwise, open (last != first)."""
    perim = 2 * straight + 2 * np.pi * radius
    n = int(round(perim / spacing))
    s = np.arange(n) * (perim / n)
    seg = [straight, np.pi * radius, straight, np.pi * radius]
    edges = np.cumsum([0.0] + seg)
    xy = np.empty((n, 2))
    for i, si in enumerate(s):
        k = int(np.searchsorted(edges, si, side="right") - 1)
        u = si - edges[k]
        if k == 0:
            xy[i] = (u, 0.0)
        elif k == 1:
            a = -np.pi / 2 + u / radius
            xy[i] = (straight + radius * np.cos(a), radius + radius * np.sin(a))
        elif k == 2:
            xy[i] = (straight - u, 2 * radius)
        else:
            a = np.pi / 2 + u / radius
            xy[i] = (radius * np.cos(a), radius + radius * np.sin(a))
    return xy


def prepared_inputs():
    """prep_track.py: spline approximation, then splines on the closed line."""
    xy = oval_centerline()
    w = np.full(len(xy), HALF_WIDTH)
    reftrack_imp = np.column_stack([xy, w, w])
    reftrack = tph.spline_approximation.spline_approximation(
        track=reftrack_imp, k_reg=K_REG, s_reg=S_REG,
        stepsize_prep=STEPSIZE_PREP, stepsize_reg=STEPSIZE_REG, debug=False)
    closed = np.vstack((reftrack[:, :2], reftrack[0, :2]))
    _, _, A, normvectors = tph.calc_splines.calc_splines(path=closed)
    return reftrack, normvectors, A


def run_iqp(reftrack, normvectors, A, **kwargs):
    """trajectory_optimizer.py's mincurv_iqp call (copies: iqp_handler mutates reftrack)."""
    return tph.iqp_handler.iqp_handler(
        reftrack=reftrack.copy(), normvectors=normvectors.copy(), A=A.copy(),
        spline_len=np.zeros(reftrack.shape), psi=np.zeros(reftrack.shape),
        kappa=np.zeros(reftrack.shape), dkappa=np.zeros(reftrack.shape),
        kappa_bound=CURVLIM, w_veh=WIDTH_OPT, print_debug=False, plot_debug=False,
        stepsize_interp=STEPSIZE_REG, iters_min=ITERS_MIN,
        curv_error_allowed=CURV_ERROR_ALLOWED, **kwargs)


def main(out_path):
    print("tph from", tph.__file__, file=sys.stderr)
    reftrack, normvectors, A = prepared_inputs()
    out = run_iqp(reftrack, normvectors, A)
    np.savez_compressed(
        out_path, in_reftrack=reftrack, in_normvectors=normvectors, in_A=A,
        **{"out_" + name: val for name, val in zip(RETURNS, out)})


if __name__ == "__main__":
    main(sys.argv[1])
