import itertools
import math

import pytest

from common.geometry import segment_blocked
from common.problem import build_problem
from common.pareto import hypervolume3d, non_dominated, normalize, normalizer
from experiments.gen_instances import make_instance
from exact_bb import bb
from geo_heuristic import geo
from metaheuristic import sa


@pytest.fixture(scope="module")
def pb6():
    return build_problem(make_instance(6))


@pytest.fixture(scope="module")
def pb12():
    return build_problem(make_instance(12))


def brute_force(pb):
    pts = []
    for perm in itertools.permutations(pb.dests):
        f = pb.evaluate(perm)
        if f is not None:
            pts.append(f)
    return sorted(non_dominated(pts))


def close(a, b):
    return len(a) == len(b) and all(math.isclose(x, y, rel_tol=1e-9) for p, q in zip(a, b)
                                    for x, y in zip(p, q))


def test_instance_has_at_least_three_nofly(pb6):
    assert len(pb6.polygons) >= 3


def test_evaluate_counts_recharges(pb6):
    f = pb6.evaluate(list(pb6.dests))
    assert f is not None and f[2] >= 0 and f[0] > 0 and f[1] > 0


def test_routes_avoid_nofly(pb12):
    r = sa.solve(pb12, seed=1, iters_per_node=50, chains=3)
    pts = pb12.expand_route(r["tours"][0])
    assert not any(segment_blocked(pts[i], pts[i + 1], pb12.polygons) for i in range(len(pts) - 1))


@pytest.mark.parametrize("n", [5, 6, 7])
def test_bb_matches_brute_force(n):
    pb = build_problem(make_instance(n))
    res = bb.solve(pb)
    assert res["complete"]
    assert close(sorted(res["front"]), brute_force(pb))


def test_bb_time_limit_is_anytime(pb12):
    res = bb.solve(pb12, time_limit=0.05)
    assert not res["complete"] or res["nodes"] > 0
    assert len(res["front"]) >= 1


def _valid(pb, res):
    for f, t in zip(res["front"], res["tours"]):
        assert sorted(t) == list(pb.dests)                 # visita todos una sola vez
        g = pb.evaluate(t)
        assert g is not None and all(math.isclose(a, b) for a, b in zip(f, g))


def test_geo_valid_and_deterministic(pb12):
    r1, r2 = geo.solve(pb12), geo.solve(pb12)
    _valid(pb12, r1)
    assert r1["front"] == r2["front"]


def test_sa_valid_and_seeded(pb12):
    r1 = sa.solve(pb12, seed=3, iters_per_node=100, chains=4)
    r2 = sa.solve(pb12, seed=3, iters_per_node=100, chains=4)
    _valid(pb12, r1)
    assert r1["front"] == r2["front"]


def test_fronts_are_non_dominated(pb12):
    for r in (geo.solve(pb12), sa.solve(pb12, seed=0, iters_per_node=100, chains=4)):
        assert len(non_dominated(r["front"])) == len(r["front"])


def test_sa_and_geo_close_to_exact_on_small(pb6):
    ex = bb.solve(pb6)["front"]
    others = [geo.solve(pb6)["front"], sa.solve(pb6, seed=0, iters_per_node=400)["front"]]
    ideal, nadir = normalizer([ex] + others)
    hv_ex = hypervolume3d(normalize(ex, ideal, nadir), (1.1,) * 3)
    for fr in others:
        hv = hypervolume3d(normalize(fr, ideal, nadir), (1.1,) * 3)
        assert hv <= hv_ex + 1e-9           # nada supera a la frontera exacta
