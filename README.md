# Intelligent Courier Planning System

A Python prototype that, given parcels and a road network, **prioritises parcels (sorting), picks the best load for one trip (dynamic programming), computes shortest paths (Dijkstra), plans the visiting order (nearest-neighbour TSP + approximation/exact comparisons), builds a LIFO packing plan**, and benchmarks every step.

## Quick start
```bash
pip install -r requirements.txt          # numpy, matplotlib
python main.py demo                      # generates datasets, plans small/medium/large, runs benchmarks, saves all outputs
python main.py plan --data data/small.json            # one plan, printed to the terminal
python main.py plan --data data/medium.json --route 2opt --all-trips
python main.py benchmark                 # charts + CSVs in outputs/
python tests/test_all.py                 # correctness tests (pytest also works)
```
Python 3.9+. Everything is deterministic (fixed seeds).

## Project layout
| Path | Purpose |
|---|---|
| `courier/models.py` | Parcel / Vehicle / Problem, JSON load and save |
| `courier/generator.py` | Reproducible dataset generator (graph = MST + 3-nearest roads) |
| `courier/sorting.py` | merge, quick, heap, insertion sort (compared in benchmarks) |
| `courier/knapsack.py` | 2-D DP knapsack (weight and volume), greedy baseline, brute force for tests |
| `courier/graph.py` | Adjacency-list graph, heap Dijkstra, Floyd-Warshall, path reconstruction |
| `courier/tsp.py` | Nearest neighbour, 2-opt, MST 2-approximation, Held-Karp exact DP |
| `courier/planner.py` | The integrated pipeline, multi-trip planning, text report |
| `courier/benchmark.py` | Runtime and quality experiments, charts |
| `courier/visualize.py` | Route map, van layout, terminal screenshots |
| `data/` | `small.json` (12 parcels), `medium.json` (60), `large.json` (300) |
| `docs/design.md` | Phase 1 design |
| `docs/report.md` | Phases 2 to 5: results, evidence, optimisation comments |
| `outputs/` | Reports, DP table CSV, charts, screenshots (produced by `python main.py demo`) |

## Pipeline
1. **Sort** parcels with merge sort on (deadline, -priority, weight).
2. **Reserve** urgent parcels (deadline <= 2.5 h) in that order, up to 50% of each capacity.
3. **DP knapsack** chooses the remaining parcels to maximise value under weight and volume limits.
4. **Dijkstra** from the depot and each needed stop gives true road distances.
5. **Route**: nearest neighbour (default, as required); 2-opt, MST 2-approximation and Held-Karp (up to 11 stops) are computed for comparison. `--route 2opt` uses the refined tour.
6. **Pack** in LIFO order (last stop deepest). **ETAs** are checked against deadlines.
7. `--all-trips` repeats the pipeline until every parcel is shipped.

Dataset format is documented at the top of `courier/models.py`.
