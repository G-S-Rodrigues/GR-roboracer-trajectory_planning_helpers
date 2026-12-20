"""TPH-1010..1030: iqp_handler's per-iteration callback.

The fixture (tests/fixtures/iqp_oval_0.78.npz) holds the TUM oval's IQP inputs
and the 7 returns of PyPI trajectory-planning-helpers 0.78 on them, written
once by tests/fixtures/make_iqp_oval.py. iqp_handler.py is unchanged from 0.78
through upstream 0.80 (gr-main's base), so the fixture is upstream's output.
"""

import os
import re
import sys

import numpy as np
import pytest

import trajectory_planning_helpers as tph

_FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
sys.path.insert(0, _FIXTURES)
import make_iqp_oval as oval  # noqa: E402

sys.path.remove(_FIXTURES)


_BLAS_PINS = {
    "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
    "OPENBLAS_CORETYPE": "Prescott",
}


@pytest.fixture(scope="module", autouse=True)
def pinned_blas():
    """Byte-identity holds only at one BLAS thread on the Prescott kernel (the fixture was written so).

    OpenBLAS's results depend on its thread count and on the kernel it picks
    for the CPU (0.3.7, in the lock's numpy, falls back to Prescott on CPUs it
    does not know and picks Haswell on CI's runner), so alpha's last digit
    depends on the host. The variables must be set before numpy is imported,
    i.e. outside the test process: fail loudly instead of comparing.
    """
    wrong = ["%s (want %s, got %r)" % (k, v, os.environ.get(k))
             for k, v in _BLAS_PINS.items() if os.environ.get(k) != v]
    if wrong:
        pytest.fail(
            "TPH-1010..1030 compare against tests/fixtures/iqp_oval_0.78.npz byte for byte, "
            "which holds only with OpenBLAS pinned; not pinned: " + ", ".join(wrong) + ". "
            "Run with `docker run -e OPENBLAS_NUM_THREADS=1 -e OMP_NUM_THREADS=1 "
            "-e MKL_NUM_THREADS=1 -e OPENBLAS_CORETYPE=Prescott ...` (docs/agents/testing.md).",
            pytrace=False)


@pytest.fixture(scope="module")
def stored():
    with np.load(os.path.join(_FIXTURES, "iqp_oval_0.78.npz")) as data:
        return {key: data[key] for key in data.files}


def _run(stored, **kwargs):
    return oval.run_iqp(stored["in_reftrack"], stored["in_normvectors"], stored["in_A"], **kwargs)


def _assert_equals_078(stored, result):
    assert len(result) == len(oval.RETURNS) == 7
    for name, value in zip(oval.RETURNS, result):
        assert np.array_equal(value, stored["out_" + name]), name


def test_tph_1010_no_callback_equals_pypi_078(stored):
    """TPH-1010: iqp_handler without a callback equals upstream's 7 arrays on the oval (PyPI 0.78 fixture; unchanged through 0.80)."""
    _assert_equals_078(stored, _run(stored))


def test_tph_1020_callback_sees_every_iteration(stored, capsys):
    """TPH-1020: one call per QP, iter 1..k, scaled alpha, final iteration included, copied arrays."""
    calls = []

    def record(iter_cur, reftrack, normvectors, alpha, curv_error_max):
        calls.append((iter_cur, reftrack, normvectors, alpha, curv_error_max))

    reftrack_in = stored["in_reftrack"].copy()
    normvectors_in = stored["in_normvectors"].copy()
    result = tph.iqp_handler.iqp_handler(
        reftrack=reftrack_in, normvectors=normvectors_in, A=stored["in_A"].copy(),
        spline_len=np.zeros(reftrack_in.shape), psi=np.zeros(reftrack_in.shape),
        kappa=np.zeros(reftrack_in.shape), dkappa=np.zeros(reftrack_in.shape),
        kappa_bound=oval.CURVLIM, w_veh=oval.WIDTH_OPT, print_debug=True, plot_debug=False,
        stepsize_interp=oval.STEPSIZE_REG, iters_min=oval.ITERS_MIN,
        curv_error_allowed=oval.CURV_ERROR_ALLOWED, callback=record)

    # k = the loop count, from the handler's own per-iteration debug line
    k = len(re.findall(r"Minimum curvature IQP: iteration \d+,", capsys.readouterr().out))
    assert k >= oval.ITERS_MIN
    assert [c[0] for c in calls] == list(range(1, k + 1))

    # the last call is the breaking iteration; no earlier one met the criterion
    for iter_cur, _, _, _, err in calls[:-1]:
        assert iter_cur < oval.ITERS_MIN or err > oval.CURV_ERROR_ALLOWED
    assert calls[-1][0] >= oval.ITERS_MIN and calls[-1][4] <= oval.CURV_ERROR_ALLOWED
    assert np.array_equal(calls[-1][3], result[0])
    assert np.array_equal(calls[-1][1], result[1])
    assert np.array_equal(calls[-1][2], result[2])

    # alpha is the QP's solution scaled by iter/iters_min below iters_min
    for iter_cur, reftrack, normvectors, alpha, err in calls:
        if iter_cur >= oval.ITERS_MIN:
            continue
        if iter_cur == 1:
            A = stored["in_A"]
        else:
            closed = np.vstack((reftrack[:, :2], reftrack[0, :2]))
            A = tph.calc_splines.calc_splines(path=closed, use_dist_scaling=False)[2]
        raw, raw_err = tph.opt_min_curv.opt_min_curv(
            reftrack=reftrack, normvectors=normvectors, A=A, kappa_bound=oval.CURVLIM,
            w_veh=oval.WIDTH_OPT, print_debug=False, plot_debug=False)
        assert raw_err == err
        assert np.array_equal(alpha, raw * (iter_cur * 1.0 / oval.ITERS_MIN))

    # copies: iteration 1's reftrack aliases the caller's array, which the
    # handler then edits in place; the recorded one keeps the input values
    first_reftrack, first_normvectors = calls[0][1], calls[0][2]
    assert not np.shares_memory(first_reftrack, reftrack_in)
    assert not np.shares_memory(first_normvectors, normvectors_in)
    assert not np.array_equal(reftrack_in, stored["in_reftrack"])
    assert np.array_equal(first_reftrack, stored["in_reftrack"])
    assert np.array_equal(first_normvectors, stored["in_normvectors"])
    for _, reftrack, normvectors, alpha, _ in calls:
        for arr in (reftrack, normvectors, alpha):
            assert all(not np.shares_memory(arr, r) for r in result[:3])


def test_tph_1030_mutating_callback_cannot_change_result(stored):
    """TPH-1030: a callback that zeroes its arrays leaves TPH-1010's result unchanged."""
    def vandal(iter_cur, reftrack, normvectors, alpha, curv_error_max):
        reftrack[...] = 0.0
        normvectors[...] = 0.0
        alpha[...] = 0.0

    _assert_equals_078(stored, _run(stored, callback=vandal))
