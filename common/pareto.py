"""Dominancia de Pareto, archivo no dominado, hipervolumen 3D y diversidad.

Minimizamos f = (distancia, riesgo, recargas). Truncado del archivo por
distancia de crowding, como en NSGA-II.
"""
from __future__ import annotations

import math
from itertools import combinations

Vec = tuple[float, ...]


def dominates(a: Vec, b: Vec) -> bool:
    """a domina a b: a <= b en todo y a < b en algo."""
    le = all(x <= y for x, y in zip(a, b))
    return le and any(x < y for x, y in zip(a, b))


def non_dominated(points: list[Vec]) -> list[Vec]:
    pts = sorted(set(points))
    out = []
    for p in pts:
        if not any(dominates(q, p) for q in pts if q != p):
            out.append(p)
    return out


class Archive:
    """Archivo de soluciones no dominadas (objetivo -> payload)."""

    def __init__(self, max_size: int = 300):
        self.items: list[tuple[Vec, object]] = []
        self.max_size = max_size

    def add(self, f: Vec, payload=None) -> bool:
        for g, _ in self.items:
            if g == f or dominates(g, f):
                return False
        self.items = [(g, p) for g, p in self.items if not dominates(f, g)]
        self.items.append((f, payload))
        if len(self.items) > self.max_size:
            self._truncate()
        return True

    def _truncate(self) -> None:
        """Elimina el punto con menor distancia de crowding (NSGA-II)."""
        pts = [f for f, _ in self.items]
        crowd = crowding_distance(pts)
        worst = min(range(len(pts)), key=lambda i: crowd[i])
        del self.items[worst]

    def front(self) -> list[Vec]:
        return sorted(f for f, _ in self.items)


def crowding_distance(pts: list[Vec]) -> list[float]:
    n = len(pts)
    if n <= 2:
        return [math.inf] * n
    m = len(pts[0])
    cd = [0.0] * n
    for k in range(m):
        order = sorted(range(n), key=lambda i: pts[i][k])
        lo, hi = pts[order[0]][k], pts[order[-1]][k]
        cd[order[0]] = cd[order[-1]] = math.inf
        if hi - lo < 1e-12:
            continue
        for a in range(1, n - 1):
            cd[order[a]] += (pts[order[a + 1]][k] - pts[order[a - 1]][k]) / (hi - lo)
    return cd


def hv2d(points: list[tuple[float, float]], ref: tuple[float, float]) -> float:
    """Área dominada por un conjunto 2D respecto al punto de referencia."""
    pts = sorted(p for p in points if p[0] < ref[0] and p[1] < ref[1])
    area, cur_y = 0.0, ref[1]
    for x, y in pts:
        if y < cur_y:
            area += (ref[0] - x) * (cur_y - y)
            cur_y = y
    return area


def hypervolume3d(points: list[Vec], ref: Vec) -> float:
    """Hipervolumen exacto 3D por rodajas en el tercer objetivo."""
    pts = [p for p in points if all(p[k] < ref[k] for k in range(3))]
    if not pts:
        return 0.0
    zs = sorted(set(p[2] for p in pts))
    vol = 0.0
    for i, z in enumerate(zs):
        z_next = zs[i + 1] if i + 1 < len(zs) else ref[2]
        active = [(p[0], p[1]) for p in pts if p[2] <= z]
        vol += hv2d(active, (ref[0], ref[1])) * (z_next - z)
    return vol


def normalizer(fronts: list[list[Vec]]) -> tuple[Vec, Vec]:
    """Ideal y nadir de la unión de frentes (para normalizar a [0,1])."""
    allp = [p for f in fronts for p in f]
    ideal = tuple(min(p[k] for p in allp) for k in range(3))
    nadir = tuple(max(p[k] for p in allp) for k in range(3))
    return ideal, nadir


def normalize(front: list[Vec], ideal: Vec, nadir: Vec) -> list[Vec]:
    span = [(nadir[k] - ideal[k]) or 1.0 for k in range(3)]
    return [tuple((p[k] - ideal[k]) / span[k] for k in range(3)) for p in front]


def diversity(front_norm: list[Vec]) -> float:
    """Distancia euclídea media entre pares de soluciones (espacio normalizado)."""
    if len(front_norm) < 2:
        return 0.0
    ds = [math.dist(a, b) for a, b in combinations(front_norm, 2)]
    return sum(ds) / len(ds)
