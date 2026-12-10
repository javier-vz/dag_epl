#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
03_compare_constraints.py
=========================
Etapa 03: Comparación de restricciones temporales.
Responde a R2.1, R2.4.a, R2.9.e.

Implementa y compara 5 variantes de restricciones.
"""

import sys, csv, json
from pathlib import Path
import numpy as np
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

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from ritualdag.loader import load_ttl
from ritualdag.dag import build_dag
from ritualdag.paths import enumerate_paths, count_by_length, survival_stats, CONSTRAINT_REGISTRY

DATA_RAW = ROOT / "data" / "raw"
from ritualdag.loader import DEFAULT_TTL
TTL_PATH = DEFAULT_TTL

OUT_T = ROOT / "results" / "tables"
OUT_F = ROOT / "results" / "figures"
OUT_T.mkdir(parents=True, exist_ok=True)
OUT_F.mkdir(parents=True, exist_ok=True)

print("=" * 60)
print("ETAPA 03 — Comparación de restricciones")
print("=" * 60)

g, entities = load_ttl(TTL_PATH)
G, _ = build_dag(g, entities)
all_paths = enumerate_paths(G, max_length=15)
print(f"  |Ω_DAG| = {len(all_paths)}")

constraints = {
    "none":  lambda path, ent: True,
    "Cf":    CONSTRAINT_REGISTRY["Cf"],
    "Cq":    CONSTRAINT_REGISTRY["Cq"],
    "CfCq":  CONSTRAINT_REGISTRY["CfCq"],
    "Clex":  CONSTRAINT_REGISTRY["Clex"],
}

lengths = sorted(set(len(p)-1 for p in all_paths))
results = {}
all_counts = count_by_length(all_paths)

print(f"\n{'Constraint':8s} | {'Total':5s} | {'Admitted':8s} | {'R':6s} | {'Onset':5s} | {'Absorb':6s}")
print("-" * 55)

for name, fn in constraints.items():
    adm = [p for p in all_paths if fn(p, entities)]
    ss = survival_stats(all_paths, adm)
    results[name] = {
        "admitted": len(adm),
        "rejected": len(all_paths) - len(adm),
        "R": ss["R"],
        "R_l": ss["R_l"],
        "onset": ss["onset_length"],
        "absorbing": ss["absorbing_length"],
    }
    print(f"{name:8s} | {len(all_paths):5d} | {len(adm):8d} | "
          f"{ss['R']:6.4f} | {str(ss['onset_length']):5s} | {str(ss['absorbing_length']):6s}")

# ─── Figure ──────────────────────────────────────────────────────────────────
if plt is not None:
    try:
        fig, ax = plt.subplots(figsize=(7, 4))
        colors = {"none": "gray", "Cf": "blue", "Cq": "green", "CfCq": "red", "Clex": "purple"}
        labels = {"none": "No constraint", "Cf": r"$C_f$ (frame mono.)",
                  "Cq": r"$C_q$ (phase mono.)", "CfCq": r"$C_f \wedge C_q$ (article)",
                  "Clex": r"$C_\mathrm{lex}$ (lex order)"}
        for name, res in results.items():
            Rl = res["R_l"]
            ls_plot = sorted(Rl.keys())
            ax.plot(ls_plot, [Rl[l] for l in ls_plot], "o-",
                    color=colors[name], label=labels[name], lw=1.6, ms=5)

        ax.set_xlabel(r"Path length $\ell$")
        ax.set_ylabel(r"$R_\ell$ (survival ratio)")
        ax.set_ylim(-0.05, 1.08)
        ax.legend(fontsize=8)
        ax.grid(alpha=0.25, linestyle="--")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        fig.tight_layout()
        fig.savefig(OUT_F / "03_constraint_sensitivity.pdf", bbox_inches="tight")
        fig.savefig(OUT_F / "03_constraint_sensitivity.png", dpi=150, bbox_inches="tight")
        plt.close()
        print(f"\n  Saved: results/figures/03_constraint_sensitivity.pdf")
    except Exception as _fig_err:
        print(f"  [figures skipped] {type(_fig_err).__name__}: {_fig_err}")

# ─── Save CSVs ───────────────────────────────────────────────────────────────
with open(OUT_T / "03_constraint_comparison.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["constraint","total","admitted","rejected","R","onset_l","absorbing_l"])
    for name, res in results.items():
        w.writerow([name, len(all_paths), res["admitted"], res["rejected"],
                    f"{res['R']:.4f}", res["onset"], res["absorbing"]])
print("  Saved: 03_constraint_comparison.csv")

# 03_constraints_by_length.csv
with open(OUT_T / "03_constraints_by_length.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    header = ["length", "n_total"] + [f"R_l_{name}" for name in constraints]
    w.writerow(header)
    for l in lengths:
        row = [l, all_counts.get(l, 0)]
        for name, res in results.items():
            row.append(f"{res['R_l'].get(l, 'NA'):.4f}" if l in res["R_l"] else "NA")
        w.writerow(row)
print("  Saved: 03_constraints_by_length.csv")

# 03_rejected_paths.csv — paths rejected by CfCq
adm_CfCq = [p for p in all_paths if CONSTRAINT_REGISTRY["CfCq"](p, entities)]
rejected = [p for p in all_paths if not CONSTRAINT_REGISTRY["CfCq"](p, entities)]
with open(OUT_T / "03_rejected_paths.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["path_id","length","violates_Cf","violates_Cq","path_str"])
    from ritualdag.paths import C_f, C_q
    for i, p in enumerate(rejected):
        w.writerow([i, len(p)-1,
                    not C_f(p, entities), not C_q(p, entities),
                    " -> ".join(p)])
print("  Saved: 03_rejected_paths.csv")

# Key question answer
print(f"\n--- KEY QUESTION (R2.1 / R2.4.a) ---")
print(f"  Contraction under CfCq (original): R = {results['CfCq']['R']:.4f}")
print(f"  Contraction under Cq only        : R = {results['Cq']['R']:.4f}")
print(f"  Contraction under Clex           : R = {results['Clex']['R']:.4f}")
print(f"  Under Clex, q can RESET when f advances.")
print(f"  Under Cq, global monotonicity kills all inter-frame q-resets.")
print(f"  The article uses Cq, which is the stricter of the two.")
print(f"  This is a design choice that must be justified ethnographically.")

print(f"\n{'='*60}")
print("Etapa 03 completada.")
