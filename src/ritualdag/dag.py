"""
dag.py — Build the temporal backbone DAG from loaded entities.
"""
from __future__ import annotations
from collections import defaultdict
import networkx as nx
import rdflib

from .loader import local_name


# The raw construction contains exactly one cycle, caused by Lomada_2025 being
# the last event of frame 5 (Dia4_MartesDescensoYLomada) AND of frame 6
# (NocheMartesMiercoles_Lomada):
CYCLE_EDGES = (
    ("Lomada_2025", "CantoQespiCruz_2025"),   # cross_frame   (frame 5 -> 6)
    ("CantoQespiCruz_2025", "Escalerachayoq"),  # intra_frame_order (frame 6)
    ("Escalerachayoq", "Lomada_2025"),          # intra_frame_order (frame 6)
)
# The original scripts removed `nx.find_cycle(G)[-1]`, which depends on
# PYTHONHASHSEED. The published numbers (|Omega_0|=43, |Omega_phase|=17)
# correspond to removing this edge. It is the default here ONLY so that the
# article can be reproduced; it is not an ethnographically validated choice.
# Stage 02 reports all three alternatives (see PV-03).
ARTICLE_CYCLE_BREAK = ("Escalerachayoq", "Lomada_2025")


def build_dag(
    g: rdflib.Graph,
    entities: dict,
    *,
    remove_cycles: bool = True,
    drop_edges: list | tuple | None = None,
    record_provenance: bool = True,
) -> tuple[nx.DiGraph, dict]:
    """
    Build temporal backbone DAG (deterministic: independent of PYTHONHASHSEED).

    remove_cycles=False returns the raw (possibly cyclic) graph for auditing.
    remove_cycles=True drops `drop_edges` (default: [ARTICLE_CYCLE_BREAK]) and
    raises if any cycle remains -- no edge is ever removed silently.

    Returns (G, frame_events) where frame_events maps frame_id -> [(order, event_id)].

    Edge attributes:
        rel: one of 'antesDe', 'intra_frame_order', 'inter_frame_order', 'cross_frame'
    """
    if drop_edges is None:
        drop_edges = [ARTICLE_CYCLE_BREAK]
    triples = sorted(g, key=lambda t: (str(t[0]), str(t[1]), str(t[2])))
    relevant = {eid for eid, ent in entities.items()
                if ent["is_event"] or ent["is_frame"]}

    G = nx.DiGraph()
    for eid in sorted(relevant):
        G.add_node(eid, **{k: v for k, v in entities[eid].items()
                           if k not in ("relaciones", "types")})

    # (a) Explicit antesDe
    for s, p, o in triples:
        prop = local_name(p)
        if prop == "antesDe":
            u = local_name(s)
            v = local_name(o)
            if u in relevant and v in relevant and not G.has_edge(u, v):
                G.add_edge(u, v, rel="antesDe")

    # (b) Intra-frame ordering from tieneOrdenEvento
    frame_events: dict = defaultdict(list)
    for s, p, o in triples:
        if local_name(p) == "defineMarcoTemporal":
            frame = local_name(s)
            event = local_name(o)
            order = entities.get(event, {}).get("order", 999)
            frame_events[frame].append((order, event))

    for frame in sorted(frame_events):
        evs_sorted = sorted(frame_events[frame], key=lambda x: (x[0], x[1]))
        for i in range(len(evs_sorted) - 1):
            u, v = evs_sorted[i][1], evs_sorted[i + 1][1]
            if u in G and v in G and not G.has_edge(u, v):
                G.add_edge(u, v, rel="intra_frame_order")

    # (c) Inter-frame ordering (frame node to frame node)
    frames_ordered = sorted(
        [(ent["frame_order"], eid) for eid, ent in entities.items()
         if ent.get("frame_order") is not None and eid in relevant],
        key=lambda x: (x[0], x[1]),
    )
    for i in range(len(frames_ordered) - 1):
        u, v = frames_ordered[i][1], frames_ordered[i + 1][1]
        if u in G and v in G and not G.has_edge(u, v):
            G.add_edge(u, v, rel="inter_frame_order")

    # (d) Cross-frame: last event of frame k → first event of frame k+1
    for i in range(len(frames_ordered) - 1):
        fu = frames_ordered[i][1]
        fv = frames_ordered[i + 1][1]
        evs_u = sorted(frame_events.get(fu, []), key=lambda x: (x[0], x[1]))
        evs_v = sorted(frame_events.get(fv, []), key=lambda x: (x[0], x[1]))
        if evs_u and evs_v:
            last_u = evs_u[-1][1]
            first_v = evs_v[0][1]
            if last_u in G and first_v in G and not G.has_edge(last_u, first_v):
                G.add_edge(last_u, first_v, rel="cross_frame")

    # Cycle audit + explicit resolution
    def _canonical(c):  # rotate so the cycle starts at its smallest node
        i = c.index(min(c))
        return c[i:] + c[:i]
    cycles_found = [list(zip(c, c[1:] + c[:1])) for c in
                    sorted((_canonical(c) for c in nx.simple_cycles(G)))]
    dropped = []
    if remove_cycles:
        for u, v in drop_edges:
            if G.has_edge(u, v):
                G.remove_edge(u, v)
                dropped.append((u, v))
        if not nx.is_directed_acyclic_graph(G):
            raise ValueError(
                f"Graph still cyclic after dropping {dropped}: "
                f"{nx.find_cycle(G)}. Choose drop_edges explicitly.")

    G.graph["cycles_before_removal"] = cycles_found
    G.graph["dropped_edges"] = dropped
    return G, {f: sorted(frame_events[f], key=lambda x: (x[0], x[1]))
               for f in sorted(frame_events)}


def dag_stats(G: nx.DiGraph) -> dict:
    sources = [n for n in G if G.in_degree(n) == 0]
    sinks = [n for n in G if G.out_degree(n) == 0]
    try:
        longest = max(
            (len(p) - 1 for s in sources for t in sinks
             for p in nx.all_simple_paths(G, s, t)),
            default=0,
        )
    except Exception:
        longest = -1
    return {
        "n_nodes": G.number_of_nodes(),
        "n_edges": G.number_of_edges(),
        "is_dag": nx.is_directed_acyclic_graph(G),
        "n_sources": len(sources),
        "n_sinks": len(sinks),
        "sources": sources,
        "sinks": sinks,
        "longest_path": longest,
    }
