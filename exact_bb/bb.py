"""Branch-and-Bound multiobjetivo con poda guiada por cotas heurísticas.

Árbol de búsqueda: prefijos de ruta (hub -> v1 -> ... -> vk). Cada nodo lleva
el vector acumulado (D, R, S) y la batería (estado del decodificador).

Cota inferior del vector de cualquier completación (valida para D y R):
    LB = acumulado + min_w lb[cur][w] + sum_{v no visitado} min_{w in (U ∪ hub)\\v} lb[v][w]
Cada nodo pendiente (y el actual) tiene que salir exactamente una vez, y lo
hace por una arista >= su mínima saliente. Para el riesgo se usa lbR, que
incluye los posibles desvíos por estación (el desvío podría reducir riesgo),
y para la distancia basta D (la desigualdad triangular garantiza que un
desvío nunca acorta). Las recargas futuras se acotan por 0.

Poda: si algún punto del archivo domina débilmente a la cota LB, ninguna
completación puede aportar un punto no dominado. El archivo se guarda como
una escalera 2D (D asc, R desc) por nivel de recargas, lo que permite
consultar la dominancia en O(niveles · log |A|).

Es un algoritmo "anytime": con `time_limit` devuelve la mejor aproximación
encontrada y marca `complete=False` si no terminó de recorrer el árbol.
"""
from __future__ import annotations

import time
from bisect import bisect_left, bisect_right

from common.problem import HUB, Problem


class _Stairs:
    """Conjunto 2D no dominado: Ds ascendente, Rs descendente."""

    def __init__(self):
        self.Ds: list[float] = []
        self.Rs: list[float] = []
        self.pay: list = []

    def dominated(self, d: float, r: float) -> bool:
        i = bisect_right(self.Ds, d) - 1
        return i >= 0 and self.Rs[i] <= r

    def remove_dominated_by(self, d: float, r: float) -> None:
        i = bisect_left(self.Ds, d)
        j = i
        while j < len(self.Ds) and self.Rs[j] >= r:
            j += 1
        if j > i:
            del self.Ds[i:j], self.Rs[i:j], self.pay[i:j]

    def insert(self, d: float, r: float, payload) -> None:
        i = bisect_left(self.Ds, d)
        self.Ds.insert(i, d); self.Rs.insert(i, r); self.pay.insert(i, payload)


class _Archive:
    def __init__(self):
        self.levels: dict[int, _Stairs] = {}

    def dominated(self, d: float, r: float, s: int) -> bool:
        for lv, st in self.levels.items():
            if lv <= s and st.dominated(d, r):
                return True
        return False

    def add(self, d: float, r: float, s: int, tour) -> bool:
        if self.dominated(d, r, s):
            return False
        for lv, st in self.levels.items():
            if lv >= s:
                st.remove_dominated_by(d, r)
        self.levels.setdefault(s, _Stairs()).insert(d, r, tour)
        return True

    def solutions(self):
        out = []
        for lv, st in self.levels.items():
            for d, r, t in zip(st.Ds, st.Rs, st.pay):
                out.append(((d, r, lv), t))
        return sorted(out)


def solve(pb: Problem, time_limit: float | None = None, seed: int | None = None) -> dict:
    """Devuelve {'front': [(D,R,S)], 'tours': [...], 'nodes': int, 'complete': bool}."""
    N = pb.N
    D, R, lbR = pb.D, pb.R, pb.lbR
    dests = list(pb.dests)
    # Vecinos ordenados por tramo mínimo (para las cotas): destinos y hub.
    targets = dests + [HUB]
    nbD = {v: sorted((w for w in targets if w != v), key=lambda w: D[v][w]) for v in dests}
    nbR = {v: sorted((w for w in targets if w != v), key=lambda w: lbR[v][w]) for v in dests}
    # Normalizadores para ordenar hijos (más prometedor primero).
    d0 = sum(min(D[v][w] for w in targets if w != v) for v in dests) / N or 1.0
    r0 = sum(min(lbR[v][w] for w in targets if w != v) for v in dests) / N or 1.0

    arch = _Archive()
    nodes = 0
    t_start = time.perf_counter()
    timed_out = False
    visited = [False] * (N + 1)
    path: list[int] = []

    def bound(cur: int, remaining: int):
        """(LB_D, LB_R) de lo que falta por recorrer desde `cur`."""
        if remaining == 0:
            return D[cur][HUB], lbR[cur][HUB]
        bd = br = 0.0
        # salida del nodo actual hacia un destino no visitado
        for w in nbD_cur[cur]:
            if w != HUB and not visited[w]:
                bd = D[cur][w]; break
        for w in nbR_cur[cur]:
            if w != HUB and not visited[w]:
                br = lbR[cur][w]; break
        for v in dests:
            if visited[v]:
                continue
            for w in nbD[v]:
                if w == HUB or not visited[w]:
                    bd += D[v][w]; break
            for w in nbR[v]:
                if w == HUB or not visited[w]:
                    br += lbR[v][w]; break
        return bd, br

    nbD_cur = dict(nbD)
    nbR_cur = dict(nbR)
    nbD_cur[HUB] = sorted(dests, key=lambda w: D[HUB][w])
    nbR_cur[HUB] = sorted(dests, key=lambda w: lbR[HUB][w])

    def dfs(cur: int, b: float, d: float, r: float, s: int, depth: int) -> None:
        nonlocal nodes, timed_out
        if timed_out:
            return
        nodes += 1
        if time_limit is not None and (nodes & 1023) == 0 and \
                time.perf_counter() - t_start > time_limit:
            timed_out = True
            return
        if depth == N:
            st = pb.step(cur, b, HUB)
            if st is not None:
                arch.add(d + st[0], r + st[1], s + st[2], tuple(path))
            return
        # hijos factibles, ordenados por coste escalarizado (nearest-first)
        kids = []
        for v in dests:
            if visited[v]:
                continue
            st = pb.step(cur, b, v)
            if st is None:
                continue
            kids.append((st[0] / d0 + st[1] / r0 + 0.5 * st[2], v, st))
        kids.sort()
        for _, v, st in kids:
            nd, nr, ns = d + st[0], r + st[1], s + st[2]
            visited[v] = True
            bd, br = bound(v, N - depth - 1)
            if not arch.dominated(nd + bd, nr + br, ns):
                path.append(v)
                dfs(v, st[3], nd, nr, ns, depth + 1)
                path.pop()
            visited[v] = False
            if timed_out:
                return

    dfs(HUB, pb.Q, 0.0, 0.0, 0, 0)
    sols = arch.solutions()
    return {"front": [f for f, _ in sols], "tours": [t for _, t in sols],
            "nodes": nodes, "complete": not timed_out}
