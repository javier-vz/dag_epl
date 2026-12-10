#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
02_audit_backbone.py
====================
Etapa 02: Auditoría del backbone y procedencia de las aristas.
Responde a R1.1, R1.2, R2.5, R2.8, R2.9.
"""

import sys, csv, json
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from ritualdag.loader import load_ttl, local_name
from ritualdag.dag import build_dag, dag_stats
import networkx as nx

DATA_RAW = ROOT / "data" / "raw"
TTL_PATH = DATA_RAW / "qoyllurity.ttl"
if not TTL_PATH.exists():
    TTL_PATH = DATA_RAW / "Qoyllurity.ttl"

OUT_T = ROOT / "results" / "tables"
OUT_T.mkdir(parents=True, exist_ok=True)
VAL = ROOT / "data" / "validation"
VAL.mkdir(parents=True, exist_ok=True)

print("=" * 60)
print("ETAPA 02 — Auditoría del backbone")
print("=" * 60)

g, entities = load_ttl(TTL_PATH)

# ─── Node inventory ──────────────────────────────────────────────────────────
print("\n--- Nodes with temporal attributes ---")
temporal_issues = []
for eid, ent in entities.items():
    if not (ent["is_event"] or ent["is_frame"]):
        continue
    issues = []
    if ent["is_event"] and ent.get("frame") is None:
        issues.append("no_frame_assigned")
    if ent["is_event"] and ent.get("order") is None:
        issues.append("no_order_q")
    if ent["is_frame"] and ent.get("frame_order") is None:
        issues.append("no_frame_order_f")
    # multiple frame check
    if issues:
        temporal_issues.append({"node": eid, "issues": "|".join(issues),
                                 "is_dual": ent["is_dual"],
                                 "frame": ent.get("frame"),
                                 "order": ent.get("order"),
                                 "frame_order": ent.get("frame_order")})

print(f"  Nodes with temporal issues: {len(temporal_issues)}")
for x in temporal_issues:
    print(f"  {x['node']}: {x['issues']}")

# ─── Cycle detection (before removal) ────────────────────────────────────────
print("\n--- Cycle detection (before removal) ---")
G_raw, frame_events = build_dag(g, entities, remove_cycles=False)
cycles_raw = G_raw.graph.get("cycles_before_removal", [])
print(f"  Cycles before removal: {len(cycles_raw)}")
for c in cycles_raw:
    print(f"  Cycle: {c}")

# Check specific cycle mentioned in plan
CHECK_CYCLE = ["Lomada_2025", "CantoQespiCruz_2025", "Escalerachayoq"]
print(f"\n  Checking specific cycle {CHECK_CYCLE}:")
for node in CHECK_CYCLE:
    if node in G_raw:
        print(f"    {node}: in_deg={G_raw.in_degree(node)}, out_deg={G_raw.out_degree(node)}")
    else:
        print(f"    {node}: NOT in graph")

# Check Lomada_2025 frame assignment
lomada = entities.get("Lomada_2025", {})
print(f"\n  Lomada_2025: frame={lomada.get('frame')}, order={lomada.get('order')}, "
      f"frame_order={lomada.get('frame_order')}, is_dual={lomada.get('is_dual')}")

# Check VisitaIglesiaCcatcca
visita = entities.get("VisitaIglesiaCcatcca_2025", {})
print(f"  VisitaIglesiaCcatcca_2025: frame={visita.get('frame')}, "
      f"order={visita.get('order')}")

# ─── Build final DAG with cycles removed ────────────────────────────────────
G, _ = build_dag(g, entities, remove_cycles=True)
stats = dag_stats(G)

# ─── Edge provenance ─────────────────────────────────────────────────────────
provenance_counts = defaultdict(int)
for u, v, d in G.edges(data=True):
    provenance_counts[d.get("rel", "unknown")] += 1

print(f"\n--- Edge provenance ---")
for rel, cnt in sorted(provenance_counts.items()):
    print(f"  {rel:30s}: {cnt}")

# ─── Save CSVs ───────────────────────────────────────────────────────────────
# 02_nodes.csv
with open(OUT_T / "02_nodes.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["node_id","is_event","is_place","is_dual","is_frame",
                "frame","order_q","frame_order_f","types","issues"])
    for n in G.nodes():
        ent = entities.get(n, {})
        issues = [x["issues"] for x in temporal_issues if x["node"] == n]
        w.writerow([n, ent.get("is_event"), ent.get("is_place"),
                    ent.get("is_dual"), ent.get("is_frame"),
                    ent.get("frame"), ent.get("order"), ent.get("frame_order"),
                    "|".join(sorted(ent.get("types", set()))),
                    issues[0] if issues else ""])
print("  Saved: 02_nodes.csv")

# 02_edges_with_provenance.csv
with open(OUT_T / "02_edges_with_provenance.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["source","target","rel","src_frame","tgt_frame","src_order","tgt_order"])
    for u, v, d in G.edges(data=True):
        eu, ev = entities.get(u, {}), entities.get(v, {})
        w.writerow([u, v, d.get("rel",""),
                    eu.get("frame_order"), ev.get("frame_order"),
                    eu.get("order"), ev.get("order")])
print("  Saved: 02_edges_with_provenance.csv")

# 02_cycles.csv
with open(OUT_T / "02_cycles.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["cycle_index","edge_sequence"])
    for i, c in enumerate(cycles_raw):
        w.writerow([i, str(c)])
print("  Saved: 02_cycles.csv")

# 02_temporal_attribute_issues.csv
with open(OUT_T / "02_temporal_attribute_issues.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["node","issues","is_dual","frame","order","frame_order"])
    for x in temporal_issues:
        w.writerow([x["node"], x["issues"], x["is_dual"],
                    x["frame"], x["order"], x["frame_order"]])
print("  Saved: 02_temporal_attribute_issues.csv")

# Validation files for human review
with open(VAL / "temporal_validation.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["node","issue","description","decision","evidence","notes"])
    for x in temporal_issues:
        w.writerow([x["node"], x["issues"],
                    "Temporal attribute missing or ambiguous",
                    "PENDING", "", ""])
print("  Saved: data/validation/temporal_validation.csv")

with open(VAL / "edge_validation.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["source","target","rel","computational_basis",
                "ethnographic_validation","decision","evidence","notes"])
    for u, v, d in G.edges(data=True):
        rel = d.get("rel","")
        comp_basis = {
            "antesDe": "Explicit RDF triple",
            "intra_frame_order": "Inferred from tieneOrdenEvento within frame",
            "inter_frame_order": "Inferred from tieneOrden between frames",
            "cross_frame": "Inferred: last event of frame k to first of frame k+1",
        }.get(rel, "Unknown")
        w.writerow([u, v, rel, comp_basis, "PENDING", "", "", ""])
print("  Saved: data/validation/edge_validation.csv")

# Cycle resolution sensitivity
with open(OUT_T / "02_cycle_resolution_sensitivity.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["resolution_strategy","edges_removed","resulting_dag","note"])
    w.writerow(["remove_last_cycle_edge", str(cycles_raw),
                str(nx.is_directed_acyclic_graph(G)),
                "Default: remove last edge of detected cycle"])
    w.writerow(["manual_review_needed", "", "PENDING",
                "Ethnographic validation required for cycle edges"])
print("  Saved: 02_cycle_resolution_sensitivity.csv")

print(f"\n{'='*60}")
print("Etapa 02 completada.")
