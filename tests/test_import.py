"""TPH-1000: the package imports under the pinned lock."""


def test_tph_1000_package_imports():
    import trajectory_planning_helpers as tph

    assert hasattr(tph, "iqp_handler")
