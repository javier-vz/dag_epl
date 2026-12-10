"""
paths.py — Path enumeration and semantic constraints.
"""
from __future__ import annotations
from collections import defaultdict
import networkx as nx


# ─────────────────────────────────────────────────────────────────────────────
# Enumeration
# ─────────────────────────────────────────────────────────────────────────────

def enumerate_paths(G: nx.DiGraph, max_length: int = 15) -> list[list]:
    """
    Enumerate all source-rooted directed paths of length 1..max_length.
    Sources = nodes with in_degree == 0.
    """
    paths: list[list] = []
    sources = [n for n in G.nodes() if G.in_degree(n) == 0]

    def dfs(node, path):
        if len(path) > 1:
            paths.append(list(path))
        if len(path) - 1 >= max_length:
            return
        for nb in G.successors(node):
            if nb not in path:
                path.append(nb)
                dfs(nb, path)
                path.pop()

    for src in sources:
        dfs(src, [src])
    return paths


def count_by_length(paths: list[list]) -> dict[int, int]:
    d: dict[int, int] = defaultdict(int)
    for p in paths:
        d[len(p) - 1] += 1
    return dict(d)


# ─────────────────────────────────────────────────────────────────────────────
# Constraints
# ─────────────────────────────────────────────────────────────────────────────

def C_f(path: list, entities: dict) -> bool:
    """Frame monotonicity: f(v_{i+1}) >= f(v_i)."""
    for i in range(len(path) - 1):
        fo_u = entities.get(path[i], {}).get("frame_order")
        fo_v = entities.get(path[i + 1], {}).get("frame_order")
        if fo_u is not None and fo_v is not None and fo_v < fo_u:
            return False
    return True


def C_q(path: list, entities: dict) -> bool:
    """Global phase monotonicity: q(v_{i+1}) >= q(v_i) whenever both defined."""
    for i in range(len(path) - 1):
        o_u = entities.get(path[i], {}).get("order")
        o_v = entities.get(path[i + 1], {}).get("order")
        if o_u is not None and o_v is not None and o_v < o_u:
            return False
    return True


def C_lex(path: list, entities: dict) -> bool:
    """
    Lexicographic (f, q) order: allow q to reset when f advances.
    A step is rejected only if f decreases OR (f stays AND q decreases).
    """
    for i in range(len(path) - 1):
        fo_u = entities.get(path[i], {}).get("frame_order")
        fo_v = entities.get(path[i + 1], {}).get("frame_order")
        o_u = entities.get(path[i], {}).get("order")
        o_v = entities.get(path[i + 1], {}).get("order")
        if fo_u is not None and fo_v is not None:
            if fo_v < fo_u:
                return False   # frame reversal: always reject
            if fo_v == fo_u:
                if o_u is not None and o_v is not None and o_v < o_u:
                    return False  # same frame, q decreases
    return True


CONSTRAINT_REGISTRY = {
    "none":  lambda path, ent: True,
    "Cf":    C_f,
    "Cq":    C_q,
    "CfCq":  lambda path, ent: C_f(path, ent) and C_q(path, ent),
    "Clex":  C_lex,
}


def apply_constraint(paths: list[list], entities: dict, name: str) -> list[list]:
    fn = CONSTRAINT_REGISTRY[name]
    return [p for p in paths if fn(p, entities)]


def survival_stats(all_paths: list[list], admissible: list[list]) -> dict:
    """R global + R_l profile."""
    total = len(all_paths)
    surv = len(admissible)
    R = surv / total if total else 0.0

    by_all = count_by_length(all_paths)
    by_adm = count_by_length(admissible)
    lengths = sorted(by_all)
    R_l = {l: by_adm.get(l, 0) / by_all[l] for l in lengths}

    # onset length: first l where R_l < 1
    onset = None
    for l in lengths:
        if R_l[l] < 1.0:
            onset = l
            break

    # absorbing length: first l where R_l == 0
    absorbing = None
    for l in lengths:
        if R_l[l] == 0.0:
            absorbing = l
            break

    return {
        "R": R,
        "total": total,
        "admissible": surv,
        "R_l": R_l,
        "onset_length": onset,
        "absorbing_length": absorbing,
    }
