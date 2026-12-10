"""
ETAPA 08 — Análisis de nodos duales
Addresses: R2.9 (dual-role nodes: events that are also places)

Identifies dual nodes, their position in paths, their energy contribution.
Tests whether removal of dual-node bonus changes thermodynamic conclusions.
"""
import sys
from pathlib import Path as _P
import os as _os
_ROOT = _P(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT / "src"))
_os.chdir(_ROOT)
import json
import numpy as np
import pandas as pd
# Figures are optional: if matplotlib cannot be imported, every table is
# still computed and written, and the reason is printed.
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except Exception as _mpl_err:
    plt = None
    print(f"  [figures skipped] matplotlib unavailable -> "
          f"{type(_mpl_err).__name__}: {_mpl_err}")
from pathlib import Path

from ritualdag.loader import load_ttl
from ritualdag.dag import build_dag
from ritualdag.paths import enumerate_paths, apply_constraint, survival_stats
from ritualdag.energy import path_energy, thermodynamic_curves, DEFAULT_PARAMS

OUT = Path("results/figures")
OUT_CSV = Path("results/tables")
from ritualdag.loader import DEFAULT_TTL
TTL = DEFAULT_TTL

print("=" * 60)
print("ETAPA 08 — Análisis de nodos duales (evento-lugar)")
print("=" * 60)

g, entities = load_ttl(TTL)
G, frame_events = build_dag(g, entities)

# --- Identify dual nodes ---
dual_nodes = {eid: e for eid, e in entities.items() if e.get("is_dual")}
print(f"\n  Dual nodes (event + place): {len(dual_nodes)}")
for eid, e in dual_nodes.items():
    print(f"    {eid}: label={e.get('label')}, frame={e.get('frame')}, order={e.get('order')}")

# DAG dual nodes
dag_duals = [n for n in G.nodes() if entities.get(n, {}).get("is_dual")]
print(f"\n  Dual nodes in DAG: {len(dag_duals)}")

# --- Path-level dual analysis ---
paths_all = enumerate_paths(G, max_length=15)   # L=15 as in article
paths_sem = apply_constraint(paths_all, entities, "Cq")
params = DEFAULT_PARAMS.copy()

records = []
for path in paths_all:
    n_dual = sum(1 for n in path if entities.get(n, {}).get("is_dual"))
    E_total, comps = path_energy(path, entities, params=params, return_components=True)
    is_admitted = any(sp == path for sp in paths_sem)
    records.append({
        "path_len": len(path),
        "n_dual_nodes": n_dual,
        "frac_dual": n_dual / max(len(path), 1),
        "E_total": E_total,
        "E_dual_component": comps["dual"],
        "admitted": is_admitted,
    })
df_paths = pd.DataFrame(records)
df_paths.to_csv(OUT_CSV / "08_paths_dual_analysis.csv", index=False)

print(f"\n--- Dual node statistics in paths ---")
print(f"  Mean dual nodes per path: {df_paths['n_dual_nodes'].mean():.2f}")
print(f"  Paths with ≥1 dual node: {(df_paths['n_dual_nodes'] >= 1).sum()}")
print(f"  Mean E_dual component: {df_paths['E_dual_component'].mean():.4f}")
print(f"  Fraction dual in admitted vs rejected:")
print(f"    Admitted: {df_paths[df_paths['admitted']]['n_dual_nodes'].mean():.2f}")
print(f"    Rejected: {df_paths[~df_paths['admitted']]['n_dual_nodes'].mean():.2f}")

# --- Sensitivity: remove dual bonus ---
print("\n--- Sensitivity: dual bonus removal ---")
params_no_dual = params.copy()
params_no_dual["dual_bonus"] = 0.0  # zero out dual bonus

records_nodual = []
for path in paths_all:
    E_total, comps = path_energy(path, entities, params=params_no_dual, return_components=True)
    records_nodual.append({"path_len": len(path), "E_total_nodual": E_total})
df_nodual = pd.DataFrame(records_nodual)

beta_grid = np.linspace(0.01, 6.0, 300)
thermo_base = thermodynamic_curves(paths_all, entities, beta_grid, params=params)
thermo_nodual = thermodynamic_curves(paths_all, entities, beta_grid, params=params_no_dual)

