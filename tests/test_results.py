"""Valida las rutas guardadas por los experimentos (results/raw.json).

Comprueba, para TODAS las rutas de TODAS las mediciones, que son permutaciones
de los destinos, factibles en batería y sin ningún tramo que cruce un no-fly.
"""
import json
import os

import pytest

from common.geometry import segment_blocked
from common.problem import load_problem

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "results", "raw.json")


@pytest.mark.skipif(not os.path.exists(RAW), reason="results/raw.json no existe (ejecuta python run.py run)")
def test_all_experiment_routes_valid_and_avoid_nofly():
    rows = json.load(open(RAW, encoding="utf-8"))["rows"]
    problems = {}
    checked = 0
    for r in rows:
        name = r["instance"]
        if name not in problems:
            problems[name] = load_problem(os.path.join(ROOT, "instances", f"{name}.json"))
        pb = problems[name]
        for tour in r["tours"]:
            assert sorted(tour) == sorted(pb.dests), f"{name}/{r['algo']}: no es permutación"
            assert pb.evaluate(tour) is not None, f"{name}/{r['algo']}: infactible en batería"
            pts = pb.expand_route(tour)
            assert not any(segment_blocked(pts[i], pts[i + 1], pb.polygons)
                           for i in range(len(pts) - 1)), f"{name}/{r['algo']}: cruza un no-fly"
            checked += 1
    assert checked > 0
