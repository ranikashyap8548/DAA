"""Route (TSP) algorithms over a distance matrix; index 0 is the depot."""


def tour_length(t, d):
    return sum(d[t[i]][t[(i + 1) % len(t)]] for i in range(len(t)))


def nearest_neighbor(d, start=0):
    """Greedy O(n^2). No constant-factor guarantee in general (O(log n) worst-case ratio on metric TSP)."""
    n = len(d); tour = [start]; left = set(range(n)) - {start}
    while left:
        nxt = min(left, key=lambda j: d[tour[-1]][j]); tour.append(nxt); left.remove(nxt)
    return tour


def two_opt(tour, d):
    """Local search: reverse segments while that shortens the tour."""
    t = list(tour); n = len(t); improved = True
    while improved:
        improved = False
        for i in range(1, n - 1):
            for j in range(i + 1, n):
                a, b, c, e = t[i - 1], t[i], t[j], t[(j + 1) % n]
                if d[a][c] + d[b][e] < d[a][b] + d[c][e] - 1e-9:
                    t[i:j + 1] = reversed(t[i:j + 1]); improved = True
    return t


def mst_preorder(d):
    """MST + preorder walk: 2-approximation when distances obey the triangle inequality
    (true here since d comes from shortest paths)."""
    n = len(d); key = [float("inf")] * n; par = [-1] * n; done = [False] * n; key[0] = 0
    for _ in range(n):
        u = min((i for i in range(n) if not done[i]), key=lambda i: key[i]); done[u] = True
        for v in range(n):
            if not done[v] and d[u][v] < key[v]: key[v] = d[u][v]; par[v] = u
    ch = [[] for _ in range(n)]
    for v in range(1, n): ch[par[v]].append(v)
    out = []
    def walk(u):
        out.append(u)
        for c in sorted(ch[u], key=lambda c: d[u][c]): walk(c)
    walk(0)
    return out


def held_karp(d):
    """Exact DP O(2^n n^2); practical up to ~12-13 stops. Used as ground truth."""
    n = len(d); m = n - 1
    if m == 0: return [0], 0.0
    INF = float("inf"); F = 1 << m
    dp = [[INF] * m for _ in range(F)]; par = [[-1] * m for _ in range(F)]
    for j in range(m): dp[1 << j][j] = d[0][j + 1]
    for S in range(1, F):
        for j in range(m):
            c = dp[S][j]
            if c == INF: continue
            for k in range(m):
                if S >> k & 1: continue
                T = S | 1 << k; v = c + d[j + 1][k + 1]
                if v < dp[T][k]: dp[T][k] = v; par[T][k] = j
    S = F - 1; j = min(range(m), key=lambda j: dp[S][j] + d[j + 1][0]); best = dp[S][j] + d[j + 1][0]
    t = []
    while j >= 0:
        t.append(j + 1); pj = par[S][j]; S ^= 1 << j; j = pj
    return [0] + t[::-1], best
