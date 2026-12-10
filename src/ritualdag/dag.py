"""
dag.py — Build the temporal backbone DAG from loaded entities.
"""
from __future__ import annotations
from collections import defaultdict
import networkx as nx
import rdflib

from .loader import local_name


def build_dag(
    g: rdflib.Graph,
    entities: dict,
    *,
    remove_cycles: bool = True,
    record_provenance: bool = True,
) -> tuple[nx.DiGraph, dict]:
    """
    Build temporal backbone DAG.

    Returns (G, frame_events) where frame_events maps frame_id -> [(order, event_id)].

    Edge attributes:
        rel: one of 'antesDe', 'intra_frame_order', 'inter_frame_order', 'cross_frame'
    """
    relevant = {eid for eid, ent in entities.items()
                if ent["is_event"] or ent["is_frame"]}

    G = nx.DiGraph()
    for eid in relevant:
        G.add_node(eid, **{k: v for k, v in entities[eid].items()
                           if k not in ("relaciones", "types")})

    # (a) Explicit antesDe
    for s, p, o in g:
        prop = local_name(p)
        if prop == "antesDe":
            u = local_name(s)
            v = local_name(o)
            if u in relevant and v in relevant and not G.has_edge(u, v):
                G.add_edge(u, v, rel="antesDe")

    # (b) Intra-frame ordering from tieneOrdenEvento
    frame_events: dict = defaultdict(list)
    for s, p, o in g:
        if local_name(p) == "defineMarcoTemporal":
            frame = local_name(s)
            event = local_name(o)
            order = entities.get(event, {}).get("order", 999)
            frame_events[frame].append((order, event))

    for frame, evs in frame_events.items():
        evs_sorted = sorted(evs, key=lambda x: x[0])
        for i in range(len(evs_sorted) - 1):
            u, v = evs_sorted[i][1], evs_sorted[i + 1][1]
            if u in G and v in G and not G.has_edge(u, v):
                G.add_edge(u, v, rel="intra_frame_order")

    # (c) Inter-frame ordering (frame node to frame node)
    frames_ordered = sorted(
        [(ent["frame_order"], eid) for eid, ent in entities.items()
         if ent.get("frame_order") is not None and eid in relevant],
        key=lambda x: x[0],
    )
    for i in range(len(frames_ordered) - 1):
        u, v = frames_ordered[i][1], frames_ordered[i + 1][1]
        if u in G and v in G and not G.has_edge(u, v):
            G.add_edge(u, v, rel="inter_frame_order")

    # (d) Cross-frame: last event of frame k → first event of frame k+1
    for i in range(len(frames_ordered) - 1):
        fu = frames_ordered[i][1]
        fv = frames_ordered[i + 1][1]
        evs_u = sorted(frame_events.get(fu, []), key=lambda x: x[0])
        evs_v = sorted(frame_events.get(fv, []), key=lambda x: x[0])
        if evs_u and evs_v:
            last_u = evs_u[-1][1]
            first_v = evs_v[0][1]
            if last_u in G and first_v in G and not G.has_edge(last_u, first_v):
                G.add_edge(last_u, first_v, rel="cross_frame")

    # Cycle detection + optional removal
    cycles_found = []
    if not nx.is_directed_acyclic_graph(G):
        try:
            cycle = nx.find_cycle(G)
            cycles_found.append(list(cycle))
        except nx.NetworkXNoCycle:
            pass

        if remove_cycles:
            while not nx.is_directed_acyclic_graph(G):
                try:
                    cycle = nx.find_cycle(G)
                    removed = cycle[-1]
                    G.remove_edge(removed[0], removed[1])
                except nx.NetworkXNoCycle:
                    break

    G.graph["cycles_before_removal"] = cycles_found
    return G, dict(frame_events)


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
