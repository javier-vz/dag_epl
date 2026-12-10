"""
ETAPA 05 — Auditoría del modelo energético
Addresses: R2.5 (energy parameter sensitivity), R2.6 (alternative energy functions)

Sweeps lambda_q and lambda_f, computes beta* and ΔH for each.
Also computes per-path energy decomposition.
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
from itertools import product as cartesian

from ritualdag.loader import load_ttl
from ritualdag.dag import build_dag
from ritualdag.paths import enumerate_paths, apply_constraint
from ritualdag.energy import path_energy, thermodynamic_curves, DEFAULT_PARAMS

OUT = Path("results/figures")
OUT_CSV = Path("results/tables")
from ritualdag.loader import DEFAULT_TTL
TTL = DEFAULT_TTL

print("=" * 60)
print("ETAPA 05 — Auditoría del modelo energético")
print("=" * 60)

g, entities = load_ttl(TTL)
G, frame_events = build_dag(g, entities)
paths_all = enumerate_paths(G, max_length=15)   # L=15 as in article
paths_sem = apply_constraint(paths_all, entities, "Cq")

# --- Per-path energy decomposition at default params ---
print("\n--- Per-path energy decomposition (default params) ---")
params = DEFAULT_PARAMS.copy()
records = []
for path in paths_all:
    E_total, components = path_energy(path, entities, params=params, return_components=True)
    is_admitted = any(sp == path for sp in paths_sem)
    records.append({
        "path_len": len(path),
        "E_total": E_total,
        "E_type": components["type"],
        "E_frame": components["frame"],
        "E_order": components["order"],
        "E_dual": components["dual"],
        "admitted": is_admitted,
    })
df_paths = pd.DataFrame(records)
df_paths.to_csv(OUT_CSV / "05_path_energies.csv", index=False)
print(f"  Total paths: {len(df_paths)}")
print(f"  Admitted paths: {df_paths['admitted'].sum()}")
print(f"  Energy of admitted paths: {df_paths[df_paths['admitted']]['E_total'].describe().to_dict()}")
print(f"  Energy of rejected paths: {df_paths[~df_paths['admitted']]['E_total'].describe().to_dict()}")
print(f"\n  Energy component means (all paths):")
for col in ["E_type", "E_frame", "E_order", "E_dual"]:
    print(f"    {col}: {df_paths[col].mean():.4f} ± {df_paths[col].std():.4f}")

# --- Parameter sensitivity sweep ---
print("\n--- Parameter sensitivity sweep (lambda_q × lambda_f) ---")
lambda_q_vals = [0.5, 1.0, 2.0, 3.0, 5.0]
lambda_f_vals = [0.5, 1.0, 2.0, 3.0, 5.0]
beta_grid = np.linspace(0.0, 5.0, 300)

sweep_records = []
for lq, lf in cartesian(lambda_q_vals, lambda_f_vals):
    p = params.copy()
    p["lambda_q"] = lq
    p["lambda_f"] = lf
    try:
        thermo = thermodynamic_curves(paths_all, entities, beta_grid, params=p)
        beta_star = thermo["beta_star_cv"]
        delta_H_0 = float(thermo["entropy"][0] - thermo["entropy"][-1])
        sweep_records.append({
            "lambda_q": lq,
            "lambda_f": lf,
            "beta_star_cv": beta_star,
            "delta_H_0": delta_H_0,
        })
    except Exception as e:
        sweep_records.append({
            "lambda_q": lq,
            "lambda_f": lf,
            "beta_star_cv": float("nan"),
            "delta_H_0": float("nan"),
        })

df_sweep = pd.DataFrame(sweep_records)
df_sweep.to_csv(OUT_CSV / "05_energy_parameter_sweep.csv", index=False)

# Pivot for display
pivot_beta = df_sweep.pivot(index="lambda_q", columns="lambda_f", values="beta_star_cv")  # type: ignore
print("\n  β* (Cv peak) as function of (lambda_q, lambda_f):")
print(pivot_beta.to_string())

# --- Figures ---
if plt is not None:
    try:
        fig, axes = plt.subplots(1, 3, figsize=(14, 4))

        # 1. Energy distribution
        ax = axes[0]
        ax.hist(df_paths[~df_paths["admitted"]]["E_total"], bins=12,
                color="#d6604d", alpha=0.7, label="Rejected (Cq)", edgecolor="white")
        ax.hist(df_paths[df_paths["admitted"]]["E_total"], bins=12,
                color="#4393c3", alpha=0.7, label="Admitted (Cq)", edgecolor="white")
        ax.set_xlabel("Path energy E")
        ax.set_ylabel("Count")
        ax.set_title("Energy distribution by constraint status")
        ax.legend(fontsize=9)

        # 2. Beta* sensitivity heatmap
        ax = axes[1]
        data_heatmap = df_sweep.pivot(index="lambda_q", columns="lambda_f", values="beta_star_cv").values  # type: ignore
        im = ax.imshow(data_heatmap, aspect="auto", cmap="viridis", origin="lower")
        ax.set_xticks(range(len(lambda_f_vals)))
        ax.set_xticklabels(lambda_f_vals)
        ax.set_yticks(range(len(lambda_q_vals)))
        ax.set_yticklabels(lambda_q_vals)
        ax.set_xlabel("λ_f")
        ax.set_ylabel("λ_q")
        ax.set_title("β* (Cv peak) vs (λ_q, λ_f)")
        plt.colorbar(im, ax=ax)

        # 3. ΔH sensitivity heatmap
        ax = axes[2]
        data_dh = df_sweep.pivot(index="lambda_q", columns="lambda_f", values="delta_H_0").values  # type: ignore
        im2 = ax.imshow(data_dh, aspect="auto", cmap="plasma", origin="lower")
        ax.set_xticks(range(len(lambda_f_vals)))
        ax.set_xticklabels(lambda_f_vals)
        ax.set_yticks(range(len(lambda_q_vals)))
        ax.set_yticklabels(lambda_q_vals)
        ax.set_xlabel("λ_f")
        ax.set_ylabel("λ_q")
        ax.set_title("ΔH₀ (nats) vs (λ_q, λ_f)")
        plt.colorbar(im2, ax=ax)

        plt.tight_layout()
        fig.savefig(OUT / "05_energy_audit.pdf", bbox_inches="tight")
        fig.savefig(OUT / "05_energy_audit.png", dpi=150, bbox_inches="tight")
        plt.close(fig)
        print(f"\n  Saved: 05_energy_audit.pdf/.png")
    except Exception as _fig_err:
        print(f"  [figures skipped] {type(_fig_err).__name__}: {_fig_err}")

# Default params result
default_row = df_sweep[(df_sweep["lambda_q"] == 2.0) & (df_sweep["lambda_f"] == 3.0)]
if len(default_row):
    print(f"\n  Default (λ_q=2.0, λ_f=3.0): β*={default_row['beta_star_cv'].values[0]:.4f}, ΔH={default_row['delta_H_0'].values[0]:.4f}")

report = {
    "stage": "05_energy_audit",
    "default_params": params,
    "admitted_energy": {
        "mean": float(df_paths[df_paths["admitted"]]["E_total"].mean()),
        "std": float(df_paths[df_paths["admitted"]]["E_total"].std()),
    },
    "rejected_energy": {
        "mean": float(df_paths[~df_paths["admitted"]]["E_total"].mean()),
        "std": float(df_paths[~df_paths["admitted"]]["E_total"].std()),
    },
    "parameter_sweep": {
        "lambda_q_range": lambda_q_vals,
        "lambda_f_range": lambda_f_vals,
        "beta_star_range": [float(df_sweep["beta_star_cv"].min()),
                            float(df_sweep["beta_star_cv"].max())],
    },
}
with open(OUT_CSV / "05_energy_audit_report.json", "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2)

print("\n" + "=" * 60)
print("Etapa 05 completada.")
