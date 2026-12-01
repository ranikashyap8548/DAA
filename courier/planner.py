"""Integrated pipeline: sort -> must-ship -> DP knapsack -> Dijkstra -> TSP -> LIFO packing -> ETA check."""
import time
from dataclasses import dataclass, field
from .graph import Graph, reconstruct
from .sorting import merge_sort
from .knapsack import knapsack_2d, greedy_ratio
from .tsp import nearest_neighbor, two_opt, mst_preorder, held_karp, tour_length

SERVICE_TIME = 0.1      # hours spent at every stop
RESERVE = 0.5          # urgent parcels may reserve at most half of each capacity; DP optimises the rest
HK_LIMIT = 11           # max stops for exact Held-Karp


@dataclass
class TripPlan:
    start_time: float
    sorted_parcels: list
    must_ship: list
    dp_selected: list
    selected: list
    left: list
    dp_value: int
    greedy_value: int
    stops: list                 # node ids, stops[0] = depot
    dist: list                  # matrix over stops
    tours: dict                 # name -> (tour over stop indices, length)
    route_method: str
    route: list                 # node ids in visiting order, without return to depot
    full_path: list             # node ids along real roads, starts/ends at depot
    legs: list                  # (from_node, to_node, distance, path)
    length: float
    load_order: list            # parcels in loading sequence (first loaded = last delivered)
    etas: dict                  # node -> arrival hour
    late: list                  # (parcel, eta)
    return_time: float
    timings: dict = field(default_factory=dict)


def plan_trip(problem, parcels=None, urgent_hours=2.5, route_method="nn", start_time=0.0):
    parcels = list(problem.parcels if parcels is None else parcels)
    graph = Graph.from_problem(problem)
    veh, T = problem.vehicle, {}

    def timed(name, fn):
        t0 = time.perf_counter(); r = fn(); T[name] = time.perf_counter() - t0; return r

    # 1. prioritise (earliest deadline, then highest priority, then lightest)
    srt = timed("sorting", lambda: merge_sort(parcels, key=lambda p: p.sort_key()))

    # 2. urgent parcels are reserved first, in sorted order, up to RESERVE of each capacity
    must, cw, cv = [], 0, 0
    for p in srt:
        if p.deadline <= urgent_hours and cw + p.weight <= veh.max_weight * RESERVE and cv + p.volume <= veh.max_volume * RESERVE:
            must.append(p); cw += p.weight; cv += p.volume
    pool = [p for p in srt if p not in must]

    # 3. dynamic programming fills the remaining capacity optimally
    idx, val, _ = timed("knapsack_dp", lambda: knapsack_2d(pool, veh.max_weight - cw, veh.max_volume - cv))
    dp_sel = [pool[i] for i in idx]
    rw, rv = veh.max_weight - cw, veh.max_volume - cv
    gval = greedy_ratio(pool, rw, rv)[1] if rw > 0 and rv > 0 else 0
    selected = merge_sort(must + dp_sel, key=lambda p: p.sort_key())
    left = [p for p in srt if p not in selected]

    # 4. graph: Dijkstra from every stop that has to be visited
    stops = [problem.depot] + sorted({p.dest for p in selected} - {problem.depot})
    sp = timed("dijkstra", lambda: {s: graph.dijkstra(s) for s in stops})
    d = [[sp[a][0][b] for b in stops] for a in stops]

    # 5. route planning
    tours = {}
    nn = timed("nearest_neighbor", lambda: nearest_neighbor(d)); tours["nearest_neighbor"] = (nn, tour_length(nn, d))
    t2 = timed("two_opt", lambda: two_opt(nn, d)); tours["nn + 2-opt"] = (t2, tour_length(t2, d))
    mt = timed("mst_2approx", lambda: mst_preorder(d)); tours["mst_2approx"] = (mt, tour_length(mt, d))
    if len(stops) - 1 <= HK_LIMIT:
        ht, hl = timed("held_karp", lambda: held_karp(d)); tours["held_karp_optimal"] = (ht, hl)
    chosen = tours["nearest_neighbor" if route_method == "nn" else "nn + 2-opt"][0]
    order = [stops[i] for i in chosen]
    route = order[1:]
    legs, full, clock, etas = [], [problem.depot], start_time, {}
    cyc = order + [order[0]]
    for a, b in zip(cyc, cyc[1:]):
        path = reconstruct(sp[a][1], a, b) if a != b else [a]
        dist = sp[a][0][b]
        legs.append((a, b, dist, path)); full += path[1:]
        clock += dist / veh.speed
        if b != problem.depot:
            etas[b] = clock; clock += SERVICE_TIME
    length = sum(l[2] for l in legs)

    # 6. LIFO packing: deepest in the van = delivered last
    rank = {n: i for i, n in enumerate(route)}
    load = merge_sort(selected, key=lambda p: (-rank[p.dest], -p.weight))
    late = [(p, etas[p.dest]) for p in selected if etas[p.dest] > p.deadline]
    return TripPlan(start_time, srt, must, dp_sel, selected, left, val + sum(p.value for p in must), gval + sum(p.value for p in must),
                    stops, d, tours, route_method, route, full, legs, length, load, etas, late, clock, T)


