import random, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from courier.generator import generate
from courier.sorting import ALGORITHMS
from courier.knapsack import knapsack_2d, brute_force
from courier.graph import Graph, reconstruct
from courier.tsp import held_karp, nearest_neighbor, two_opt, mst_preorder, tour_length
from courier.planner import plan_trip, plan_all_trips


def test_sorting_matches_python():
    p = generate(200, 5, seed=3).parcels
    ref = [x.sort_key() for x in sorted(p, key=lambda x: x.sort_key())]
    for name, fn in ALGORITHMS.items():
        assert [x.sort_key() for x in fn(p, key=lambda x: x.sort_key())] == ref, name


def test_knapsack_optimal_vs_bruteforce():
    for seed in range(6):
        items = generate(13, 4, seed=seed).parcels
        idx, val, _ = knapsack_2d(items, 25, 18)
        assert val == brute_force(items, 25, 18)
        assert sum(items[i].weight for i in idx) <= 25 and sum(items[i].volume for i in idx) <= 18
        assert sum(items[i].value for i in idx) == val


def test_dijkstra_equals_floyd():
    g = Graph.from_problem(generate(5, 25, seed=4)); fw = g.floyd_warshall()
    for s in range(g.n):
        d, prev = g.dijkstra(s)
        for t in range(g.n):
            assert abs(d[t] - fw[s][t]) < 1e-6
        p = reconstruct(prev, s, g.n - 1)
        assert p[0] == s and p[-1] == g.n - 1


def test_tsp_bounds():
    for seed in range(8):
        g = Graph.from_problem(generate(1, 8, seed=seed)); sp = [g.dijkstra(i)[0] for i in range(g.n)]
        d = [[sp[a][b] for b in range(g.n)] for a in range(g.n)]
        opt = held_karp(d)[1]; nn = nearest_neighbor(d)
        assert tour_length(nn, d) >= opt - 1e-9
        assert tour_length(two_opt(nn, d), d) <= tour_length(nn, d) + 1e-9
        assert tour_length(mst_preorder(d), d) <= 2 * opt + 1e-9          # 2-approximation guarantee
        assert sorted(nn) == list(range(g.n))


def test_plan_respects_capacity_and_covers_all():
    p = generate(80, 12, seed=7, max_weight=60, max_volume=45)
    tp = plan_trip(p)
    assert sum(x.weight for x in tp.selected) <= 60 and sum(x.volume for x in tp.selected) <= 45
    assert set(x.dest for x in tp.selected) == set(tp.route)
    assert tp.dp_value >= tp.greedy_value
    trips, rest = plan_all_trips(p)
    assert not rest and sum(len(t.selected) for t in trips) == 80


if __name__ == "__main__":      # run without pytest:  python tests/test_all.py
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("PASS", n)
