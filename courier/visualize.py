"""Matplotlib figures (headless)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle


def plot_route(problem, tp, path):
    fig, ax = plt.subplots(figsize=(7.5, 7))
    N = problem.nodes
    for u, v, w in problem.edges:
        ax.plot([N[u]["x"], N[v]["x"]], [N[u]["y"], N[v]["y"]], color="#cfcfcf", lw=.8, zorder=1)
    xs = [N[i]["x"] for i in tp.full_path]; ys = [N[i]["y"] for i in tp.full_path]
    ax.plot(xs, ys, color="#1d6f5f", lw=2.4, zorder=2)
    for a, b, _, _ in tp.legs:
        ax.annotate("", xy=(N[b]["x"], N[b]["y"]), xytext=(N[a]["x"], N[a]["y"]),
                    arrowprops=dict(arrowstyle="->", color="#c2410c", lw=1, shrinkA=7, shrinkB=7, alpha=.7), zorder=3)
    rank = {n: i + 1 for i, n in enumerate(tp.route)}
    for n in N:
        i = n["id"]
        if i == problem.depot:
            ax.scatter(n["x"], n["y"], s=170, c="black", marker="s", zorder=4); ax.text(n["x"] + 1.8, n["y"] + 1.8, "Depot", weight="bold")
        elif i in rank:
            ax.scatter(n["x"], n["y"], s=210, c="#1d6f5f", zorder=4); ax.text(n["x"], n["y"], str(rank[i]), color="w", ha="center", va="center", weight="bold", zorder=5)
            ax.text(n["x"] + 1.8, n["y"] + 1.8, n["name"], fontsize=8)
        else:
            ax.scatter(n["x"], n["y"], s=40, c="white", edgecolors="#888", zorder=4)
    ax.set_title(f"Delivery route: length {tp.length:.1f}, {len(tp.route)} stops, {len(tp.selected)} parcels")
    ax.set_aspect("equal"); ax.set_xlabel("x"); ax.set_ylabel("y")
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


def plot_van(problem, tp, path):
    fig, axs = plt.subplots(2, 1, figsize=(9, 3.6), gridspec_kw={"height_ratios": [3, 1]})
    cm = plt.get_cmap("tab20"); x = 0
    ax = axs[0]
    for p in tp.load_order:
        ax.add_patch(Rectangle((x, 0), p.volume, 1, fc=cm(p.dest % 20), ec="white"))
        ax.text(x + p.volume / 2, .5, f"{p.id}\n->C{p.dest}", ha="center", va="center", fontsize=6.5, color="white")
        x += p.volume
    ax.set_xlim(0, problem.vehicle.max_volume); ax.set_ylim(0, 1); ax.set_yticks([])
    ax.set_xlabel("volume (L): front wall  <-  load order  ->  rear door"); ax.set_title("LIFO packing plan (block width = volume)")
    w = sum(p.weight for p in tp.selected); axs[1].barh([0], [w], color="#1d6f5f"); axs[1].set_xlim(0, problem.vehicle.max_weight)
    axs[1].axvline(problem.vehicle.max_weight, color="k"); axs[1].set_yticks([]); axs[1].set_xlabel(f"weight used {w}/{problem.vehicle.max_weight} kg")
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


def terminal_screenshot(text, path, title="terminal"):
    lines = text.split("\n"); h = max(3, .19 * len(lines) + .8)
    fig = plt.figure(figsize=(11, h), facecolor="#1e1e1e")
    fig.text(.01, 1 - .35 / h, f"$ {title}", color="#7ee787", family="monospace", fontsize=9, va="top")
    fig.text(.01, 1 - .75 / h, text, color="#d4d4d4", family="monospace", fontsize=8, va="top", linespacing=1.25)
    fig.savefig(path, dpi=110, facecolor=fig.get_facecolor()); plt.close(fig)
