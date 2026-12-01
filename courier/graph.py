"""Graph representation and shortest paths."""
import heapq


class Graph:
    """Undirected weighted graph stored as an adjacency list: {u: [(v, w), ...]}."""

    def __init__(self, n):
        self.n = n
        self.adj = {i: [] for i in range(n)}

    @classmethod
    def from_problem(cls, p):
        g = cls(len(p.nodes))
        for u, v, w in p.edges:
            g.adj[u].append((v, w)); g.adj[v].append((u, w))
        return g

    def dijkstra(self, src):
        """Binary-heap Dijkstra, O((V+E) log V). Returns (dist, prev)."""
        dist = {i: float("inf") for i in range(self.n)}; prev = {}
        dist[src] = 0.0; pq = [(0.0, src)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]: continue
            for v, w in self.adj[u]:
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd; prev[v] = u; heapq.heappush(pq, (nd, v))
        return dist, prev

    def floyd_warshall(self):
        """All-pairs O(V^3); benchmarked against repeated Dijkstra."""
        INF = float("inf")
        D = [[0 if i == j else INF for j in range(self.n)] for i in range(self.n)]
        for u in self.adj:
            for v, w in self.adj[u]: D[u][v] = min(D[u][v], w)
        for k in range(self.n):
            Dk = D[k]
            for i in range(self.n):
                dik = D[i][k]
                if dik == INF: continue
                Di = D[i]
                for j in range(self.n):
                    if dik + Dk[j] < Di[j]: Di[j] = dik + Dk[j]
        return D


def reconstruct(prev, src, dst):
    path = [dst]
    while path[-1] != src:
        path.append(prev[path[-1]])
    return path[::-1]
