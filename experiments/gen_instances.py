"""Generador reproducible de instancias .json (mapa 10x10).

Mismo mapa urbano para todos los tamaños (4 polígonos no-fly, 5 focos
de riesgo, 3 estaciones de recarga, hub central); cambia el nº de destinos.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common.geometry import point_in_polygon, inflate_polygon  # noqa: E402
from common.problem import build_problem  # noqa: E402

HUB = [5.0, 5.0]
POLYGONS = [
    [[2.0, 6.5], [3.4, 6.2], [3.8, 7.6], [2.6, 8.4], [1.6, 7.6]],       # zona 1 (hospital)
    [[6.2, 2.0], [7.8, 2.2], [8.0, 3.4], [6.6, 3.8]],                   # zona 2 (aeropuerto)
    [[6.4, 6.4], [8.2, 6.0], [8.6, 7.4], [7.2, 8.2]],                   # zona 3 (estadio)
    [[2.2, 2.6], [3.6, 2.2], [4.0, 3.4], [2.8, 4.0]],                   # zona 4 (edificio oficial)
]
SENSITIVE = [  # focos de población densa / colegios: densidad de riesgo gaussiana
    {"c": [3.0, 5.0], "w": 8.0, "sigma": 0.7},
    {"c": [7.0, 5.0], "w": 6.4, "sigma": 0.7},
    {"c": [5.0, 7.0], "w": 9.6, "sigma": 0.7},
    {"c": [5.0, 3.2], "w": 7.2, "sigma": 0.7},
    {"c": [5.0, 5.0], "w": 8.0, "sigma": 0.7},
]
STATIONS = [[1.2, 5.0], [8.8, 4.6], [5.0, 9.0]]


def make_instance(n: int, seed: int = 0, battery: float = 20.0) -> dict:
    rng = random.Random(1000 * n + seed)
    pols = [[tuple(p) for p in poly] for poly in POLYGONS]
    safe = [inflate_polygon(p, 0.3) for p in pols]
    dests = []
    while len(dests) < n:
        p = (round(rng.uniform(0.5, 9.5), 2), round(rng.uniform(0.5, 9.5), 2))
        if any(point_in_polygon(p, s) for s in safe):
            continue
        if math.dist(p, HUB) < 0.6 or any(math.dist(p, q) < 0.5 for q in dests):
            continue
        dests.append(p)
    inst = {"name": f"city_N{n}", "hub": HUB, "destinations": [list(p) for p in dests],
            "stations": STATIONS, "polygons": POLYGONS, "sensitive": SENSITIVE,
            "wind": [1.0, 0.4], "k_wind": 0.3, "battery": battery}
    # Garantiza factibilidad: ~300 permutaciones aleatorias deben ser evaluables.
    while True:
        pr = build_problem(inst)
        r2 = random.Random(7)
        ok = True
        for _ in range(300):
            perm = list(pr.dests)
            r2.shuffle(perm)
            if pr.evaluate(perm) is None:
                ok = False
                break
        if ok:
            return inst
        inst["battery"] = round(inst["battery"] * 1.05, 2)


def main(out_dir: str = "instances") -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(out_dir, exist_ok=True)
    for n in (10, 15, 20, 25):
        inst = make_instance(n)
        with open(os.path.join(out_dir, f"city_N{n}.json"), "w", encoding="utf-8") as fh:
            json.dump(inst, fh, indent=1)
        print(f"city_N{n}.json  battery={inst['battery']}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "instances")
