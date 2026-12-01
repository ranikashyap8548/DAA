"""Runtime and quality experiments; writes CSVs and PNG charts."""
import csv, os, random, time, statistics
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .generator import generate
from .planner import plan_trip
from .sorting import ALGORITHMS
from .graph import Graph
from .tsp import nearest_neighbor, two_opt, mst_preorder, held_karp, tour_length

SIZES = [(20, 6), (50, 10), (100, 20), (200, 40), (400, 80), (800, 150)]


def best_of(fn, rep=3):
    ts = []
    for _ in range(rep):
        t0 = time.perf_counter(); fn(); ts.append(time.perf_counter() - t0)
    return min(ts)


def pipeline_scaling(out):
    rows = []
    for n, s in SIZES:
        p = generate(n, s, seed=5, max_weight=100, max_volume=80)
        runs = [plan_trip(p).timings for _ in range(3)]
        row = {"parcels": n, "nodes": s + 1}
        for k in runs[0]: row[k] = min(r[k] for r in runs)
        rows.append(row)
    keys = sorted({k for r in rows for k in r if k not in ("parcels", "nodes")})
    with open(f"{out}/runtime_pipeline.csv", "w", newline="") as f:
        w = csv.DictWriter(f, ["parcels", "nodes"] + keys); w.writeheader(); [w.writerow(r) for r in rows]
    fig, ax = plt.subplots(figsize=(8, 5))
    for k in keys:
        pts = [(r["parcels"], r[k] * 1000) for r in rows if k in r]
        ax.plot(*zip(*pts), marker="o", label=k)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("number of parcels (stops grow too)"); ax.set_ylabel("time (ms, best of 3)")
    ax.set_title("Pipeline step runtimes vs input size"); ax.legend(fontsize=8); ax.grid(alpha=.3, which="both")
    fig.tight_layout(); fig.savefig(f"{out}/charts/runtime_pipeline.png", dpi=130); plt.close(fig)
    return rows


