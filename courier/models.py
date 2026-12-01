"""Data model and JSON I/O.

Dataset format (JSON):
{
  "vehicle": {"max_weight": int, "max_volume": int, "speed": float},
  "depot": 0,
  "nodes":   [{"id": 0, "name": "Depot", "x": 50, "y": 50}, ...],
  "edges":   [[u, v, road_distance], ...],          # undirected, weighted
  "parcels": [{"id": "P1", "dest": 3, "weight": 4, "volume": 2,
               "priority": 5, "deadline": 3.5}, ...]  # deadline in hours
}
"""
from dataclasses import dataclass, asdict
import json


@dataclass(frozen=True)
class Parcel:
    id: str
    dest: int
    weight: int
    volume: int
    priority: int      # 1 (low) .. 5 (critical)
    deadline: float    # hours from start of day

    @property
    def value(self) -> int:
        """Benefit of shipping this parcel now: priority dominates, urgency adds a bonus."""
        urgency = max(0.0, 12.0 - self.deadline)
        return int(self.priority * 10 + urgency)

    def sort_key(self):
        return (self.deadline, -self.priority, self.weight)


@dataclass
class Vehicle:
    max_weight: int
    max_volume: int
    speed: float = 30.0   # distance units per hour


@dataclass
class Problem:
    vehicle: Vehicle
    depot: int
    nodes: list
    edges: list
    parcels: list


def load_problem(path):
    with open(path) as f:
        d = json.load(f)
    return Problem(
        vehicle=Vehicle(**d["vehicle"]),
        depot=d["depot"],
        nodes=d["nodes"],
        edges=[tuple(e) for e in d["edges"]],
        parcels=[Parcel(**p) for p in d["parcels"]],
    )


def save_problem(p, path):
    with open(path, "w") as f:
        json.dump({"vehicle": asdict(p.vehicle), "depot": p.depot, "nodes": p.nodes,
                   "edges": [list(e) for e in p.edges],
                   "parcels": [asdict(x) for x in p.parcels]}, f, indent=1)
