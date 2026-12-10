"""Ejecuta UNA medición en un proceso nuevo (aislamiento) y escribe JSON en stdout.

uso: python -m experiments.worker INSTANCIA.json ALGO SEMILLA MODO [LIMITE_S]
ALGO in {bb, geo, sa}; MODO in {time, mem}
  time: tiempo (time.perf_counter, proceso aislado y monohilo) del algoritmo, sin tracemalloc.
  mem : pico de memoria asignada por Python (tracemalloc) durante el algoritmo.
"""
from __future__ import annotations

import json
import os
import sys
import time
import tracemalloc

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.problem import load_problem  # noqa: E402
from exact_bb import bb  # noqa: E402
from geo_heuristic import geo  # noqa: E402
from metaheuristic import sa  # noqa: E402


def run(pb, algo: str, seed: int, limit: float | None):
    if algo == "bb":
        return bb.solve(pb, time_limit=limit)
    if algo == "geo":
        return geo.solve(pb)
    if algo == "sa":
        return sa.solve(pb, seed=seed)
    raise ValueError(algo)


def main() -> None:
    path, algo, seed, mode = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    limit = float(sys.argv[5]) if len(sys.argv) > 5 else None
    t = time.perf_counter()
    pb = load_problem(path)
    t_prep = time.perf_counter() - t
    if mode == "mem":
        tracemalloc.start()
    t = time.perf_counter()
    res = run(pb, algo, seed, limit)
    elapsed = time.perf_counter() - t
    out = {"instance": pb.name, "N": pb.N, "algo": algo, "seed": seed, "mode": mode,
           "time": elapsed, "t_prep": t_prep, "front": res["front"],
           "tours": res["tours"], "nodes": res["nodes"], "complete": res["complete"]}
    if mode == "mem":
        out["peak_mb"] = tracemalloc.get_traced_memory()[1] / 1e6
        tracemalloc.stop()
    json.dump(out, sys.stdout)


if __name__ == "__main__":
    main()
