"""Sorting algorithms used for parcel prioritisation (and compared in benchmarks)."""
import heapq


def merge_sort(items, key=lambda x: x):
    """Stable O(n log n). Chosen for the production pipeline: stability keeps earlier ties in order,
    and it has no bad worst case (unlike quick sort)."""
    if len(items) <= 1:
        return list(items)
    m = len(items) // 2
    l, r = merge_sort(items[:m], key), merge_sort(items[m:], key)
    out, i, j = [], 0, 0
    while i < len(l) and j < len(r):
        if key(l[i]) <= key(r[j]): out.append(l[i]); i += 1
        else: out.append(r[j]); j += 1
    return out + l[i:] + r[j:]


def quick_sort(items, key=lambda x: x):
    """Median-of-three, 3-way partition. O(n log n) average, O(n^2) worst case, not stable."""
    a = list(items)
    def qs(lo, hi):
        while lo < hi:
            mid = (lo + hi) // 2
            pivot = sorted([key(a[lo]), key(a[mid]), key(a[hi])])[1]
            lt, i, gt = lo, lo, hi
            while i <= gt:
                k = key(a[i])
                if k < pivot: a[lt], a[i] = a[i], a[lt]; lt += 1; i += 1
                elif k > pivot: a[gt], a[i] = a[i], a[gt]; gt -= 1
                else: i += 1
            if lt - lo < hi - gt: qs(lo, lt - 1); lo = gt + 1
            else: qs(gt + 1, hi); hi = lt - 1
    qs(0, len(a) - 1)
    return a


def heap_sort(items, key=lambda x: x):
    h = [(key(x), i, x) for i, x in enumerate(items)]
    heapq.heapify(h)
    return [heapq.heappop(h)[2] for _ in range(len(h))]


def insertion_sort(items, key=lambda x: x):
    """O(n^2) baseline, fine only for tiny inputs."""
    a = list(items)
    for i in range(1, len(a)):
        x, j = a[i], i - 1
        while j >= 0 and key(a[j]) > key(x):
            a[j + 1] = a[j]; j -= 1
        a[j + 1] = x
    return a


ALGORITHMS = {"merge": merge_sort, "quick": quick_sort, "heap": heap_sort,
              "insertion": insertion_sort, "python_timsort": lambda a, key=lambda x: x: sorted(a, key=key)}
