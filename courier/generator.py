"""Reproducible synthetic dataset generator."""
import math, random
from .models import Parcel, Vehicle, Problem


def generate(n_parcels, n_stops, seed=1, max_weight=None, max_volume=None):
    R = random.Random(seed)
    nodes = [{"id": 0, "name": "Depot", "x": 50.0, "y": 50.0}]
    for i in range(1, n_stops + 1):
        nodes.append({"id": i, "name": f"C{i}", "x": round(R.uniform(2, 98), 1), "y": round(R.uniform(2, 98), 1)})
    eu = lambda a, b: math.hypot(nodes[a]["x"] - nodes[b]["x"], nodes[a]["y"] - nodes[b]["y"])
    n = len(nodes)
    edges = {}
    def add(a, b):
        k = (min(a, b), max(a, b))
        if k not in edges:
            edges[k] = round(eu(a, b) * R.uniform(1.0, 1.35), 2)   # road is longer than straight line
    # Prim MST guarantees connectivity, then k-nearest edges add alternative roads
    in_t, best = {0}, {i: (eu(0, i), 0) for i in range(1, n)}
    while len(in_t) < n:
        u = min(best, key=lambda i: best[i][0]); add(u, best[u][1]); in_t.add(u); del best[u]
        for v in best:
            if eu(u, v) < best[v][0]: best[v] = (eu(u, v), u)
    for i in range(n):
        for j in sorted((j for j in range(n) if j != i), key=lambda j: eu(i, j))[:3]:
            add(i, j)
    parcels = [Parcel(f"P{i+1}", R.randint(1, n_stops), R.randint(1, 9), R.randint(1, 7),
                      R.randint(1, 5), round(R.uniform(1, 12), 1)) for i in range(n_parcels)]
    W = max_weight or max(40, int(sum(p.weight for p in parcels) * 0.35))
    V = max_volume or max(30, int(sum(p.volume for p in parcels) * 0.35))
    return Problem(Vehicle(W, V, 30.0), 0, nodes, [(a, b, w) for (a, b), w in sorted(edges.items())], parcels)
