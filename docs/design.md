# Phase 1: Problem Design and Planning

## Problem
A courier van starts at a depot with a set of waiting parcels, each for a customer on a road network. The van has limited weight and volume. For one trip we must decide **which parcels to load**, **in which order to visit customers**, **which roads to drive**, and **how to arrange the load** so the first delivery is the easiest to reach.

## Data design
| Entity | Attributes |
|---|---|
| Parcel | id, destination node, weight (kg), volume (L), priority 1-5, deadline (hours from start) |
| Vehicle | max weight, max volume, speed |
| Node | id, name, x, y (node 0 is the depot) |
| Edge | undirected road (u, v, length), always >= straight-line distance |

Derived: `value = 10 x priority + max(0, 12 - deadline)`, so important and urgent parcels are worth more.
Storage: JSON dataset; in memory, the graph is an adjacency list `{u: [(v, w)]}` (sparse roads, O((V+E) log V) Dijkstra).

## Algorithm selection
| Need | Algorithm | Why |
|---|---|---|
| Prioritise parcels | Merge sort (benchmarked against quick, heap, insertion) | Stable, O(n log n) worst case, tuple keys give multi-criteria order |
| Choose load | 2-D 0/1 knapsack DP | Two capacities (weight, volume) and integer sizes; exact optimum, O(n W V) |
| Road distances | Dijkstra with binary heap | Non-negative weights, sparse graph; only needed from the stops, not all pairs |
| Visiting order | Nearest neighbour (required), 2-opt, MST 2-approximation, Held-Karp | TSP is NP-hard; heuristics are fast, Held-Karp gives ground truth for small cases |
| Packing | LIFO ordering by reverse route | Simple, no re-handling at the door |

## How the parts work together
```
parcels --merge sort--> priority list --reserve urgent--> remaining capacity
   --2-D knapsack DP--> trip parcels --> set of stops
   --Dijkstra from each stop--> distance matrix --> nearest neighbour (+2-opt, MST, Held-Karp)
   --> route order --> LIFO load order, ETA/deadline check --> leftover parcels feed the next trip
```
The sort decides who gets guaranteed space and breaks ties; the DP decides the rest; the chosen destinations define the TSP instance; the route order defines the packing order.

## Assumptions
Single vehicle, one depot, integer weights and volumes, symmetric road lengths, 0.1 h service time per stop. Routing ignores deadlines (they are checked after the fact); see report for the consequences.