beta_star_base = float(beta_grid[np.argmax(thermo_base["heat_capacity"])])
beta_star_nodual = float(beta_grid[np.argmax(thermo_nodual["heat_capacity"])])
print(f"  β* with dual bonus:    {beta_star_base:.4f}")
print(f"  β* without dual bonus: {beta_star_nodual:.4f}")
print(f"  Δβ*: {abs(beta_star_base - beta_star_nodual):.4f}")

# --- Figure ---
if plt is not None:
    try:
        fig, axes = plt.subplots(1, 3, figsize=(14, 4))

        ax = axes[0]
        ax.scatter(df_paths["path_len"], df_paths["n_dual_nodes"],
                   c=df_paths["admitted"].map({True: "#4393c3", False: "#d6604d"}),
                   alpha=0.6, s=40, edgecolors="none")
        ax.set_xlabel("Path length")
        ax.set_ylabel("# dual nodes in path")
        ax.set_title("Dual node density vs path length")
        from matplotlib.patches import Patch
        legend_els = [Patch(facecolor="#4393c3", label="Admitted (Cq)"),
                      Patch(facecolor="#d6604d", label="Rejected")]
        ax.legend(handles=legend_els, fontsize=8)

        ax = axes[1]
        ax.hist(df_paths[df_paths["admitted"]]["E_dual_component"], bins=10,
                color="#4393c3", alpha=0.7, label="Admitted", edgecolor="white")
        ax.hist(df_paths[~df_paths["admitted"]]["E_dual_component"], bins=10,
                color="#d6604d", alpha=0.7, label="Rejected", edgecolor="white")
        ax.set_xlabel("Dual energy component")
        ax.set_ylabel("Count")
        ax.set_title("Dual bonus distribution")
        ax.legend(fontsize=8)

        ax = axes[2]
        ax.plot(beta_grid, thermo_base["heat_capacity"], "b-", lw=2, label=f"With dual bonus (β*={beta_star_base:.2f})")
        ax.plot(beta_grid, thermo_nodual["heat_capacity"], "r--", lw=2, label=f"No dual bonus (β*={beta_star_nodual:.2f})")
        ax.set_xlabel("β")
        ax.set_ylabel("C_v(β)")
        ax.set_title("C_v sensitivity to dual bonus")
        ax.legend(fontsize=8)

        plt.tight_layout()
        fig.savefig(OUT / "08_dual_nodes.pdf", bbox_inches="tight")
        fig.savefig(OUT / "08_dual_nodes.png", dpi=150, bbox_inches="tight")
        plt.close(fig)
        print(f"\n  Saved: 08_dual_nodes.pdf/.png")
    except Exception as _fig_err:
        print(f"  [figures skipped] {type(_fig_err).__name__}: {_fig_err}")

# Node-level table
dual_records = []
for eid, e in dual_nodes.items():
    n_paths_through = sum(1 for p in paths_all if eid in p)
    n_sem_through = sum(1 for p in paths_sem if eid in p)
    dual_records.append({
        "id": eid,
        "label": e.get("label", ""),
        "frame": e.get("frame", ""),
        "order": e.get("order"),
        "in_dag": eid in G.nodes(),
        "paths_through": n_paths_through,
        "sem_paths_through": n_sem_through,
    })
df_dual_nodes = pd.DataFrame(dual_records)
df_dual_nodes.to_csv(OUT_CSV / "08_dual_node_inventory.csv", index=False)
print("\n  Dual node inventory:")
print(df_dual_nodes.to_string(index=False))

report = {
    "stage": "08_dual_nodes",
    "n_dual_total": len(dual_nodes),
    "n_dual_in_dag": len(dag_duals),
    "beta_star_with_dual": beta_star_base,
    "beta_star_no_dual": beta_star_nodual,
    "delta_beta_star": abs(beta_star_base - beta_star_nodual),
    "mean_dual_nodes_admitted": float(df_paths[df_paths["admitted"]]["n_dual_nodes"].mean()),
    "mean_dual_nodes_rejected": float(df_paths[~df_paths["admitted"]]["n_dual_nodes"].mean()),
}
with open(OUT_CSV / "08_dual_nodes_report.json", "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2)

print("\n" + "=" * 60)
print("Etapa 08 completada.")
