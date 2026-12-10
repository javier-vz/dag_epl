#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
07_null_models.py
=================
Etapa 07: Modelos nulos y significación estadística.
Responde a R2.4.

Implementa Nulo A (permutación global), Nulo B (permutación intra-frame).
"""

import sys, csv, json, random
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
from scipy import stats as scipy_stats

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from ritualdag.loader import load_ttl
from ritualdag.dag import build_dag
from ritualdag.paths import enumerate_paths, C_f, C_q, survival_stats
from ritualdag.energy import boltzmann_entropy, path_energy
from ritualdag.nullmodels import permute_attributes_global, permute_order_within_frames

DATA_RAW = ROOT / "data" / "raw"
from ritualdag.loader import DEFAULT_TTL
TTL_PATH = DEFAULT_TTL

OUT_T = ROOT / "results" / "tables"
OUT_F = ROOT / "results" / "figures"
OUT_T.mkdir(parents=True, exist_ok=True)
OUT_F.mkdir(parents=True, exist_ok=True)

N_PERM_HIST  = 200    # reproduce historical null
N_PERM_NEW   = 2000   # new controls
BETAS        = np.linspace(0, 10, 500)
MAX_L        = 15

print("=" * 60)
print("ETAPA 07 — Modelos nulos")
print("=" * 60)

g, entities = load_ttl(TTL_PATH)
G, frame_events = build_dag(g, entities)
nodes_in_dag = list(G.nodes())

all_paths = enumerate_paths(G, max_length=MAX_L)
Cf_Cq = lambda p, ent: C_f(p, ent) and C_q(p, ent)
admissible = [p for p in all_paths if Cf_Cq(p, entities)]
R_emp = len(admissible) / len(all_paths)

print(f"  Empirical: |Ω_DAG|={len(all_paths)}, |Ω_sem|={len(admissible)}, R={R_emp:.4f}")

# ─── NULL A: global permutation (historical, N=200) ─────────────────────────
print(f"\n--- Null A: global attribute permutation (N={N_PERM_HIST}) ---")
R_null_A = np.zeros(N_PERM_HIST)
H_null_A = np.zeros((N_PERM_HIST, len(BETAS)))

for i in range(N_PERM_HIST):
    perm = permute_attributes_global(entities, nodes_in_dag, seed=42 + i)
    adm = [p for p in all_paths if Cf_Cq(p, perm)]
    R_null_A[i] = len(adm) / len(all_paths) if all_paths else 0.0
    for j, beta in enumerate(BETAS):
        H_null_A[i, j] = boltzmann_entropy(all_paths, perm, beta)
    if (i + 1) % 50 == 0:
        print(f"  Null A: {i+1}/{N_PERM_HIST}")

null_A_mean = R_null_A.mean()
null_A_std  = R_null_A.std()
z_A = (R_emp - null_A_mean) / (null_A_std + 1e-12)
p_A = (np.sum(R_null_A >= R_emp) + 1) / (N_PERM_HIST + 1)

print(f"  Null A R: mean={null_A_mean:.4f} ± {null_A_std:.4f}")
print(f"  z-score = {z_A:.2f}, p-value = {p_A:.4f}")
print(f"  N permutations >= empirical R: {np.sum(R_null_A >= R_emp)}/{N_PERM_HIST}")

# ─── NULL B: permutation within frames (N=2000) ──────────────────────────────
print(f"\n--- Null B: intra-frame order permutation (N={N_PERM_NEW}) ---")
R_null_B = np.zeros(N_PERM_NEW)

for i in range(N_PERM_NEW):
    perm = permute_order_within_frames(entities, nodes_in_dag, frame_events, seed=100 + i)
    adm = [p for p in all_paths if Cf_Cq(p, perm)]
    R_null_B[i] = len(adm) / len(all_paths) if all_paths else 0.0
    if (i + 1) % 500 == 0:
        print(f"  Null B: {i+1}/{N_PERM_NEW}")

null_B_mean = R_null_B.mean()
null_B_std  = R_null_B.std()
z_B = (R_emp - null_B_mean) / (null_B_std + 1e-12)
p_B = (np.sum(R_null_B >= R_emp) + 1) / (N_PERM_NEW + 1)

print(f"  Null B R: mean={null_B_mean:.4f} ± {null_B_std:.4f}")
print(f"  z-score = {z_B:.2f}, p-value = {p_B:.4f}")
print(f"  N permutations >= empirical R: {np.sum(R_null_B >= R_emp)}/{N_PERM_NEW}")

# ─── Figures ─────────────────────────────────────────────────────────────────
# Figure: Null A histogram
if plt is not None:
    try:
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.hist(R_null_A, bins=25, color="#888888", alpha=0.75, edgecolor="white",
                label=f"Null A (N={N_PERM_HIST})\nmean={null_A_mean:.3f}±{null_A_std:.3f}")
        ax.axvline(R_emp, color="#c0392b", lw=2.0,
                   label=f"Empirical R={R_emp:.3f}\nz={z_A:.1f}, p={p_A:.4f}")
        ax.set_xlabel("Contraction ratio R")
        ax.set_ylabel("Count")
        ax.legend(fontsize=8)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        fig.tight_layout()
        fig.savefig(OUT_F / "07_null_A_histogram.pdf", bbox_inches="tight")
        fig.savefig(OUT_F / "07_null_A_histogram.png", dpi=150, bbox_inches="tight")
        plt.close()
    except Exception as _fig_err:
        print(f"  [figures skipped] {type(_fig_err).__name__}: {_fig_err}")

# Figure: Null entropy
H_dag_full = np.array([boltzmann_entropy(all_paths, entities, b) for b in BETAS])
H_sem_full = np.array([boltzmann_entropy(admissible, entities, b) for b in BETAS])
null_A_H_mean = H_null_A.mean(axis=0)
null_A_H_std  = H_null_A.std(axis=0)

with open(OUT_T / "07_null_entropy_curves.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["beta", "H_Omega0", "H_Omega_phase", "nullA_H_mean", "nullA_H_std"])
    for row in zip(BETAS, H_dag_full, H_sem_full, null_A_H_mean, null_A_H_std):
        w.writerow([f"{x:.6g}" for x in row])
print("  Saved: 07_null_entropy_curves.csv")

if plt is not None:
    try:
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.plot(BETAS, H_dag_full, "-", color="#2563a8", lw=2,
                label=r"$H_\beta(\Omega_0)$")
        ax.plot(BETAS, H_sem_full, "-", color="#e05c3a", lw=2,
                label=r"$H_\beta(\Omega_\mathrm{phase})$")
        ax.plot(BETAS, null_A_H_mean, "--", color="#888888", lw=1.5,
                label=r"Null mean $\pm$ 1 s.d.")
        ax.fill_between(BETAS, null_A_H_mean - null_A_H_std,
                        null_A_H_mean + null_A_H_std, alpha=0.18, color="#888888")
        ax.set_xlabel(r"Inverse temperature $\beta$")
        ax.set_ylabel(r"$H_\beta$")
        ax.legend(fontsize=8)
        ax.grid(alpha=0.2, linestyle="--")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        fig.tight_layout()
        fig.savefig(OUT_F / "07_null_entropy.pdf", bbox_inches="tight")
        fig.savefig(OUT_F / "07_null_entropy.png", dpi=150, bbox_inches="tight")
        plt.close()
        print(f"\n  Saved figures: 07_null_A_histogram, 07_null_entropy")
    except Exception as _fig_err:
        print(f"  [figures skipped] {type(_fig_err).__name__}: {_fig_err}")

# ─── R_l null ────────────────────────────────────────────────────────────────
# Compute R_l profile for each Null A permutation
from ritualdag.paths import count_by_length
all_by_len = count_by_length(all_paths)
lengths = sorted(all_by_len.keys())
R_l_null_A = np.zeros((N_PERM_HIST, len(lengths)))

for i in range(N_PERM_HIST):
    perm = permute_attributes_global(entities, nodes_in_dag, seed=42 + i)
    adm = [p for p in all_paths if Cf_Cq(p, perm)]
    adm_by_len = count_by_length(adm)
    for j, l in enumerate(lengths):
        R_l_null_A[i, j] = adm_by_len.get(l, 0) / all_by_len[l]

null_Rl_mean = R_l_null_A.mean(axis=0)
null_Rl_std  = R_l_null_A.std(axis=0)

# Empirical R_l
adm_by_len_emp = count_by_length(admissible)
Rl_emp = [adm_by_len_emp.get(l, 0) / all_by_len[l] for l in lengths]

with open(OUT_T / "07_null_Rl_profile.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["length", "n_paths", "R_l_empirical", "R_l_nullA_mean", "R_l_nullA_std"])
    for j, l in enumerate(lengths):
        w.writerow([l, all_by_len[l], f"{Rl_emp[j]:.4f}",
                    f"{null_Rl_mean[j]:.4f}", f"{null_Rl_std[j]:.4f}"])
print("  Saved: 07_null_Rl_profile.csv")

if plt is not None:
    try:
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.plot(lengths, Rl_emp, "o-", color="#1a7a3f", lw=2, ms=6, label="Empirical $R_\\ell$")
        ax.fill_between(lengths, null_Rl_mean - null_Rl_std, null_Rl_mean + null_Rl_std,
                        color="#888888", alpha=0.3, label="Null mean ± 1 s.d.")
        ax.plot(lengths, null_Rl_mean, "--", color="#888888", lw=1.2)
        ax.set_xlabel(r"Path length $\ell$")
        ax.set_ylabel(r"$R_\ell$")
        ax.legend(fontsize=9)
        ax.set_ylim(-0.05, 1.08)
        ax.grid(alpha=0.25, linestyle="--")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        fig.tight_layout()
        fig.savefig(OUT_F / "07_null_Rl.pdf", bbox_inches="tight")
        fig.savefig(OUT_F / "07_null_Rl.png", dpi=150, bbox_inches="tight")
        plt.close()
        print("  Saved: 07_null_Rl.pdf / .png")
    except Exception as _fig_err:
        print(f"  [figures skipped] {type(_fig_err).__name__}: {_fig_err}")

# ─── Save CSVs ───────────────────────────────────────────────────────────────
summary = {
    "null_A": {
        "n_perm": N_PERM_HIST,
        "R_mean": float(null_A_mean),
        "R_std":  float(null_A_std),
        "z_score": float(z_A),
        "p_value": float(p_A),
        "n_exceeding": int(np.sum(R_null_A >= R_emp)),
    },
    "null_B": {
        "n_perm": N_PERM_NEW,
        "R_mean": float(null_B_mean),
        "R_std":  float(null_B_std),
        "z_score": float(z_B),
        "p_value": float(p_B),
        "n_exceeding": int(np.sum(R_null_B >= R_emp)),
    },
    "empirical_R": float(R_emp),
}

with open(OUT_T / "07_null_model_summary.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["model","n_perm","R_mean","R_std","z_score","p_value","n_exceeding"])
    for model, res in summary.items():
        if model == "empirical_R":
            continue
        w.writerow([model, res["n_perm"], f"{res['R_mean']:.4f}", f"{res['R_std']:.4f}",
                    f"{res['z_score']:.2f}", f"{res['p_value']:.4f}", res["n_exceeding"]])
print("  Saved: 07_null_model_summary.csv")

with open(OUT_T / "07_empirical_significance.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["statistic","value"])
    w.writerow(["empirical_R", R_emp])
    w.writerow(["null_A_z", z_A])
    w.writerow(["null_A_p", p_A])
    w.writerow(["null_B_z", z_B])
    w.writerow(["null_B_p", p_B])

# ─── Sensitivity: same null models on the complete (untruncated) path space ──
# Stage 04 shows R depends on the truncation length. The article uses L=15;
# the longest DAG path is 25, so L=25 enumerates every source-rooted path.
# Same permutation seeds and N as above; only R is recomputed.
import networkx as _nx
L_FULL = _nx.dag_longest_path_length(G)
print(f"\n--- Sensitivity: null models on the full path space (L={L_FULL}) ---")
paths_full = enumerate_paths(G, max_length=L_FULL)
R_emp_full = sum(1 for p in paths_full if Cf_Cq(p, entities)) / len(paths_full)
print(f"  Empirical at L={L_FULL}: |Ω0|={len(paths_full)}, R={R_emp_full:.4f}")

rows_full = []
for name, n_perm, seed0, permfn in (
    ("null_A", N_PERM_HIST, 42,
     lambda s: permute_attributes_global(entities, nodes_in_dag, seed=s)),
    ("null_B", N_PERM_NEW, 100,
     lambda s: permute_order_within_frames(entities, nodes_in_dag, frame_events, seed=s)),
):
    Rn = np.array([sum(1 for p in paths_full if Cf_Cq(p, permfn(seed0 + i))) / len(paths_full)
                   for i in range(n_perm)])
    n_ex = int(np.sum(Rn >= R_emp_full))
    z = (R_emp_full - Rn.mean()) / (Rn.std() + 1e-12)
    pval = (n_ex + 1) / (n_perm + 1)
    print(f"  {name}: R_null={Rn.mean():.4f} ± {Rn.std():.4f}, z={z:.2f}, p={pval:.4f}, "
          f"exceeding={n_ex}/{n_perm}")
    rows_full.append([name, L_FULL, n_perm, f"{R_emp_full:.4f}", f"{Rn.mean():.4f}",
                      f"{Rn.std():.4f}", f"{z:.2f}", f"{pval:.4f}", n_ex])

with open(OUT_T / "07_null_model_summary_full_length.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["model", "L", "n_perm", "R_empirical", "R_mean", "R_std",
                "z_score", "p_value", "n_exceeding"])
    w.writerows(rows_full)
print("  Saved: 07_null_model_summary_full_length.csv")

print(f"\n{'='*60}")
print("Etapa 07 completada.")
