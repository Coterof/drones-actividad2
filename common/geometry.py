"""Geometría computacional (Tema 7): orientación, intersección de segmentos,
punto en polígono, envolvente convexa y grafo de visibilidad.

Todos los polígonos no-fly son CONVEXOS. Los vértices de cada polígono se
inflan un poco hacia fuera para usarlos como puntos de paso (waypoints) sin
que el camino roce el polígono.
"""
from __future__ import annotations

import heapq
import math

EPS = 1e-9
Point = tuple[float, float]


def orient(a: Point, b: Point, c: Point) -> float:
    """Producto vectorial (b-a)x(c-a): >0 giro a izquierda, <0 derecha, 0 colineal."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def segments_properly_intersect(p1: Point, p2: Point, q1: Point, q2: Point) -> bool:
    """True si los segmentos p1p2 y q1q2 se cruzan en un punto interior de ambos.

    Test de las cuatro orientaciones: los extremos de cada segmento deben
    quedar estrictamente a lados opuestos del otro.
    """
    d1 = orient(q1, q2, p1)
    d2 = orient(q1, q2, p2)
    d3 = orient(p1, p2, q1)
    d4 = orient(p1, p2, q2)
    return ((d1 > EPS and d2 < -EPS) or (d1 < -EPS and d2 > EPS)) and \
           ((d3 > EPS and d4 < -EPS) or (d3 < -EPS and d4 > EPS))


def point_in_polygon(pt: Point, poly: list[Point]) -> bool:
    """Test del rayo (par/impar). Cuenta los lados que cruza un rayo horizontal."""
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xin = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if xin > x:
                inside = not inside
    return inside


def segment_hits_polygon(p: Point, q: Point, poly: list[Point]) -> bool:
    """True si el segmento pq atraviesa el interior del polígono convexo `poly`."""
    n = len(poly)
    for i in range(n):
        if segments_properly_intersect(p, q, poly[i], poly[(i + 1) % n]):
            return True
    # Sin cruces propios: solo puede estar dentro si algún punto interior lo está.
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    return point_in_polygon(mid, poly) or point_in_polygon(p, poly) or point_in_polygon(q, poly)


def segment_blocked(p: Point, q: Point, polygons: list[list[Point]]) -> bool:
    return any(segment_hits_polygon(p, q, poly) for poly in polygons)


def convex_hull(points: list[Point]) -> list[int]:
    """Envolvente convexa (cadena monótona de Andrew), O(n log n).

    Devuelve los ÍNDICES de los puntos del hull en sentido antihorario.
    """
    idx = sorted(range(len(points)), key=lambda i: points[i])
    if len(idx) <= 2:
        return idx
    lower: list[int] = []
    for i in idx:
        while len(lower) >= 2 and orient(points[lower[-2]], points[lower[-1]], points[i]) <= 0:
            lower.pop()
        lower.append(i)
    upper: list[int] = []
    for i in reversed(idx):
        while len(upper) >= 2 and orient(points[upper[-2]], points[upper[-1]], points[i]) <= 0:
            upper.pop()
        upper.append(i)
    return lower[:-1] + upper[:-1]


def inflate_polygon(poly: list[Point], margin: float) -> list[Point]:
    """Aleja cada vértice del centroide `margin` unidades (polígono convexo)."""
    cx = sum(p[0] for p in poly) / len(poly)
    cy = sum(p[1] for p in poly) / len(poly)
    out = []
    for x, y in poly:
        dx, dy = x - cx, y - cy
        L = math.hypot(dx, dy) or 1.0
        out.append((x + margin * dx / L, y + margin * dy / L))
    return out


def dist(a: Point, b: Point) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


class VisibilityGraph:
    """Grafo de visibilidad: nodos = puntos clave + vértices inflados de los
    polígonos; arista (u,v) si el segmento uv no atraviesa ningún polígono.
    """

    def __init__(self, key_points: list[Point], polygons: list[list[Point]], margin: float = 0.05):
        self.key_points = key_points
        self.polygons = polygons
        self.nodes: list[Point] = list(key_points)
        for poly in polygons:
            self.nodes.extend(inflate_polygon(poly, margin))
        V = len(self.nodes)
        self.adj: list[list[int]] = [[] for _ in range(V)]
        for i in range(V):
            for j in range(i + 1, V):
                if not segment_blocked(self.nodes[i], self.nodes[j], polygons):
                    self.adj[i].append(j)
                    self.adj[j].append(i)

    def shortest_paths_from(self, src: int) -> tuple[list[float], list[int]]:
        """Dijkstra por distancia euclídea desde `src`."""
        V = len(self.nodes)
        d = [math.inf] * V
        prev = [-1] * V
        d[src] = 0.0
        pq = [(0.0, src)]
        while pq:
            du, u = heapq.heappop(pq)
            if du > d[u]:
                continue
            for v in self.adj[u]:
                nd = du + dist(self.nodes[u], self.nodes[v])
                if nd < d[v] - 1e-12:
                    d[v] = nd
                    prev[v] = u
                    heapq.heappush(pq, (nd, v))
        return d, prev

    def path(self, prev: list[int], dst: int) -> list[int]:
        out = [dst]
        while prev[out[-1]] != -1:
            out.append(prev[out[-1]])
        return out[::-1]
