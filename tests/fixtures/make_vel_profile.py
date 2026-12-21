"""Inputs and upstream outputs for TPH-1040..1050 (calc_vel_profile, closed=True).

The track: 200 points 0.1 m apart, straights at kappa 0.02 (fast enough for
v_max), a tight corner (kappa 2.0) and a medium one (kappa 0.8).
`corner_kappa()` starts the lap at the tight corner, so the car must brake for
it at the end of the lap; `straight_kappa()` is the same lap rotated to start
mid-straight, where no braking zone crosses the start line.

Run once, with upstream 0.80 (gr-main at a2de0c4, before the closed-solver fix):
`python tests/fixtures/make_vel_profile.py` writes vel_profile_0.80.npz with
the closed profile of `straight_kappa()` in ggv and loc_gg mode. The fix
changes nothing there, so TPH-1050 compares against it byte for byte.
"""

import os

import numpy as np

N = 200
EL_LENGTHS = np.full(N, 0.1)
GGV = np.array([[0.0, 4.0, 4.0], [5.0, 4.0, 4.0]])
AX_MAX_MACHINES = np.array([[0.0, 4.0], [5.0, 4.0]])
LOC_GG = np.tile([4.0, 4.0], (N, 1))
V_MAX = 4.5
DRAG_COEFF = 0.0
M_VEH = 3.5
STRAIGHT_START = 140  # original point 60: mid-straight, at v_max, no braking zone nearby


def corner_kappa():
    kappa = np.full(N, 0.02)
    kappa[:20] = 2.0
    kappa[110:140] = 0.8
    return kappa


def straight_kappa():
    return np.roll(corner_kappa(), STRAIGHT_START)


def closed_profile(kappa, mode="ggv"):
    import trajectory_planning_helpers as tph

    if mode == "ggv":
        limits = {"ggv": GGV}
    else:
        limits = {"loc_gg": LOC_GG}
    return tph.calc_vel_profile.calc_vel_profile(
        ax_max_machines=AX_MAX_MACHINES, kappa=kappa, el_lengths=EL_LENGTHS, closed=True,
        drag_coeff=DRAG_COEFF, m_veh=M_VEH, v_max=V_MAX, **limits)


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vel_profile_0.80.npz")
    np.savez(out,
             straight_ggv=closed_profile(straight_kappa(), "ggv"),
             straight_loc_gg=closed_profile(straight_kappa(), "loc_gg"))
    print("wrote", out)
