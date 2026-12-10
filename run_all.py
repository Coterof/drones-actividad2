"""Resuelve una instancia .json con los tres enfoques e imprime las fronteras.

uso: python run_all.py --instance instances/city_N15.json [--algo all|bb|geo|sa]
                       [--time-limit 20] [--seed 0]
"""
import argparse
import sys
import time

from common.problem import load_problem
from exact_bb import bb
from geo_heuristic import geo
from metaheuristic import sa


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")   # Windows: consola cp1252
    ap = argparse.ArgumentParser()
    ap.add_argument("--instance", required=True)
    ap.add_argument("--algo", default="all", choices=["all", "bb", "geo", "sa"])
    ap.add_argument("--time-limit", type=float, default=20.0)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    pb = load_problem(a.instance)
    print(f"Instancia {pb.name}: N={pb.N}, estaciones={pb.S}, polígonos no-fly={len(pb.polygons)}, "
          f"batería={pb.Q}")
    algos = {"bb": lambda: bb.solve(pb, time_limit=a.time_limit),
             "geo": lambda: geo.solve(pb),
             "sa": lambda: sa.solve(pb, seed=a.seed)}
    for name in (algos if a.algo == "all" else [a.algo]):
        t = time.perf_counter()
        r = algos[name]()
        print(f"\n[{name}] {time.perf_counter() - t:.2f} s, {len(r['front'])} soluciones "
              f"no dominadas, completo={r['complete']}")
        print("   distancia   riesgo  recargas  ruta (hub -> ... -> hub)")
        for f, tour in zip(r["front"], r["tours"]):
            print(f"   {f[0]:9.2f} {f[1]:8.2f} {f[2]:8d}  0 -> " + " -> ".join(map(str, tour)) + " -> 0")


if __name__ == "__main__":
    main()
