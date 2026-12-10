"""Modelo del problema: instancia JSON -> matrices de tramos y decodificador.

Nodos clave: 0 = hub, 1..N = destinos, N+1..N+S = estaciones de recarga.
Cada tramo (u,v) entre nodos clave es el camino más corto (por distancia) del
grafo de visibilidad, por lo que NUNCA cruza una zona no-fly. Su peso es un
vector w = <distancia, riesgo, consumo> (el consumo depende del sentido por el
viento, así que el grafo es dirigido).

Una ruta es una permutación de los destinos. Su evaluación (decodificador)
inserta paradas de recarga con la regla "perezosa": solo se recarga cuando la
batería no basta para llegar al siguiente destino y todavía poder alcanzar
una estación desde él.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field

from .geometry import VisibilityGraph, dist

HUB = 0


def edge_risk(p, q, sensitive) -> float:
    """Riesgo de un segmento: integral (regla del punto medio, 8 muestras) de
    la densidad de riesgo, suma de gaussianas centradas en zonas sensibles."""
    L = dist(p, q)
    if L == 0:
        return 0.0
    k = 8
    acc = 0.0
    for i in range(k):
        t = (i + 0.5) / k
        x = p[0] + t * (q[0] - p[0])
        y = p[1] + t * (q[1] - p[1])
        for z in sensitive:
            d2 = (x - z["c"][0]) ** 2 + (y - z["c"][1]) ** 2
            acc += z["w"] * math.exp(-d2 / (2 * z["sigma"] ** 2))
    return acc / k * L


def edge_energy(p, q, wind, k_wind) -> float:
    """Consumo de batería: distancia * (1 + k*cos(ángulo rumbo-viento)).
    Volar contra el viento (cos>0) consume más."""
    L = dist(p, q)
    if L == 0:
        return 0.0
    cos = ((q[0] - p[0]) * wind[0] + (q[1] - p[1]) * wind[1]) / (L * math.hypot(*wind))
    return L * (1.0 + k_wind * (-cos))


@dataclass
class Problem:
    name: str
    N: int
    S: int
    Q: float
    key_points: list
    polygons: list
    sensitive: list
    D: list = field(repr=False)          # D[u][v] distancia del tramo
    R: list = field(repr=False)          # riesgo
    E: list = field(repr=False)          # consumo
    paths: list = field(repr=False)      # paths[u][v] lista de puntos (waypoints)
    res: list = field(repr=False)        # res[v] = min_s E[v][s] (reserva)
    detour: list = field(repr=False)     # detour[u][v] = [(d, r, s)] por distancia
    lbR: list = field(repr=False)        # cota inferior de riesgo por tramo
    stations: list = field(default_factory=list)

    @property
    def dests(self) -> range:
        return range(1, self.N + 1)

    # ---- decodificador ---------------------------------------------------
    def step(self, cur: int, b: float, v: int):
        """Mueve de `cur` a `v` con batería `b`. Devuelve (dD, dR, dS, b') o None."""
        need = self.E[cur][v]
        if b >= need + self.res[v] - 1e-9:
            return self.D[cur][v], self.R[cur][v], 0, b - need
        E = self.E
        for dsum, rsum, s in self.detour[cur][v]:
            if b >= E[cur][s] - 1e-9:
                return dsum, rsum, 1, self.Q - E[s][v]
        return None

    def evaluate(self, perm):
        """f = (distancia, riesgo, recargas) de hub -> perm -> hub, o None."""
        cur, b = HUB, self.Q
        D = R = 0.0
        S = 0
        for v in perm:
            r = self.step(cur, b, v)
            if r is None:
                return None
            D += r[0]; R += r[1]; S += r[2]; b = r[3]; cur = v
        r = self.step(cur, b, HUB)
        if r is None:
            return None
        return (D + r[0], R + r[1], S + r[2])

    def expand_route(self, perm):
        """Lista de puntos (x,y) de la ruta completa, para dibujar/validar."""
        pts = [self.key_points[HUB]]
        cur, b = HUB, self.Q
        for v in list(perm) + [HUB]:
            need = self.E[cur][v]
            if b >= need + self.res[v] - 1e-9:
                pts += self.paths[cur][v][1:]
                b -= need
            else:
                for dsum, rsum, s in self.detour[cur][v]:
                    if b >= self.E[cur][s] - 1e-9:
                        pts += self.paths[cur][s][1:] + self.paths[s][v][1:]
                        b = self.Q - self.E[s][v]
                        break
            cur = v
        return pts


def load_problem(path: str) -> Problem:
    with open(path, encoding="utf-8") as fh:
        inst = json.load(fh)
    return build_problem(inst)


def build_problem(inst: dict) -> Problem:
    hub = tuple(inst["hub"])
    dests = [tuple(p) for p in inst["destinations"]]
    stations = [tuple(p) for p in inst["stations"]]
    polygons = [[tuple(p) for p in poly] for poly in inst["polygons"]]
    sensitive = inst["sensitive"]
    wind, kw, Q = inst["wind"], inst["k_wind"], inst["battery"]
    key = [hub] + dests + stations
    K = len(key)
    N, S = len(dests), len(stations)

    vg = VisibilityGraph(key, polygons)
    D = [[0.0] * K for _ in range(K)]
    R = [[0.0] * K for _ in range(K)]
    E = [[0.0] * K for _ in range(K)]
    paths = [[None] * K for _ in range(K)]
    for u in range(K):
        d, prev = vg.shortest_paths_from(u)
        for v in range(K):
            if u == v:
                paths[u][v] = [key[u]]
                continue
            nodes = vg.path(prev, v)
            pts = [vg.nodes[i] for i in nodes]
            paths[u][v] = pts
            D[u][v] = d[v]
            R[u][v] = sum(edge_risk(pts[i], pts[i + 1], sensitive) for i in range(len(pts) - 1))
            E[u][v] = sum(edge_energy(pts[i], pts[i + 1], wind, kw) for i in range(len(pts) - 1))

    st = list(range(N + 1, N + S + 1))
    res = [0.0] * K
    for v in range(K):
        res[v] = 0.0 if v == HUB else min(E[v][s] for s in st)
    detour = [[[] for _ in range(K)] for _ in range(K)]
    lbR = [[0.0] * K for _ in range(K)]
    for u in range(K):
        for v in range(K):
            if u == v:
                continue
            opts = []
            for s in st:
                if s in (u, v):
                    continue
                if Q >= E[s][v] + res[v] - 1e-9:
                    opts.append((D[u][s] + D[s][v], R[u][s] + R[s][v], s))
            opts.sort()
            detour[u][v] = opts
            allr = [R[u][s] + R[s][v] for s in st if s not in (u, v)]
            lbR[u][v] = min([R[u][v]] + allr)
    return Problem(inst.get("name", "inst"), N, S, Q, key, polygons, sensitive,
                   D, R, E, paths, res, detour, lbR, st)