def sorting_comparison(out):
    R = random.Random(9); sizes = [100, 500, 1000, 2000, 4000]; res = {k: [] for k in ALGORITHMS}
    for n in sizes:
        data = [generate(1, 3, seed=1).parcels[0].__class__(f"P{i}", 1, 1, 1, R.randint(1, 5), round(R.uniform(1, 12), 1)) for i in range(n)]
        key = lambda p: p.sort_key()
        ref = sorted(data, key=key)
        for name, fn in ALGORITHMS.items():
            if name == "insertion" and n > 2000: res[name].append(None); continue
            res[name].append(best_of(lambda: fn(data, key=key), 2) * 1000)
            if name in ("merge", "heap", "quick"):
                assert [key(x) for x in fn(data, key=key)] == [key(x) for x in ref], name
    with open(f"{out}/runtime_sorting.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["n"] + list(res))
        for i, n in enumerate(sizes): w.writerow([n] + [res[k][i] for k in res])
    fig, ax = plt.subplots(figsize=(8, 5))
    for k, v in res.items():
        pts = [(n, t) for n, t in zip(sizes, v) if t is not None]; ax.plot(*zip(*pts), marker="o", label=k)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("parcels"); ax.set_ylabel("time (ms)"); ax.set_title("Sorting algorithms")
    ax.legend(); ax.grid(alpha=.3, which="both"); fig.tight_layout(); fig.savefig(f"{out}/charts/runtime_sorting.png", dpi=130); plt.close(fig)
    return sizes, res


def shortest_path_comparison(out):
    sizes = [20, 40, 80, 120, 160]; dj, fw = [], []
    for s in sizes:
        g = Graph.from_problem(generate(5, s, seed=2))
        dj.append(best_of(lambda: [g.dijkstra(i) for i in range(g.n)], 2) * 1000)
        fw.append(best_of(g.floyd_warshall, 1) * 1000)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(sizes, dj, marker="o", label="Dijkstra from every node (heap)"); ax.plot(sizes, fw, marker="s", label="Floyd-Warshall")
    ax.set_xlabel("graph nodes"); ax.set_ylabel("all-pairs time (ms)"); ax.set_title("All-pairs shortest paths"); ax.legend(); ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(f"{out}/charts/runtime_shortest_path.png", dpi=130); plt.close(fig)
    return sizes, dj, fw


def route_quality(out, trials=30):
    """Ratio to the exact Held-Karp optimum on random instances with 9 stops."""
    ratios = {"nearest_neighbor": [], "nn + 2-opt": [], "mst_2approx": []}
    for seed in range(trials):
        p = generate(1, 9, seed=100 + seed); g = Graph.from_problem(p)
        sp = [g.dijkstra(i)[0] for i in range(g.n)]; d = [[sp[a][b] for b in range(g.n)] for a in range(g.n)]
        opt = held_karp(d)[1]; nn = nearest_neighbor(d)
        for k, t in (("nearest_neighbor", nn), ("nn + 2-opt", two_opt(nn, d)), ("mst_2approx", mst_preorder(d))):
            ratios[k].append(tour_length(t, d) / opt)
    fig, ax = plt.subplots(figsize=(7, 4.5)); ks = list(ratios)
    ax.bar(ks, [statistics.mean(ratios[k]) for k in ks], yerr=[[0] * 3, [max(ratios[k]) - statistics.mean(ratios[k]) for k in ks]], color="#1d6f5f", capsize=5)
    ax.axhline(1, color="k", lw=1); ax.set_ylim(.95, max(max(v) for v in ratios.values()) * 1.04)
    ax.set_ylabel("length / optimal (mean, bar to worst)"); ax.set_title(f"Route quality vs Held-Karp ({trials} instances, 9 stops)")
    fig.tight_layout(); fig.savefig(f"{out}/charts/route_quality.png", dpi=130); plt.close(fig)
    return {k: (statistics.mean(v), max(v)) for k, v in ratios.items()}


def knapsack_scaling(out):
    """DP vs greedy at fixed full capacity (100 kg / 80 L); shows time and value gap."""
    from .knapsack import knapsack_2d, greedy_ratio
    ns = [50, 100, 200, 400, 800, 1600]; td, tg, gap = [], [], []
    for n in ns:
        items = generate(n, 30, seed=8).parcels
        td.append(best_of(lambda: knapsack_2d(items, 100, 80), 2) * 1000)
        tg.append(best_of(lambda: greedy_ratio(items, 100, 80), 2) * 1000)
        gap.append((knapsack_2d(items, 100, 80)[1], greedy_ratio(items, 100, 80)[1]))
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(ns, td, marker="o", label="2-D DP knapsack (numpy)"); ax.plot(ns, tg, marker="s", label="greedy ratio heuristic")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("candidate parcels"); ax.set_ylabel("time (ms)")
    ax.set_title("Knapsack: DP vs greedy (capacity 100 kg / 80 L)"); ax.legend(); ax.grid(alpha=.3, which="both")
    fig.tight_layout(); fig.savefig(f"{out}/charts/runtime_knapsack.png", dpi=130); plt.close(fig)
    return list(zip(ns, td, tg, gap))


def run_all(out="outputs"):
    os.makedirs(f"{out}/charts", exist_ok=True)
    rows = pipeline_scaling(out); sz, sres = sorting_comparison(out); shortest_path_comparison(out); q = route_quality(out); ks = knapsack_scaling(out)
    lines = ["Pipeline runtimes (ms, best of 3):", f"{'parcels':>8}{'nodes':>7}" + "".join(f"{k:>18}" for k in rows[0] if k not in ('parcels', 'nodes'))]
    for r in rows: lines.append(f"{r['parcels']:>8}{r['nodes']:>7}" + "".join(f"{r.get(k, float('nan'))*1000:>18.3f}" for k in rows[0] if k not in ('parcels', 'nodes')))
    lines += ["", "Knapsack at fixed capacity (n, DP ms, greedy ms, DP value, greedy value):"] + [f"  {n:>5} {a:9.2f} {b:7.3f}   {g[0]} vs {g[1]}" for n, a, b, g in ks]
    lines += ["", "Route quality (mean ratio to optimal, worst):"] + [f"  {k:<18}{m:.3f}  {w:.3f}" for k, (m, w) in q.items()]
    txt = "\n".join(lines); print(txt); open(f"{out}/benchmark_summary.txt", "w").write(txt)
    from .visualize import terminal_screenshot
    terminal_screenshot(txt, f"{out}/screenshots/terminal_benchmark.png", "python main.py benchmark")
