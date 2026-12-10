#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
from collections import defaultdict

import rdflib
import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from rdflib.namespace import RDF, RDFS, OWL

# ============================================================
# CONFIG
# ============================================================
TTL_PATH = "qoyllurity.ttl"
OUT_PDF  = "fig_onegraph_backbone_highlighted.pdf"
OUT_PNG  = "fig_onegraph_backbone_highlighted.png"

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 10,
    "figure.dpi": 160,
    "savefig.dpi": 300,
})

IGNORE_REL_NAMES = {
    "label", "comment", "type",
    "tieneOrden", "tieneOrdenEvento", "tieneFecha",
    "latitud", "longitud", "altitudMsnm", "tieneDuracionHoras"
}

# ============================================================
# HELPERS
# ============================================================
def local_name(x):
    x = str(x)
    if "#" in x:
        return x.split("#")[-1]
    return x.split("/")[-1]

def clean_label(s):
    s = re.sub(r"_+", " ", s)
    s = re.sub(r"([a-záéíóúñ])([A-ZÁÉÍÓÚÑ])", r"\1 \2", s)
    return s.strip()

def safe_int(x):
    try:
        return int(str(x))
    except Exception:
        return None

# ============================================================
# LOAD TTL
# ============================================================
g = rdflib.Graph()
g.parse(TTL_PATH, format="turtle")

entities = defaultdict(lambda: {
    "types": set(),
    "label": None,
    "order": None,
    "frame_order": None,
    "frame": None,
})

# ------------------------------------------------------------
# Basic attributes
# ------------------------------------------------------------
for s, p, o in g:
    sid  = local_name(s)
    prop = local_name(p)

    if prop == "type" or p == RDF.type:
        entities[sid]["types"].add(local_name(o))

    elif prop == "label" or p == RDFS.label:
        entities[sid]["label"] = str(o).strip('"')

    elif prop == "tieneOrdenEvento":
        entities[sid]["order"] = safe_int(o)

    elif prop == "tieneOrden":
        entities[sid]["frame_order"] = safe_int(o)

# ------------------------------------------------------------
# Frame-event assignments
# ------------------------------------------------------------
frame_events = defaultdict(list)

for s, p, o in g:
    if local_name(p) == "defineMarcoTemporal":
        frame = local_name(s)
        event = local_name(o)
        entities[event]["frame"] = frame
        if entities[event]["order"] is not None:
            frame_events[frame].append((entities[event]["order"], event))

frames = sorted(
    [(data["frame_order"], eid) for eid, data in entities.items()
     if data["frame_order"] is not None],
    key=lambda x: x[0]
)

# ============================================================
# BUILD ONE SINGLE GRAPH
# ============================================================
G = nx.Graph()

# add nodes
for eid, data in entities.items():
    G.add_node(
        eid,
        label=data["label"] or clean_label(eid),
        types=data["types"],
        order=data["order"],
        frame_order=data["frame_order"],
        frame=data["frame"],
    )

# add edges from TTL
for s, p, o in g:
    if not isinstance(o, rdflib.term.URIRef):
        continue

    sid = local_name(s)
    oid = local_name(o)
    prop = local_name(p)

    if sid not in G.nodes or oid not in G.nodes:
        continue

    if prop in IGNORE_REL_NAMES or p in {RDF.type, RDFS.label, OWL.sameAs}:
        continue

    G.add_edge(sid, oid, rel=prop)

# ============================================================
# IDENTIFY TEMPORAL BACKBONE INSIDE THE SAME GRAPH
# ============================================================
backbone_nodes = set()
backbone_edges = set()

# backbone nodes: ordered events assigned to temporal frames
for _, frame in frames:
    evs = sorted(frame_events.get(frame, []), key=lambda x: x[0])
    for _, event in evs:
        backbone_nodes.add(event)

# intra-frame edges
for _, frame in frames:
    evs = sorted(frame_events.get(frame, []), key=lambda x: x[0])
    for i in range(len(evs) - 1):
        u = evs[i][1]
        v = evs[i + 1][1]
        if G.has_edge(u, v):
            backbone_edges.add(tuple(sorted((u, v))))
        else:
            # if not explicitly present in G, still add it to the graph
            G.add_edge(u, v, rel="intra_frame_order")
            backbone_edges.add(tuple(sorted((u, v))))

