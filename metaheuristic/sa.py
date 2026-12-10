"""Recocido simulado multiobjetivo con archivo de Pareto.

K cadenas de SA, cada una con su vector de pesos (lambda, 1-lambda, mu) sobre
(distancia, riesgo, recargas). Movimientos: intercambio, inversión 2-opt e
inserción. Enfriamiento geométrico. Toda solución factible aceptada se
ofrece a un archivo no dominado (truncado por crowding como NSGA-II), de modo
que la salida es una aproximación a la frontera y no una única ruta.
Estocástico: depende de `seed`.
"""
from __future__ import annotations

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.pareto import Archive
from common.problem import Problem


def _neighbor(tour: list[int], rng: random.Random) -> list[int]:
    n = len(tour)
    i, j = sorted(rng.sample(range(n), 2))
    m = rng.random()
    if m < 0.4:                                   # 2-opt
        return tour[:i] + tour[i:j + 1][::-1] + tour[j + 1:]
    if m < 0.7:                                   # swap
        t = tour[:]
        t[i], t[j] = t[j], t[i]
        return t
    t = tour[:i] + tour[i + 1:]                   # inserción
    t.insert(j if j < len(t) else len(t), tour[i])
    return t


def solve(pb: Problem, seed: int = 0, chains: int = 10, iters_per_node: int = 1000,
          t0: float = 0.15, t1: float = 0.002) -> dict:
    rng = random.Random(seed)
    N = pb.N
    iters = iters_per_node * N
    # Escalas para normalizar los objetivos: ruta aleatoria de referencia.
    ref = None
    while ref is None:
        p = list(pb.dests); rng.shuffle(p); ref = pb.evaluate(p)
    scale = (ref[0], ref[1], max(ref[2], 1))
    arch = Archive(max_size=300)
    alpha = (t1 / t0) ** (1.0 / iters)
    evals = 0
    for c in range(chains):
        lam = c / (chains - 1)
        mu = rng.uniform(0.0, 0.4)
        w = (lam, 1 - lam, mu)
        cur = list(pb.dests); rng.shuffle(cur)
        f = pb.evaluate(cur)
        while f is None:
            rng.shuffle(cur); f = pb.evaluate(cur)
        cs = sum(w[k] * f[k] / scale[k] for k in range(3))
        T = t0
        for _ in range(iters):
            cand = _neighbor(cur, rng)
            fc = pb.evaluate(cand)
            evals += 1
            if fc is not None:
                cc = sum(w[k] * fc[k] / scale[k] for k in range(3))
                if cc < cs or rng.random() < math.exp((cs - cc) / T):
                    cur, f, cs = cand, fc, cc
                    arch.add(f, tuple(cur))
            T *= alpha
    sols = sorted(arch.items)
    return {"front": [f for f, _ in sols], "tours": [t for _, t in sols],
            "nodes": evals, "complete": True}