def plan_all_trips(problem, **kw):
    """Repeat trips until every deliverable parcel is shipped."""
    remaining, trips, t = list(problem.parcels), [], 0.0
    while remaining:
        tp = plan_trip(problem, remaining, start_time=t, **kw)
        if not tp.selected:
            break                       # parcel larger than the van
        trips.append(tp); remaining = tp.left; t = tp.return_time
    return trips, remaining


def format_report(problem, tp, title="TRIP PLAN"):
    nm = lambda n: problem.nodes[n]["name"]
    L = [f"=== {title} ===",
         f"Vehicle capacity: {problem.vehicle.max_weight} kg / {problem.vehicle.max_volume} L   Parcels available: {len(tp.sorted_parcels)}",
         "", "[1] Top of priority queue (merge sort by deadline, -priority, weight)"]
    L += [f"    {p.id:<5} -> {nm(p.dest):<4} deadline {p.deadline:>4}h  prio {p.priority}  {p.weight:>2}kg {p.volume}L value {p.value}" for p in tp.sorted_parcels[:8]]
    L += ["", f"[2] Urgent parcels reserved first (deadline <= 2.5h): {[p.id for p in tp.must_ship]}",
          f"[3] DP knapsack added: {[p.id for p in tp.dp_selected]}",
          f"    total value  DP={tp.dp_value}  greedy-baseline={tp.greedy_value}",
          f"    load: {sum(p.weight for p in tp.selected)}/{problem.vehicle.max_weight} kg, {sum(p.volume for p in tp.selected)}/{problem.vehicle.max_volume} L,"
          f" {len(tp.selected)} parcels, {len(tp.left)} left for later",
          "", "[4] Route candidates (length over shortest-path distances)"]
    best = min(v[1] for v in tp.tours.values())
    for k, (t, l) in tp.tours.items():
        L.append(f"    {k:<20} {l:8.2f}  ({(l/best-1)*100:5.1f}% above best)")
    L += ["", f"[5] Final route ({'nearest neighbour' if tp.route_method=='nn' else 'NN + 2-opt'}): Depot -> " + " -> ".join(nm(n) for n in tp.route) + " -> Depot",
          f"    total length {tp.length:.2f}   return at {tp.return_time:.2f} h"]
    for a, b, dd, path in tp.legs:
        L.append(f"    {nm(a):>5} -> {nm(b):<5} {dd:7.2f}  via {'-'.join(nm(x) for x in path)}")
    L += ["", "[6] Loading order (first loaded = deepest = delivered last)"]
    L.append("    " + ", ".join(f"{p.id}({nm(p.dest)})" for p in tp.load_order))
    L += ["", "[7] Delivery ETAs: " + ", ".join(f"{nm(n)} {t:.2f}h" for n, t in tp.etas.items()),
          f"    deadline misses: {[(p.id, round(t, 2)) for p, t in tp.late] or 'none'}",
          "", "[8] Step runtimes (ms): " + ", ".join(f"{k} {v*1000:.2f}" for k, v in tp.timings.items())]
    return "\n".join(L)
