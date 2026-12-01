# Phases 2 to 5: Implementation, Results and Evaluation

All numbers come from `python main.py demo` (outputs in `outputs/`).

## Phase 2: Prioritisation and box filling
**Sorting.** Parcels are ordered by (deadline, -priority, weight) with merge sort. In `outputs/runtime_sorting.csv` all O(n log n) sorts are within a small factor of each other and insertion sort grows quadratically (it is dropped above 2000 items), so merge sort is used for stability and predictable worst case. Python's built-in Timsort is faster in practice, but the project implements the algorithms by hand; tests assert that merge, quick and heap sort give the same order as `sorted`.

**Dynamic programming.** `dp[w][v]` holds the best value with w kg and v L used. The full weight-only table for the small dataset is in `outputs/dp_table_small.csv`.

Result on `small.json` (capacity 30 kg / 22 L):
- Urgent parcels reserved: P9, P4. DP added P1, P6, P5.
- Total value 222 (greedy baseline 222), load 30/30 kg and 22/22 L, 7 parcels left for the next trip.
- Tests compare the DP value with exhaustive search on 6 random instances: equal every time.

On larger sets the DP beats the greedy heuristic (medium 777 vs 776, large 1716 vs 1696; at full capacity with 800 candidates 2586 vs 2363). Screenshots: `outputs/screenshots/terminal_*.png`, `van_*.png`.

## Phase 3: Route maker and graph processing
The graph is an adjacency list. Dijkstra runs from the depot and each stop; legs are expanded to real road paths (for example `C2-C3-C1` when the direct road is longer). The nearest-neighbour tour is the final route.

| Dataset | Stops | Nearest neighbour | NN + 2-opt | MST 2-approx | Optimal (Held-Karp) |
|---|---|---|---|---|---|
| small | 3 | 210.09 | 207.33 | 210.09 | 207.33 |
| medium | 11 | 510.70 | 439.84 | 466.23 | 420.20 |
| large | 20 | 665.68 | 629.16 | 649.95 | not computed (>11 stops) |

Over 30 random 9-stop instances (`outputs/charts/route_quality.png`): NN averages 1.081x optimal (worst 1.273), 2-opt 1.003x (worst 1.036), MST 1.112x (worst 1.239), consistent with the 2x guarantee for the MST method. Route maps: `outputs/screenshots/route_*.png`.

## Phase 4: Performance testing
Datasets: small (12 parcels), medium (60), large (300), plus synthetic scaling from 20 to 800 parcels. Charts in `outputs/charts/`:
`runtime_pipeline.png`, `runtime_sorting.png`, `runtime_shortest_path.png`, `runtime_knapsack.png`, `route_quality.png`. Raw data: `runtime_pipeline.csv`, `runtime_sorting.csv`, `benchmark_summary.txt`.

Correctness evidence (`tests/test_all.py`, 5 tests passing): sorting equals `sorted`; DP equals brute force; Dijkstra equals Floyd-Warshall for every pair; tour validity, 2-opt never worse than NN, MST within 2x optimal; capacity never exceeded and multi-trip planning ships every parcel.

Observations:
- Every step stays under a few milliseconds up to 800 parcels. Sorting and Dijkstra grow roughly linearly with input; route heuristics are negligible.
- The knapsack DP dominates at full capacity (about 45 ms for 1600 candidates vs under 1 ms for greedy) because cost is n x W x V. It scales linearly in n but with a large constant.
- Held-Karp is exact but exponential (2.2 ms at 10 stops, impractical past about 13).
- Repeated heap Dijkstra beats Floyd-Warshall on these sparse graphs, and only the needed stops are processed.

## Optimisation comments
1. Use 2-opt (`--route 2opt`) by default; it costs microseconds and cut medium-route length by about 14%.
2. Bound DP memory with a bitset or divide-and-conquer reconstruction, or scale capacities, if the van or item counts grow.
3. Cache distance matrices between trips instead of re-running Dijkstra.
4. Make routing deadline-aware (time-window TSP or insertion heuristics). Currently medium and large plans miss many deadlines (13 and 25 late parcels in the first trip) because the route is chosen for distance only.
5. Use Or-opt or Lin-Kernighan for large stop counts and a real 3-D bin-packing step for the physical layout.

## Phase 5: Demonstration and limitations
Run `python main.py demo` and open `outputs/screenshots/`. Limitations: one vehicle, 2-D load model (weight, volume, no shape), urgent reservation capped at 50% of capacity so urgent parcels can still be late, synthetic data only. The terminal screenshots are rendered from the program output; replace them with real screenshots of your own run if the submission requires it.
