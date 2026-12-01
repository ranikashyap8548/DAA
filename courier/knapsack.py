"""Dynamic programming for choosing the parcels of one trip.

Two capacity constraints (weight AND volume) -> 2-D 0/1 knapsack:
    dp[i][w][v] = max(dp[i-1][w][v],  dp[i-1][w-w_i][v-v_i] + value_i)
Time O(n*W*V), memory O(n*W*V) bits for reconstruction (numpy bool matrix) + O(W*V) values.
"""
import numpy as np
from itertools import combinations


def knapsack_2d(items, W, V):
    """items: objects with .weight .volume .value. Returns (chosen_indices, best_value, final_dp_table)."""
    dp = np.zeros((W + 1, V + 1), dtype=np.int64)
    take = np.zeros((len(items), W + 1, V + 1), dtype=bool)
    for i, it in enumerate(items):
        w, v, val = it.weight, it.volume, it.value
        if w > W or v > V:
            continue
        cand = dp[:W + 1 - w, :V + 1 - v] + val          # value if item i is taken
        region = dp[w:, v:]
        better = cand > region
        take[i, w:, v:] = better
        dp[w:, v:] = np.where(better, cand, region)       # RHS built before assignment: uses old table
    chosen, w, v = [], W, V
    for i in range(len(items) - 1, -1, -1):
        if take[i, w, v]:
            chosen.append(i); w -= items[i].weight; v -= items[i].volume
    return sorted(chosen), int(dp[W, V]), dp


def knapsack_1d_table(items, W):
    """Classic weight-only DP table, kept for documentation/evidence (small inputs)."""
    T = [[0] * (W + 1) for _ in range(len(items) + 1)]
    for i, it in enumerate(items, 1):
        for w in range(W + 1):
            T[i][w] = T[i - 1][w]
            if it.weight <= w:
                T[i][w] = max(T[i][w], T[i - 1][w - it.weight] + it.value)
    return T


def greedy_ratio(items, W, V):
    """Baseline heuristic: best value/(weight/W + volume/V) first. Fast but not optimal."""
    order = sorted(range(len(items)), key=lambda i: -items[i].value / (items[i].weight / W + items[i].volume / V))
    cw = cv = val = 0; chosen = []
    for i in order:
        if cw + items[i].weight <= W and cv + items[i].volume <= V:
            cw += items[i].weight; cv += items[i].volume; val += items[i].value; chosen.append(i)
    return sorted(chosen), val


def brute_force(items, W, V):
    """Exhaustive check for tests (n <= ~18)."""
    best = 0
    for r in range(len(items) + 1):
        for c in combinations(items, r):
            if sum(x.weight for x in c) <= W and sum(x.volume for x in c) <= V:
                best = max(best, sum(x.value for x in c))
    return best
