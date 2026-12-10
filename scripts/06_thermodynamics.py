"""
ETAPA 06 — Termodinámica del ensamble
Addresses: R2.7 (thermodynamic interpretation), R2.8 (Boltzmann ensemble finite-size)

Computes full thermodynamic curves: Z(β), S(β), Cv(β), <E>(β).
Identifies β* at Cv peak, entropy inflection, ΔH<5% criterion.
Plots canonical EPL-style thermodynamic figure.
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
from scipy.signal import argrelmax

from ritualdag.loader import load_ttl
from ritualdag.dag import build_dag
from ritualdag.paths import enumerate_paths, apply_constraint
from ritualdag.energy import path_energy, thermodynamic_curves, DEFAULT_PARAMS

OUT = Path("results/figures")
OUT_CSV = Path("results/tables")
from ritualdag.loader import DEFAULT_TTL
TTL = DEFAULT_TTL

print("=" * 60)
print("ETAPA 06 — Termodinámica del ensamble")
print("=" * 60)

g, entities = load_ttl(TTL)
G, frame_events = build_dag(g, entities)
paths_all = enumerate_paths(G, max_length=15)   # L=15 as in article
params = DEFAULT_PARAMS.copy()

beta_grid = np.linspace(0.01, 6.0, 600)

print(f"\n  Computing thermodynamic curves over β ∈ [0.01, 6.0] ({len(beta_grid)} points)...")
thermo = thermodynamic_curves(paths_all, entities, beta_grid, params=params)

# Unpack
S = np.array(thermo["entropy"])
Cv = np.array(thermo["heat_capacity"])
E_mean = np.array(thermo["mean_energy"])
lnZ = np.array(thermo["log_partition"])

# --- Critical points ---
# β* from Cv peak
idx_cv_peak = np.argmax(Cv)
beta_star_cv = float(beta_grid[idx_cv_peak])

# β* from entropy inflection (second derivative zero)
dS = np.gradient(S, beta_grid)
ddS = np.gradient(dS, beta_grid)
# Find where ddS changes sign (inflection)
sign_changes = np.where(np.diff(np.sign(ddS)))[0]
beta_inflection = float(beta_grid[sign_changes[0]]) if len(sign_changes) > 0 else float("nan")

# β* from ΔH < 5% criterion
H_0 = S[0]
H_inf = S[-1]
delta_H_total = H_0 - H_inf
threshold = H_inf + 0.05 * delta_H_total
idx_absorbed = np.where(S <= threshold)[0]
beta_absorbed = float(beta_grid[idx_absorbed[0]]) if len(idx_absorbed) > 0 else float("nan")

print(f"\n  β* (Cv peak):              {beta_star_cv:.4f}")
print(f"  β* (entropy inflection):   {beta_inflection:.4f}")
print(f"  β* (ΔH < 5% criterion):    {beta_absorbed:.4f}")
print(f"  S(β→0):                    {H_0:.4f} nats")
print(f"  S(β→∞):                    {H_inf:.4f} nats")
print(f"  S(β_min) − S(β_max) on Ω0: {delta_H_total:.4f} nats  (≈ ΔH₀ only as β_max → ∞)")
print(f"  Cv_max:                    {Cv[idx_cv_peak]:.4f}")

# Save full thermo table
df_thermo = pd.DataFrame({
    "beta": beta_grid,
    "S": S,
    "Cv": Cv,
    "E_mean": E_mean,
    "lnZ": lnZ,
})
df_thermo.to_csv(OUT_CSV / "06_thermodynamic_curves.csv", index=False)

# --- Finite-size analysis ---
# Split paths into sub-ensembles by length
print("\n--- Finite-size analysis by path length ---")
length_thermo = []
for L in range(1, 26):
    paths_L = [p for p in paths_all if len(p) == L]
    if len(paths_L) == 0:
        continue
    beta_short = np.linspace(0.01, 6.0, 200)
    thermo_L = thermodynamic_curves(paths_L, entities, beta_short, params=params)
    S_L = np.array(thermo_L["entropy"])
    Cv_L = np.array(thermo_L["heat_capacity"])
    idx_pk = np.argmax(Cv_L)
    length_thermo.append({
        "path_length": L,
        "n_paths": len(paths_L),
        "S_max": float(S_L[0]),
        "S_min": float(S_L[-1]),
        "delta_S": float(S_L[0] - S_L[-1]),
        "beta_star_cv": float(beta_short[idx_pk]),
        "Cv_max": float(Cv_L[idx_pk]),
    })
df_length = pd.DataFrame(length_thermo)
df_length.to_csv(OUT_CSV / "06_finite_size_thermo.csv", index=False)
print(df_length.to_string(index=False))

# --- Figures ---
if plt is not None:
    try:
        fig, axes = plt.subplots(2, 2, figsize=(11, 8))

        # 1. Entropy S(β)
        ax = axes[0, 0]
        ax.plot(beta_grid, S, "b-", lw=2)
        ax.axvline(beta_star_cv, color="r", lw=1.5, linestyle="--", label=f"β*(Cv)={beta_star_cv:.2f}")
        if not np.isnan(beta_inflection):
            ax.axvline(beta_inflection, color="g", lw=1.5, linestyle=":", label=f"β*(infl)={beta_inflection:.2f}")
        ax.axhline(H_0, color="gray", lw=1, linestyle="--", alpha=0.5)
        ax.axhline(H_inf, color="gray", lw=1, linestyle="--", alpha=0.5)
        ax.set_xlabel("β (inverse temperature)")
        ax.set_ylabel("S(β) [nats]")
        ax.set_title("Boltzmann entropy S(β)")
        ax.legend(fontsize=8)

        # 2. Heat capacity Cv(β)
        ax = axes[0, 1]
        ax.plot(beta_grid, Cv, "r-", lw=2)
        ax.axvline(beta_star_cv, color="r", lw=1.5, linestyle="--", alpha=0.6, label=f"β*={beta_star_cv:.2f}")
        ax.set_xlabel("β")
        ax.set_ylabel("C_v(β)")
        ax.set_title("Heat capacity C_v(β)")
        ax.legend(fontsize=8)

        # 3. Mean energy <E>(β)
        ax = axes[1, 0]
        ax.plot(beta_grid, E_mean, "k-", lw=2)
        ax.axvline(beta_star_cv, color="r", lw=1.5, linestyle="--", alpha=0.6, label=f"β*={beta_star_cv:.2f}")
        ax.set_xlabel("β")
        ax.set_ylabel("⟨E⟩(β)")
        ax.set_title("Mean path energy ⟨E⟩(β)")
        ax.legend(fontsize=8)

        # 4. β* by path length (finite-size)
        ax = axes[1, 1]
        valid_L = df_length[df_length["n_paths"] > 1]
        ax.scatter(valid_L["path_length"], valid_L["beta_star_cv"],
                   c=valid_L["n_paths"], cmap="viridis", s=60, zorder=3)
        ax.axhline(beta_star_cv, color="r", lw=1.5, linestyle="--",
                   label=f"Full ensemble β*={beta_star_cv:.2f}", alpha=0.7)
        ax.set_xlabel("Path length L")
        ax.set_ylabel("β*(Cv) for sub-ensemble")
        ax.set_title("Finite-size: β* vs path length")
        ax.legend(fontsize=8)

        plt.suptitle("Boltzmann Ensemble Thermodynamics — Qoyllur Rit'i DAG", fontsize=11, y=1.01)
        plt.tight_layout()
        fig.savefig(OUT / "06_thermodynamics.pdf", bbox_inches="tight")
        fig.savefig(OUT / "06_thermodynamics.png", dpi=150, bbox_inches="tight")
        plt.close(fig)
        print(f"\n  Saved: 06_thermodynamics.pdf/.png")
    except Exception as _fig_err:
        print(f"  [figures skipped] {type(_fig_err).__name__}: {_fig_err}")

report = {
    "stage": "06_thermodynamics",
    "beta_star_cv": beta_star_cv,
    "beta_star_inflection": beta_inflection,
    "beta_absorbed": beta_absorbed,
    "S_0": float(H_0),
    "S_inf": float(H_inf),
    "delta_H_0": float(delta_H_total),
    "Cv_max": float(Cv[idx_cv_peak]),
}
with open(OUT_CSV / "06_thermodynamics_report.json", "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2)

print("\n" + "=" * 60)
print("Etapa 06 completada.")