# cross-frame edges
for i in range(len(frames) - 1):
    f1 = frames[i][1]
    f2 = frames[i + 1][1]

    evs1 = sorted(frame_events.get(f1, []), key=lambda x: x[0])
    evs2 = sorted(frame_events.get(f2, []), key=lambda x: x[0])

    if evs1 and evs2:
        u = evs1[-1][1]
        v = evs2[0][1]
        if G.has_edge(u, v):
            backbone_edges.add(tuple(sorted((u, v))))
        else:
            G.add_edge(u, v, rel="cross_frame")
            backbone_edges.add(tuple(sorted((u, v))))

# explicit antesDe edges among backbone nodes
for s, p, o in g:
    if not isinstance(o, rdflib.term.URIRef):
        continue
    if local_name(p) == "antesDe":
        u = local_name(s)
        v = local_name(o)
        if u in backbone_nodes and v in backbone_nodes:
            if not G.has_edge(u, v):
                G.add_edge(u, v, rel="antesDe")
            backbone_edges.add(tuple(sorted((u, v))))

# ============================================================
# LAYOUT
# ============================================================
# one single layout for the whole graph
pos = nx.spring_layout(G, seed=8, k=0.72, iterations=250)

# lists for plotting
bg_nodes = [n for n in G.nodes() if n not in backbone_nodes]
hl_nodes = [n for n in G.nodes() if n in backbone_nodes]

bg_edges = []
hl_edges = []

for u, v in G.edges():
    e = tuple(sorted((u, v)))
    if e in backbone_edges:
        hl_edges.append((u, v))
    else:
        bg_edges.append((u, v))

# ============================================================
# DRAW
# ============================================================
fig, ax = plt.subplots(figsize=(8.2, 6.2))

# background graph
nx.draw_networkx_edges(
    G, pos,
    edgelist=bg_edges,
    ax=ax,
    edge_color="#d6d6d6",
    width=0.7,
    alpha=0.35,
)

nx.draw_networkx_nodes(
    G, pos,
    nodelist=bg_nodes,
    ax=ax,
    node_size=28,
    node_color="#d9d9d9",
    edgecolors="none",
    alpha=0.90,
)

# highlighted temporal backbone on top
nx.draw_networkx_edges(
    G, pos,
    edgelist=hl_edges,
    ax=ax,
    edge_color="#222222",
    width=1.8,
    alpha=0.95,
)

nx.draw_networkx_nodes(
    G, pos,
    nodelist=hl_nodes,
    ax=ax,
    node_size=92,
    node_color="#4a4a4a",
    edgecolors="black",
    linewidths=0.35,
)

# optional: very few labels only for backbone order numbers
# labels = {
#     n: str(G.nodes[n]["order"])
#     for n in hl_nodes
#     if G.nodes[n].get("order") is not None
# }
# nx.draw_networkx_labels(
#     G, pos,
#     labels=labels,
#     ax=ax,
#     font_size=6.2,
#     font_color="white",
#     font_weight="bold",
# )

ax.set_axis_off()

# simple legend
handles = [
    Line2D([0], [0], marker='o', color='none',
           markerfacecolor="#d9d9d9", markeredgecolor='none',
           markersize=6, label="Other KG nodes"),
    Line2D([0], [0], marker='o', color='none',
           markerfacecolor="#4a4a4a", markeredgecolor='black',
           markersize=7, label="Temporal backbone nodes"),
    Line2D([0], [0], color="#d6d6d6", lw=1.2, label="Other KG relations"),
    Line2D([0], [0], color="#222222", lw=1.8, label="Temporal backbone"),
]

ax.legend(
    handles=handles,
    frameon=False,
    fontsize=8,
    loc="lower center",
    bbox_to_anchor=(0.5, -0.05),
    ncol=2,
    columnspacing=1.8,
    handlelength=2.3,
)

plt.tight_layout()
plt.savefig(OUT_PDF, bbox_inches="tight")
plt.savefig(OUT_PNG, bbox_inches="tight")
plt.show()

print(f"Saved: {OUT_PDF}")
print(f"Saved: {OUT_PNG}")
print(f"Full graph: |V| = {G.number_of_nodes()}, |E| = {G.number_of_edges()}")
print(f"Backbone nodes: {len(backbone_nodes)}")
print(f"Backbone edges: {len(backbone_edges)}")