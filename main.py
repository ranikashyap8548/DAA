"""Command-line entry point.  python main.py demo | plan | benchmark | generate"""
import argparse, os, csv
from courier.models import load_problem, save_problem
from courier.generator import generate
from courier.planner import plan_trip, plan_all_trips, format_report
from courier.knapsack import knapsack_1d_table
from courier import visualize as viz

OUT = "outputs"
DATASETS = {"small": (12, 6, 1, 30, 22), "medium": (60, 15, 2, 80, 60), "large": (300, 40, 3, 120, 90)}


def make_datasets():
    os.makedirs("data", exist_ok=True)
    for name, (np_, ns, seed, W, V) in DATASETS.items():
        save_problem(generate(np_, ns, seed, W, V), f"data/{name}.json")
    print("datasets written to data/")


def run_plan(path, route="nn", save=True, all_trips=False):
    p = load_problem(path); name = os.path.splitext(os.path.basename(path))[0]
    tp = plan_trip(p, route_method=route)
    rep = format_report(p, tp, f"TRIP PLAN: {name}")
    print(rep)
    if all_trips:
        trips, rest = plan_all_trips(p, route_method=route)
        print(f"\nAll-trips plan: {len(trips)} trips, undeliverable parcels: {len(rest)}")
        for i, t in enumerate(trips, 1):
            print(f"  trip {i}: {len(t.selected)} parcels, {len(t.route)} stops, length {t.length:.1f}, back at {t.return_time:.1f} h, late: {len(t.late)}")
    if save:
        os.makedirs(f"{OUT}/screenshots", exist_ok=True)
        open(f"{OUT}/report_{name}.txt", "w").write(rep)
        viz.plot_route(p, tp, f"{OUT}/screenshots/route_{name}.png")
        viz.plot_van(p, tp, f"{OUT}/screenshots/van_{name}.png")
        viz.terminal_screenshot(rep, f"{OUT}/screenshots/terminal_{name}.png", f"python main.py plan --data data/{name}.json")
        if name == "small":   # DP evidence: weight-only table over the first 10 candidates
            items = tp.sorted_parcels[:10]; W = p.vehicle.max_weight; T = knapsack_1d_table(items, W)
            with open(f"{OUT}/dp_table_small.csv", "w", newline="") as f:
                w = csv.writer(f); w.writerow(["item\\capacity"] + list(range(W + 1)))
                for i, row in enumerate(T): w.writerow(["none" if i == 0 else items[i - 1].id] + row)
    return p, tp


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["generate", "plan", "benchmark", "demo"])
    ap.add_argument("--data", default="data/small.json"); ap.add_argument("--route", choices=["nn", "2opt"], default="nn")
    ap.add_argument("--all-trips", action="store_true")
    a = ap.parse_args()
    if a.cmd == "generate": make_datasets()
    elif a.cmd == "plan": run_plan(a.data, a.route, all_trips=a.all_trips)
    elif a.cmd == "benchmark":
        from courier.benchmark import run_all; run_all(OUT)
    else:
        make_datasets()
        for n in DATASETS: run_plan(f"data/{n}.json", a.route, all_trips=(n != "small")); print()
        from courier.benchmark import run_all; run_all(OUT)
