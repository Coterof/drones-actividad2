from common.geometry import (VisibilityGraph, convex_hull, orient, point_in_polygon,
                             segment_blocked, segments_properly_intersect)

SQ = [(0, 0), (2, 0), (2, 2), (0, 2)]


def test_orient_signs():
    assert orient((0, 0), (1, 0), (1, 1)) > 0
    assert orient((0, 0), (1, 0), (1, -1)) < 0
    assert orient((0, 0), (1, 1), (2, 2)) == 0


def test_segments_cross_and_not():
    assert segments_properly_intersect((0, 0), (2, 2), (0, 2), (2, 0))
    assert not segments_properly_intersect((0, 0), (1, 1), (2, 0), (3, 1))
    assert not segments_properly_intersect((0, 0), (1, 0), (1, 0), (2, 0))   # colineales/rozan


def test_point_in_polygon():
    assert point_in_polygon((1, 1), SQ)
    assert not point_in_polygon((3, 1), SQ)


def test_segment_blocked_cases():
    assert segment_blocked((-1, 1), (3, 1), [SQ])        # atraviesa
    assert segment_blocked((0.5, 0.5), (1.5, 1.5), [SQ])  # totalmente dentro
    assert not segment_blocked((-1, 3), (3, 3), [SQ])    # pasa por encima


def test_convex_hull_indices():
    pts = [(0, 0), (4, 0), (4, 4), (0, 4), (2, 2), (1, 3)]
    h = convex_hull(pts)
    assert sorted(h) == [0, 1, 2, 3]


def test_visibility_detour_around_polygon():
    vg = VisibilityGraph([(-1, 1), (3, 1)], [SQ])
    d, prev = vg.shortest_paths_from(0)
    assert d[1] > 4.0                         # más largo que la recta bloqueada
    path = [vg.nodes[i] for i in vg.path(prev, 1)]
    assert len(path) >= 3
    assert not any(segment_blocked(path[i], path[i + 1], [SQ]) for i in range(len(path) - 1))
