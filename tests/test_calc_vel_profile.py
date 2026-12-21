"""TPH-1040..1050: calc_vel_profile's closed solver brakes across the lap closure.

Upstream's __solver_fb_closed runs the backward (braking) pass over two copies
of the lap but kept the copy that pass reaches first, which never sees the
next lap's start: a lap that starts at a corner ended at full speed, braking
far beyond the limit between its last point and its first.
"""

import os
import sys

import numpy as np
import pytest

_FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
sys.path.insert(0, _FIXTURES)
import make_vel_profile as track  # noqa: E402

sys.path.remove(_FIXTURES)

AX_LIMIT = 4.0


def _ax(v):
    """Longitudinal acceleration from each point to the next, wrapping the last to the first."""
    return (np.roll(v, -1) ** 2 - v ** 2) / (2.0 * track.EL_LENGTHS)


@pytest.mark.parametrize("mode", ["ggv", "loc_gg"])
def test_tph_1040_closed_profile_brakes_across_the_start(mode):
    """TPH-1040: a lap starting at a corner brakes for it at the lap's end, within the limit, and
    the profile does not depend on where the lap starts."""
    kappa = track.corner_kappa()
    v = track.closed_profile(kappa, mode)

    assert _ax(v)[-1] >= -AX_LIMIT * (1.0 + 1e-9), "lap end does not brake for the start corner"
    assert _ax(v).min() >= -AX_LIMIT * (1.0 + 1e-9)
    assert _ax(v).max() <= AX_LIMIT * (1.0 + 1e-9)
    for shift in (37, 100, 150):
        np.testing.assert_allclose(track.closed_profile(np.roll(kappa, shift), mode), np.roll(v, shift),
                                   rtol=0.0, atol=1e-12, err_msg="profile depends on the start, shift %d" % shift)


@pytest.mark.parametrize("mode", ["ggv", "loc_gg"])
def test_tph_1050_unchanged_where_no_braking_crosses_the_start(mode):
    """TPH-1050: a lap starting mid-straight gets upstream 0.80's profile byte for byte."""
    with np.load(os.path.join(_FIXTURES, "vel_profile_0.80.npz")) as stored:
        expected = stored["straight_" + mode]
    assert expected[0] == expected[-1] == track.V_MAX, "fixture's start is not mid-straight"
    assert np.array_equal(track.closed_profile(track.straight_kappa(), mode), expected)
