"""
ETAPA 04 — Robustez del espacio de caminos
Addresses: R2.2 (sensitivity of R to topology), R2.3 (edge removal robustness)

For each edge, removes it and recomputes |Ω_DAG|, |Ω_sem|, R.
Also sweeps max_length to show R(ℓ) is stable.
"""
import sys
sys.path.insert(0, "src")
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

from ritualdag.loader import load_ttl
from ritualdag.dag import build_dag
from ritualdag.paths import enumerate_paths, apply_constraint, survival_stats

OUT = Path("results/figures")
OUT_CSV = Path("results/tables")
TTL = "data/raw/qoyllurity.ttl"

print("=" * 60)
print("ETAPA 04 — Robustez del espacio de caminos")
print("=" * 60)

g, entities = load_ttl(TTL)
G, frame_events = build_dag(g, entities)

def compute_R(G_tmp, entities, max_length=25):
    """Helper: enumerate all paths and apply Cq, return stats dict."""
    all_p = enumerate_paths(G_tmp, max_length=max_length)
    sem_p = apply_constraint(all_p, entities, "Cq")
    stats = survival_stats(all_p, sem_p)
    stats["total_paths"] = stats.pop("total")
    stats["admitted_paths"] = stats.pop("admissible")
    return stats

# --- Baseline ---
stats_base = compute_R(G, entities, max_length=25)
R_base = stats_base["R"]
Om_base = stats_base["total_paths"]
Om_sem_base = stats_base["admitted_paths"]
print(f"\nBaseline: |Ω_DAG|={Om_base}, |Ω_sem|={Om_sem_base}, R={R_base:.4f}")

# --- Edge removal sensitivity ---
print("\n--- Edge removal sensitivity ---")
records = []
edges = list(G.edges(data=True))
for u, v, data in edges:
    G_tmp = G.copy()
    G_tmp.remove_edge(u, v)
    try:
        stats_tmp = compute_R(G_tmp, entities, max_length=25)
        R_tmp = stats_tmp["R"]
        Om_tmp = stats_tmp["total_paths"]
        Om_sem_tmp = stats_tmp["admitted_paths"]
    except Exception:
        R_tmp = float("nan")
        Om_tmp = 0
        Om_sem_tmp = 0
    records.append({
        "edge_u": u,
        "edge_v": v,
        "provenance": data.get("provenance", "unknown"),
        "Om_DAG": Om_tmp,
        "Om_sem": Om_sem_tmp,
        "R": R_tmp,
        "delta_R": R_tmp - R_base if not np.isnan(R_tmp) else float("nan"),
    })

df_edges = pd.DataFrame(records)
df_edges.to_csv(OUT_CSV / "04_edge_removal_sensitivity.csv", index=False)
print(f"  Edge removal: {len(df_edges)} edges tested")
print(f"  R range after removal: [{df_edges['R'].min():.4f}, {df_edges['R'].max():.4f}]")
print(f"  Mean delta_R: {df_edges['delta_R'].mean():.4f} ± {df_edges['delta_R'].std():.4f}")

# --- Length sweep ---
print("\n--- Length sweep (ℓ_max = 10..30) ---")
length_records = []
for lmax in range(10, 31):
    stats_l = compute_R(G, entities, max_length=lmax)
    length_records.append({
        "lmax": lmax,
        "Om_DAG": stats_l["total_paths"],
        "Om_sem": stats_l["admitted_paths"],
        "R": stats_l["R"],
    })
df_len = pd.DataFrame(length_records)
df_len.to_csv(OUT_CSV / "04_length_sweep.csv", index=False)
print(df_len.to_string(index=False))

# --- Figure: edge-removal histogram ---
fig, axes = plt.subplots(1, 2, figsize=(10, 4))

ax = axes[0]
valid_R = df_edges["R"].dropna()
ax.hist(valid_R, bins=15, color="#4393c3", edgecolor="white", alpha=0.85)
ax.axvline(R_base, color="#d6604d", lw=2, linestyle="--", label=f"Empirical R={R_base:.3f}")
ax.set_xlabel("R after single edge removal")
ax.set_ylabel("Count")
ax.set_title("Edge-removal sensitivity")
ax.legend(fontsize=9)

ax = axes[1]
ax.plot(df_len["lmax"], df_len["R"], "o-", color="#4393c3", markersize=5)
ax.axhline(R_base, color="#d6604d", lw=1.5, linestyle="--", alpha=0.7, label=f"R={R_base:.3f} (ℓ_max=25)")
ax.set_xlabel("Max path length ℓ_max")
ax.set_ylabel("R (global)")
ax.set_title("R vs maximum path length")
ax.legend(fontsize=9)

plt.tight_layout()
fig.savefig(OUT / "04_robustness.pdf", bbox_inches="tight")
fig.savefig(OUT / "04_robustness.png", dpi=150, bbox_inches="tight")
plt.close(fig)
print(f"\n  Saved: 04_robustness.pdf/.png")

# --- Summary report ---
report = {
    "stage": "04_path_robustness",
    "baseline": {"Om_DAG": Om_base, "Om_sem": Om_sem_base, "R": R_base},
    "edge_removal": {
        "n_edges": len(df_edges),
        "R_min": float(df_edges["R"].min()),
        "R_max": float(df_edges["R"].max()),
        "R_mean": float(df_edges["R"].mean()),
        "R_std": float(df_edges["R"].std()),
        "delta_R_mean": float(df_edges["delta_R"].mean()),
    },
    "length_sweep": {
        "lmax_range": [10, 30],
        "R_at_lmax_25": float(df_len[df_len["lmax"] == 25]["R"].iloc[0]),
        "R_stable_above_lmax_9": bool((df_len[df_len["lmax"] >= 10]["R"] == R_base).all()),
    },
}
with open(OUT_CSV / "04_robustness_report.json", "w") as f:
    json.dump(report, f, indent=2)

print("\n" + "=" * 60)
print("Etapa 04 completada.")
