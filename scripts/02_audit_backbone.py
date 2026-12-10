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
from ritualdag.loader import DEFAULT_TTL
TTL_PATH = DEFAULT_TTL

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
for eid, ent in sorted(entities.items()):
    if not (ent["is_event"] or ent["is_frame"]):
        continue
    issues = []
    # The 7 frames are also typed EventoRitual; they are positioned by
    # tieneOrden (f), not by frame membership or tieneOrdenEvento (q).
    if ent["is_frame"]:
        if ent.get("frame_order") is None:
            issues.append("frame_without_tieneOrden")
    else:
        if not ent.get("frames"):
            issues.append("event_in_no_frame")
        if ent.get("order") is None:
            issues.append("event_without_tieneOrdenEvento")
        if len(ent.get("frames", [])) > 1:
            issues.append("event_in_multiple_frames:" + ",".join(ent["frames"]))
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
with open(OUT_T / "02_nodes.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["node_id","is_event","is_place","is_dual","is_frame",
                "frame","all_frames","order_q","frame_order_f","types","issues"])
    for n in G.nodes():
        ent = entities.get(n, {})
        issues = [x["issues"] for x in temporal_issues if x["node"] == n]
        w.writerow([n, ent.get("is_event"), ent.get("is_place"),
                    ent.get("is_dual"), ent.get("is_frame"),
                    ent.get("frame"), "|".join(ent.get("frames", [])),
                    ent.get("order"), ent.get("frame_order"),
                    "|".join(sorted(ent.get("types", set()))),
                    issues[0] if issues else ""])
print("  Saved: 02_nodes.csv")

# 02_edges_with_provenance.csv
with open(OUT_T / "02_edges_with_provenance.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["source","target","rel","src_frame","tgt_frame","src_order","tgt_order"])
    for u, v, d in G.edges(data=True):
        eu, ev = entities.get(u, {}), entities.get(v, {})
        w.writerow([u, v, d.get("rel",""),
                    eu.get("frame_order"), ev.get("frame_order"),
                    eu.get("order"), ev.get("order")])
print("  Saved: 02_edges_with_provenance.csv")

# 02_cycles.csv
with open(OUT_T / "02_cycles.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["cycle_index","edge_sequence"])
    for i, c in enumerate(cycles_raw):
        w.writerow([i, str(c)])
print("  Saved: 02_cycles.csv")

# 02_temporal_attribute_issues.csv
with open(OUT_T / "02_temporal_attribute_issues.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["node","issues","is_dual","frame","order","frame_order"])
    for x in temporal_issues:
        w.writerow([x["node"], x["issues"], x["is_dual"],
                    x["frame"], x["order"], x["frame_order"]])
print("  Saved: 02_temporal_attribute_issues.csv")

# Validation files for human review
with open(VAL / "temporal_validation.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["node","issue","description","decision","evidence","notes"])
    for x in temporal_issues:
        w.writerow([x["node"], x["issues"],
                    "Temporal attribute missing or ambiguous",
                    "PENDING", "", ""])
print("  Saved: data/validation/temporal_validation.csv")

with open(VAL / "edge_validation.csv", "w", newline="", encoding="utf-8") as f:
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

# ─── Cycle resolution sensitivity ────────────────────────────────────────────
# The raw graph has one cycle (Lomada_2025 is the last event of frames 5 and 6).
# Any of its three edges can be dropped. The original scripts dropped
# nx.find_cycle(G)[-1], which depends on PYTHONHASHSEED. Here every option is
# computed with the same pipeline, so the dependence of the headline numbers
# on this undocumented choice is explicit.
import numpy as np
from ritualdag.dag import CYCLE_EDGES, ARTICLE_CYCLE_BREAK
from ritualdag.paths import enumerate_paths, C_f, C_q, survival_stats
from ritualdag.nullmodels import permute_attributes_global, permute_order_within_frames

N_NULL_A, N_NULL_B = 200, 500
ok = lambda p, e: C_f(p, e) and C_q(p, e)
print("\n--- Cycle resolution sensitivity (all three options) ---")
rows = []
for edge in CYCLE_EDGES:
    Gc, fe_c = build_dag(g, entities, drop_edges=[edge])
    st = dag_stats(Gc)
    L_full = nx.dag_longest_path_length(Gc)
    nodes_c = list(Gc.nodes())
    for L in sorted({15, L_full}):
        P = enumerate_paths(Gc, max_length=L)
        S = [p for p in P if ok(p, entities)]
        sv = survival_stats(P, S)
        R = len(S) / len(P)
        RA = np.array([sum(ok(p, permute_attributes_global(entities, nodes_c, seed=42 + i))
                           for p in P) / len(P) for i in range(N_NULL_A)])
        RB = np.array([sum(ok(p, permute_order_within_frames(entities, nodes_c, fe_c, seed=100 + i))
                           for p in P) / len(P) for i in range(N_NULL_B)])
        row = {
            "dropped_edge": f"{edge[0]} -> {edge[1]}",
            "dropped_edge_rel": G_raw.edges[edge].get("rel"),
            "reproduces_article_config": edge == ARTICLE_CYCLE_BREAK,
            "V": st["n_nodes"], "E": st["n_edges"],
            "sources": st["n_sources"], "sinks": st["n_sinks"],
            "longest_path": L_full, "L": L,
            "Om_0": len(P), "Om_phase": len(S), "R": round(R, 4),
            "onset_length": sv["onset_length"], "absorbing_length": sv["absorbing_length"],
            "nullA_R_mean": round(RA.mean(), 4),
            "nullA_z": round((R - RA.mean()) / (RA.std() + 1e-12), 2),
            "nullA_p": round((np.sum(RA >= R) + 1) / (N_NULL_A + 1), 4),
            "nullB_R_mean": round(RB.mean(), 4),
            "nullB_z": round((R - RB.mean()) / (RB.std() + 1e-12), 2),
            "nullB_p": round((np.sum(RB >= R) + 1) / (N_NULL_B + 1), 4),
        }
        rows.append(row)
        print(f"  drop {edge[0]}->{edge[1]} [{row['dropped_edge_rel']}] L={L}: "
              f"V={row['V']} E={row['E']} src={row['sources']} sink={row['sinks']} "
              f"longest={L_full} |Ω0|={len(P)} |Ωphase|={len(S)} R={R:.4f} "
              f"onset={sv['onset_length']} abs={sv['absorbing_length']} "
              f"zA={row['nullA_z']} zB={row['nullB_z']}"
              + ("   <- article" if edge == ARTICLE_CYCLE_BREAK else ""))

with open(OUT_T / "02_cycle_resolution_sensitivity.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
print("  Saved: 02_cycle_resolution_sensitivity.csv")

print(f"\n{'='*60}")
print("Etapa 02 completada.")
