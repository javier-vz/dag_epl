"""
ETAPA 04 — Robustez del espacio de caminos
Addresses: R2.2 (sensitivity of R to topology), R2.3 (edge removal robustness)

For each edge, removes it and recomputes |Ω_DAG|, |Ω_sem|, R.
Also sweeps max_length to measure how R depends on the truncation length.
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

OUT = Path("results/figures")
OUT_CSV = Path("results/tables")
from ritualdag.loader import DEFAULT_TTL
TTL = DEFAULT_TTL

print("=" * 60)
print("ETAPA 04 — Robustez del espacio de caminos")
print("=" * 60)

g, entities = load_ttl(TTL)
G, frame_events = build_dag(g, entities)

def compute_R(G_tmp, entities, max_length):
    """Enumerate source-rooted paths up to max_length edges and apply Cq."""
    all_p = enumerate_paths(G_tmp, max_length=max_length)
    sem_p = apply_constraint(all_p, entities, "Cq")
    stats = survival_stats(all_p, sem_p)
    stats["total_paths"] = stats.pop("total")
    stats["admitted_paths"] = stats.pop("admissible")
    return stats

# L_ARTICLE: truncation used in the manuscript.
# L_FULL: longest path in the DAG -> complete (untruncated) path space.
import networkx as nx
L_ARTICLE = 15
L_FULL = nx.dag_longest_path_length(G)

# --- Length sweep ---
print("\n--- Length sweep (ℓ_max = 1..30) ---")
length_records = []
for lmax in range(1, 31):
    st = compute_R(G, entities, max_length=lmax)
    length_records.append({"lmax": lmax, "Om_DAG": st["total_paths"],
                           "Om_sem": st["admitted_paths"], "R": st["R"]})
df_len = pd.DataFrame(length_records)
df_len.to_csv(OUT_CSV / "04_length_sweep.csv", index=False)
print(df_len.to_string(index=False))

# --- Edge removal sensitivity at both truncations ---
baselines, edge_summ, edge_tables = {}, {}, []
for L in (L_ARTICLE, L_FULL):
    st0 = compute_R(G, entities, max_length=L)
    R0 = st0["R"]
    baselines[L] = {"Om_DAG": int(st0["total_paths"]),
                    "Om_sem": int(st0["admitted_paths"]), "R": float(R0)}
    print(f"\n--- Edge removal at L={L}: baseline |Ω0|={st0['total_paths']}, "
          f"|Ω_phase|={st0['admitted_paths']}, R={R0:.4f} ---")
    recs = []
    for u, v, data in G.edges(data=True):
        G_tmp = G.copy()
        G_tmp.remove_edge(u, v)
        st = compute_R(G_tmp, entities, max_length=L)
        recs.append({"L": L, "edge_u": u, "edge_v": v,
                     "provenance": data.get("provenance", "unknown"),
                     "Om_DAG": st["total_paths"], "Om_sem": st["admitted_paths"],
                     "R": st["R"], "delta_R": st["R"] - R0})
    d = pd.DataFrame(recs)
    edge_tables.append(d)
    edge_summ[L] = {
        "n_edges": int(len(d)),
        "R_min": float(d["R"].min()), "R_max": float(d["R"].max()),
        "R_mean": float(d["R"].mean()), "R_std": float(d["R"].std()),
        "delta_R_mean": float(d["delta_R"].mean()),
        "max_abs_delta_R": float(d["delta_R"].abs().max()),
        "n_edges_abs_delta_R_gt_0.05": int((d["delta_R"].abs() > 0.05).sum()),
        "n_edges_R_below_0.5": int((d["R"] < 0.5).sum()),
    }
    print(f"  R range after removal: [{d['R'].min():.4f}, {d['R'].max():.4f}]; "
          f"max |ΔR| = {d['delta_R'].abs().max():.4f}; "
          f"edges with |ΔR|>0.05: {edge_summ[L]['n_edges_abs_delta_R_gt_0.05']}/{len(d)}")

df_edges = pd.concat(edge_tables, ignore_index=True)
df_edges.to_csv(OUT_CSV / "04_edge_removal_sensitivity.csv", index=False)

# --- Figure ---
if plt is not None:
    try:
        fig, axes = plt.subplots(1, 2, figsize=(10, 4))
        ax = axes[0]
        for L, col in ((L_ARTICLE, "#4393c3"), (L_FULL, "#762a83")):
            d = df_edges[df_edges["L"] == L]
            ax.hist(d["R"], bins=15, color=col, edgecolor="white", alpha=0.6, label=f"L={L}")
            ax.axvline(baselines[L]["R"], color=col, lw=2, linestyle="--")
        ax.set_xlabel("R after single edge removal")
        ax.set_ylabel("Count")
        ax.set_title("Edge-removal sensitivity (dashed: intact DAG)")
        ax.legend(fontsize=9)

        ax = axes[1]
        ax.plot(df_len["lmax"], df_len["R"], "o-", color="#4393c3", markersize=4, label="R(ℓ_max)")
        ax.axvline(L_ARTICLE, color="gray", lw=1, linestyle=":", label=f"article L={L_ARTICLE}")
        ax.axvline(L_FULL, color="#762a83", lw=1, linestyle=":", label=f"longest path L={L_FULL}")
        ax.set_xlabel("Max path length ℓ_max")
        ax.set_ylabel("R = |Ω_phase| / |Ω0|")
        ax.set_title("R depends on the truncation length")
        ax.legend(fontsize=8)
        plt.tight_layout()
        fig.savefig(OUT / "04_robustness.pdf", bbox_inches="tight")
        fig.savefig(OUT / "04_robustness.png", dpi=150, bbox_inches="tight")
        plt.close(fig)
        print("\n  Saved: 04_robustness.pdf/.png")
    except Exception as _fig_err:
        print(f"  [figures skipped] {type(_fig_err).__name__}: {_fig_err}")

om_sem_ge9 = df_len[df_len["lmax"] >= 9]["Om_sem"]
report = {
    "stage": "04_path_robustness",
    "L_article": L_ARTICLE,
    "L_full": int(L_FULL),
    "baseline": {str(k): v for k, v in baselines.items()},
    "edge_removal": {str(k): v for k, v in edge_summ.items()},
    "length_sweep": {
        "lmax_range": [1, 30],
        "R_at_L_article": float(df_len.loc[df_len["lmax"] == L_ARTICLE, "R"].iloc[0]),
        "R_at_L_full": float(df_len.loc[df_len["lmax"] == L_FULL, "R"].iloc[0]),
        "R_min_over_sweep": float(df_len["R"].min()),
        "R_max_over_sweep_lmax_ge_9": float(df_len.loc[df_len["lmax"] >= 9, "R"].max()),
        "Om_phase_constant_for_lmax_ge_9": bool(om_sem_ge9.nunique() == 1),
        "Om_phase_value_for_lmax_ge_9": int(om_sem_ge9.iloc[0]),
        "R_independent_of_lmax": bool(df_len.loc[df_len["lmax"] >= 9, "R"].nunique() == 1),
    },
}
with open(OUT_CSV / "04_robustness_report.json", "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2)

print("\n" + "=" * 60)
print("Etapa 04 completada.")
