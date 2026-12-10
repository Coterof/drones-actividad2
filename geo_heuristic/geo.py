"""Heurística geométrica rápida.

1. Los tramos ya vienen del grafo de visibilidad (visibilidad + intersección
   de segmentos, Tema 7), por lo que cualquier ruta evita las zonas no-fly.
2. Ruta inicial: envolvente convexa de los destinos (Andrew, O(n log n)) +
   inserción más barata de los puntos interiores.
3. Mejora local: 2-opt y Or-opt sobre un coste escalarizado.
4. Barrido de pesos (lambda, mu): cada par produce una ruta; el conjunto de
   rutas no dominadas aproxima la frontera de Pareto.
Determinista: no usa aleatoriedad.
"""
from __future__ import annotations

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.geometry import convex_hull
from common.pareto import Archive
from common.problem import HUB, Problem


def nearest_neighbor(pb: Problem) -> list[int]:
    cur, left, tour = HUB, set(pb.dests), []
    while left:
        nxt = min(left, key=lambda v: pb.D[cur][v])
        tour.append(nxt); left.remove(nxt); cur = nxt
    return tour


def _scalar(f, w, scale):
    return w[0] * f[0] / scale[0] + w[1] * f[1] / scale[1] + w[2] * f[2] / scale[2]


def hull_insertion(pb: Problem, lam: float) -> list[int]:
    """Hull de los destinos + inserción más barata con coste lam*D~ + (1-lam)*R~."""
    dests = list(pb.dests)
    pts = [pb.key_points[v] for v in dests]
    hull = [dests[i] for i in convex_hull(pts)]
    dsc = sum(pb.D[HUB][v] for v in dests) / len(dests) or 1.0
    rsc = sum(pb.R[HUB][v] for v in dests) / len(dests) or 1.0

    def c(u, v):
        return lam * pb.D[u][v] / dsc + (1 - lam) * pb.R[u][v] / rsc

    cyc = [HUB] + hull          # ciclo cerrado: hub primero
    rest = [v for v in dests if v not in hull]
    while rest:
        best = None
        for v in rest:
            for i in range(len(cyc)):
                a, b = cyc[i], cyc[(i + 1) % len(cyc)]
                delta = c(a, v) + c(v, b) - c(a, b)
                if best is None or delta < best[0]:
                    best = (delta, v, i + 1)
        _, v, pos = best
        cyc.insert(pos, v)
        rest.remove(v)
    return cyc[1:]


def local_search(pb: Problem, tour: list[int], w, scale, max_pass: int = 8):
    """2-opt + Or-opt (mueve 1 nodo) con aceptación de la primera mejora."""
    def cost(t):
        f = pb.evaluate(t)
        return (1e18, None) if f is None else (_scalar(f, w, scale), f)

    best, bf = cost(tour)
    n = len(tour)
    for _ in range(max_pass):
        improved = False
        for i in range(n - 1):
            for j in range(i + 1, n):
                cand = tour[:i] + tour[i:j + 1][::-1] + tour[j + 1:]
                c, f = cost(cand)
                if c < best - 1e-12:
                    tour, best, bf, improved = cand, c, f, True
        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                cand = tour[:i] + tour[i + 1:]
                cand.insert(j, tour[i])
                c, f = cost(cand)
                if c < best - 1e-12:
                    tour, best, bf, improved = cand, c, f, True
        if not improved:
            break
    return tour, bf


def solve(pb: Problem, n_lambda: int = 9, mus=(0.0, 0.3, 0.8), seed=None) -> dict:
    nn = nearest_neighbor(pb)
    f0 = pb.evaluate(nn) or (1.0, 1.0, 1)
    scale = (f0[0] or 1.0, f0[1] or 1.0, max(f0[2], 1))
    arch = Archive(max_size=300)
    for k in range(n_lambda):
        lam = k / (n_lambda - 1)
        for mu in mus:
            w = (lam, 1 - lam, mu)
            tour = hull_insertion(pb, lam)
            if pb.evaluate(tour) is None:
                tour = nn[:]
            tour, f = local_search(pb, tour, w, scale)
            if f is not None:
                arch.add(f, tuple(tour))
    sols = sorted(arch.items)
    return {"front": [f for f, _ in sols], "tours": [t for _, t in sols],
            "nodes": 0, "complete": True}
