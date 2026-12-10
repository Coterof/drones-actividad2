import math

from common.pareto import (Archive, crowding_distance, diversity, dominates,
                           hypervolume3d, non_dominated)


def test_dominates():
    assert dominates((1, 1, 1), (2, 2, 2))
    assert not dominates((1, 1, 1), (1, 1, 1))
    assert not dominates((1, 3, 1), (2, 2, 2))


def test_non_dominated():
    pts = [(1, 3, 0), (2, 2, 0), (3, 1, 0), (3, 3, 0), (2, 2, 1)]
    assert set(non_dominated(pts)) == {(1, 3, 0), (2, 2, 0), (3, 1, 0)}


def test_hv_single_point_and_two_points():
    assert math.isclose(hypervolume3d([(0, 0, 0)], (1, 1, 1)), 1.0)
    # dos cajas solapadas: 0.5 + 0.5 - 0.25
    assert math.isclose(hypervolume3d([(0.5, 0, 0), (0, 0.5, 0)], (1, 1, 1)), 0.75)


def test_hv_third_dimension():
    v = hypervolume3d([(0, 0, 0.5), (0.5, 0.5, 0)], (1, 1, 1))
    assert math.isclose(v, 0.5 + 0.25 - 0.25 * 0.5)


def test_hv_ignores_points_outside_ref():
    assert hypervolume3d([(2, 0, 0)], (1, 1, 1)) == 0.0


def test_archive_keeps_only_non_dominated_and_truncates():
    a = Archive(max_size=3)
    assert a.add((2, 2, 0))
    assert not a.add((3, 3, 0))
    assert a.add((1, 1, 0)) and a.front() == [(1, 1, 0)]
    for k in range(6):
        a.add((k, 10 - k, 0))
    assert len(a.items) <= 3


def test_crowding_extremes_infinite():
    cd = crowding_distance([(0, 2, 0), (1, 1, 0), (2, 0, 0)])
    assert cd[0] == cd[2] == math.inf and cd[1] < math.inf


def test_diversity():
    assert diversity([(0, 0, 0)]) == 0.0
    assert math.isclose(diversity([(0, 0, 0), (1, 0, 0)]), 1.0)
