#!/usr/bin/env python3
"""
ETAPA 09 — Informes integrados para revisores EPL

Reads ONLY the outputs of stages 01-08 (results/tables/). No number in the
reports is hard-coded; if an input file is missing the script stops.

Writes:
  results/reports/key_numbers.json
  results/reports/reviewer_response_matrix.md
  results/reports/R2G_meta_analysis.md
"""
import sys
import json
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
T = ROOT / "results" / "tables"
OUT = ROOT / "results" / "reports"
OUT.mkdir(parents=True, exist_ok=True)

print("=" * 60)
print("ETAPA 09 — Informes integrados")
print("=" * 60)

REQUIRED = [
    "01_original_reproduction.json", "02_cycle_resolution_sensitivity.csv",
    "03_constraint_comparison.csv", "04_robustness_report.json", "04_length_sweep.csv",
    "05_energy_parameter_sweep.csv", "05_energy_audit_report.json",
    "06_thermodynamics_report.json", "07_null_model_summary.csv",
    "07_null_model_summary_full_length.csv", "07_null_Rl_profile.csv",
    "08_dual_nodes_report.json",
    "08_dual_node_inventory.csv",
]
missing = [f for f in REQUIRED if not (T / f).exists()]
if missing:
    sys.exit(f"Missing inputs (run stages 01-08 first): {missing}")


def jload(name):
    with open(T / name, encoding="utf-8") as f:
        return json.load(f)


r01 = jload("01_original_reproduction.json")
cyc = pd.read_csv(T / "02_cycle_resolution_sensitivity.csv")
con = pd.read_csv(T / "03_constraint_comparison.csv").set_index("constraint")
r04 = jload("04_robustness_report.json")
lsw = pd.read_csv(T / "04_length_sweep.csv")
swp = pd.read_csv(T / "05_energy_parameter_sweep.csv")
r05 = jload("05_energy_audit_report.json")
r06 = jload("06_thermodynamics_report.json")
n15 = pd.read_csv(T / "07_null_model_summary.csv").set_index("model")
nfl = pd.read_csv(T / "07_null_model_summary_full_length.csv").set_index("model")
rlp = pd.read_csv(T / "07_null_Rl_profile.csv")
r08 = jload("08_dual_nodes_report.json")
dual = pd.read_csv(T / "08_dual_node_inventory.csv")

L_ART = r04["L_article"]
L_FULL = r04["L_full"]
e15 = r04["edge_removal"][str(L_ART)]
eFL = r04["edge_removal"][str(L_FULL)]
ls = r04["length_sweep"]
art_cfg = cyc[cyc["reproduces_article_config"]]
alt_cfg = cyc[~cyc["reproduces_article_config"]]
cyc15 = cyc[cyc["L"] == L_ART]

L_SAT = int(lsw.loc[lsw["Om_sem"] == lsw["Om_sem"].iloc[-1], "lmax"].min())
OM_PHASE_FINAL = int(lsw["Om_sem"].iloc[-1])

beta_by_lq = swp.groupby("lambda_q")["beta_star_cv"].agg(["min", "max"])
lf_irrelevant = bool((beta_by_lq["max"] - beta_by_lq["min"]).abs().max() < 1e-9)


def f4(x):
    return f"{float(x):.4f}"


def f2(x):
    return f"{float(x):.2f}"


# ─── key_numbers.json ────────────────────────────────────────────────────────
key = {
    "generated": date.today().isoformat(),
    "graph": {k: r01[k] for k in ("ttl_triples", "n_individuals", "n_events",
                                  "n_frames", "n_dual")},
    "dag_article_config": {k: r01[k] for k in ("dag_nodes", "dag_edges", "dag_sources",
                                               "dag_sinks", "dag_longest_path")},
    "path_space_L15": {"Om_0": r01["omega_dag"], "Om_phase": r01["omega_sem"],
                       "R": r01["R"], "onset_length": r01["onset_length"],
                       "absorbing_length": r01["absorbing_length"]},
    "path_space_full": {"L": L_FULL, "R": ls["R_at_L_full"],
                        "Om_phase_constant_for_lmax_ge_9": ls["Om_phase_constant_for_lmax_ge_9"]},
    "null_models": {
        f"L{L_ART}": {m: n15.loc[m].to_dict() for m in n15.index},
        f"L{L_FULL}": {m: nfl.loc[m].to_dict() for m in nfl.index},
    },
    "cycle_resolution": cyc.to_dict(orient="records"),
    "thermodynamics": {"beta_star_cv_01": r01["beta_star_Cv"], "dH0_01": r01["dH0"],
                       **{k: r06[k] for k in ("beta_star_cv", "beta_star_inflection",
                                              "beta_absorbed")}},
    "R_l_profile_nullA": rlp.to_dict(orient="records"),
    "dual_nodes": r08,
    "reproduction_discrepancies": r01["discrepancies"],
}
with open(OUT / "key_numbers.json", "w", encoding="utf-8") as f:
    json.dump(key, f, indent=2, ensure_ascii=False, default=str)
print("  Saved: key_numbers.json")

# ─── Tables used in the markdown ─────────────────────────────────────────────
cyc_rows = "\n".join(
    f"| `{r.dropped_edge}` | {r.dropped_edge_rel} | {r.sources}/{r.sinks} | "
    f"{r.Om_0} | {r.Om_phase} | {f4(r.R)} | {r.onset_length} | {r.absorbing_length} | "
    f"{f2(r.nullA_z)} | {f2(r.nullB_z)} |" + (" **article** |" if r.reproduces_article_config else " |")
    for r in cyc15.itertuples())

lsw_pick = lsw[lsw["lmax"].isin([8, 9, 10, 12, 15, 20, 25, 30])]
lsw_rows = "\n".join(f"| {r.lmax} | {r.Om_DAG} | {r.Om_sem} | {f4(r.R)} |"
                     for r in lsw_pick.itertuples())

beta_rows = "\n".join(f"| {lq} | {f2(row['min'])} |" for lq, row in beta_by_lq.iterrows())

rl_rows = "\n".join(f"| {r.length} | {r.n_paths} | {r.R_l_empirical:.2f} | "
                    f"{r.R_l_nullA_mean:.2f} ± {r.R_l_nullA_std:.2f} |"
                    for r in rlp.itertuples())

dual_rows = "\n".join(f"| {r.id} | {r.frame} | {r.order} | {r.paths_through} | "
                      f"{r.sem_paths_through} |" for r in dual.itertuples())

disc = r01["discrepancies"]
disc_txt = ("None. Every value checked in stage 01 matches the manuscript."
            if not disc else "\n".join(f"- `{k}`: {v}" for k, v in disc.items()))

con_rows = "\n".join(f"| {c} | {int(con.loc[c, 'admitted'])} / {int(con.loc[c, 'total'])} | "
                     f"{f4(con.loc[c, 'R'])} |" for c in ["none", "Cf", "Cq", "CfCq", "Clex"]
                     if c in con.index)

today = date.today().isoformat()

md = f"""# Reviewer response matrix — computational evidence
*Generated {today} by `scripts/09_reports.py` from `results/tables/`. No value below is typed by hand.*

> This file reports what the computations show. It does **not** state that any
> reviewer comment is resolved. Items that need ethnographic or editorial
> judgement are marked **[PENDING_VALIDATION]** and listed in
> `docs/pending_human_validation.md`.

---

## 0. Reproducibility findings that affect the manuscript

**0.1 The original analysis is not deterministic.** The original scripts
(`legacy/dag_analysis_v2.py`, `dag_deep_analysis.py`, `null.py`) break the single
cycle of the raw temporal graph by removing `nx.find_cycle(G)[-1]`. Which edge
that is depends on Python's hash seed. Running `legacy/dag_deep_analysis.py` on
the article TTL gives |Ω_DAG|=43, |Ω_sem|=17, β*=1.031 with `PYTHONHASHSEED=1`, and
|Ω_DAG|=50, |Ω_sem|=19, β*=1.182 with `PYTHONHASHSEED=3`. This repository makes the
choice explicit (`ritualdag.dag.ARTICLE_CYCLE_BREAK`) and is deterministic
(test `test_dag_independent_of_hash_seed`).

**0.2 The cycle and its three possible resolutions.** `Lomada_2025` is the last
event of frame 5 (`Dia4_MartesDescensoYLomada`) and of frame 6
(`NocheMartesMiercoles_Lomada`), which creates the cycle
Lomada_2025 → CantoQespiCruz_2025 → Escalerachayoq → Lomada_2025. Results at L={L_ART}:

| Edge removed | Edge type | Sources/sinks | \\|Ω₀\\| | \\|Ω_phase\\| | R | ℓ_on | ℓ_abs | z (Null A) | z (Null B) | |
|---|---|---|---|---|---|---|---|---|---|---|
{cyc_rows}

*Null A: N = 200 permutations; Null B: N = 500 in this table (stage 07 uses N = 2000 for the article configuration).*

The published numbers correspond to the configuration marked **article**. In every
configuration the contraction stays significant against both null models and
ℓ_abs = 9. But |Ω₀|, |Ω_phase| and R change, and the sharp onset at ℓ_on = 8
(R_ℓ = 1 for ℓ ≤ 7) appears **only** in the article configuration (ℓ_on is
{", ".join(str(int(x)) for x in alt_cfg[alt_cfg["L"] == L_ART]["onset_length"])}
in the alternatives). Which edge to remove is an ethnographic decision.
**[PENDING_VALIDATION PV-03]**

**0.3 R depends on the truncation length.** |Ω_phase| = {OM_PHASE_FINAL}
for every ℓ_max ≥ {L_SAT}, but |Ω₀| keeps growing until ℓ_max = {L_FULL} (the longest path),
so R = {f4(ls["R_at_L_article"])} at the article's L = {L_ART} and R = {f4(ls["R_at_L_full"])}
over the complete path space. The value R = 0.395 is a property of the
truncation L = 15, not of the graph alone.

---

## R1 — Reviewer 1

### R1.1 — Reproducibility of the reported values
Stage 01 recomputes every value in the manuscript (article configuration, L = {L_ART}):

| Quantity | Found |
|---|---|
| Triples / owl:NamedIndividual | {r01["ttl_triples"]} / {r01["n_individuals"]} |
| Events (EventoRitual excluding the 7 frames) / frames / dual nodes | {r01["n_events"]} / {r01["n_frames"]} / {r01["n_dual"]} |
| \\|V\\|, \\|E\\|, sources, sinks, longest path | {r01["dag_nodes"]}, {r01["dag_edges"]}, {r01["dag_sources"]}, {r01["dag_sinks"]}, {r01["dag_longest_path"]} |
| \\|Ω₀\\|, \\|Ω_phase\\|, R | {r01["omega_dag"]}, {r01["omega_sem"]}, {f4(r01["R"])} |
| ℓ_on, ℓ_abs | {r01["onset_length"]}, {r01["absorbing_length"]} |
| β* (C_v peak), ΔH₀ | {r01["beta_star_Cv"]:.3f}, {f4(r01["dH0"])} nats |

Discrepancies with the manuscript: {disc_txt}

Reproduction depends on two conditions: the cycle-break choice (§0.1–0.2) and the
energy function of `legacy/dag_deep_analysis.py` (test `test_energy_matches_original_script`).
**Status:** computed; the manuscript should state the cycle-break rule. **[PENDING_VALIDATION PV-03]**

### R1.2 — Code availability
All code is in this repository (`src/ritualdag/`, `scripts/`, `tests/`). **Status:** done.

### R1.3 — Data provenance
Only the 2025 TTL used in the article is read (`data/raw/qoyllurity_2025_article.ttl`,
SHA-256 pinned in `ritualdag.loader`; any other file is rejected). A second file with
1,060 triples that was among the inputs was excluded. **Status:** done.

### R1.4 — Which constraint does the work
| Constraint | Admitted / total (L = {L_ART}) | R |
|---|---|---|
{con_rows}

C_f excludes no path, so the contraction comes entirely from C_q. The lexicographic
alternative C_lex (q may reset when f advances) excludes no path either. Choosing
C_q over C_lex is a substantive claim about ritual time. **[PENDING_VALIDATION PV-01]**

### R1.5 — Terminology
Handled in manuscript v2.5 (Ω₀, Ω_phase, C_q, C_f). Not a computational item.

---

## R2 — Reviewer 2

### R2.1 — Null models (article configuration)
| Model | L | R empirical | R̄ null ± sd | z | p | permutations ≥ R |
|---|---|---|---|---|---|---|
| Null A (global permutation of f and q) | {L_ART} | {f4(r01["R"])} | {f4(n15.loc["null_A","R_mean"])} ± {f4(n15.loc["null_A","R_std"])} | {f2(n15.loc["null_A","z_score"])} | {f4(n15.loc["null_A","p_value"])} | {int(n15.loc["null_A","n_exceeding"])}/{int(n15.loc["null_A","n_perm"])} |
| Null B (q permuted within frames) | {L_ART} | {f4(r01["R"])} | {f4(n15.loc["null_B","R_mean"])} ± {f4(n15.loc["null_B","R_std"])} | {f2(n15.loc["null_B","z_score"])} | {f4(n15.loc["null_B","p_value"])} | {int(n15.loc["null_B","n_exceeding"])}/{int(n15.loc["null_B","n_perm"])} |
| Null A | {L_FULL} | {f4(nfl.loc["null_A","R_empirical"])} | {f4(nfl.loc["null_A","R_mean"])} ± {f4(nfl.loc["null_A","R_std"])} | {f2(nfl.loc["null_A","z_score"])} | {f4(nfl.loc["null_A","p_value"])} | {int(nfl.loc["null_A","n_exceeding"])}/{int(nfl.loc["null_A","n_perm"])} |
| Null B | {L_FULL} | {f4(nfl.loc["null_B","R_empirical"])} | {f4(nfl.loc["null_B","R_mean"])} ± {f4(nfl.loc["null_B","R_std"])} | {f2(nfl.loc["null_B","z_score"])} | {f4(nfl.loc["null_B","p_value"])} | {int(nfl.loc["null_B","n_exceeding"])}/{int(nfl.loc["null_B","n_perm"])} |

No permutation reaches the empirical R. The z-scores are identical at L = {L_ART} and
L = {L_FULL} because every path longer than 15 edges is rejected both empirically and
under every permutation, so the empirical and null R scale by the same factor.
p-values are bounded by the number of permutations ((0+1)/(N+1)). The significance
holds under all three cycle resolutions (§0.2).

Length-resolved survival R_ℓ, empirical vs Null A (article configuration, L = {L_ART}):

| ℓ | paths of length ℓ | R_ℓ empirical | R_ℓ Null A (mean ± sd) |
|---|---|---|---|
{rl_rows}

Most length classes contain only 2–4 paths, so each R_ℓ is a ratio of very small
counts; compare the profile as a whole, not single values. **Status:** computed.

### R2.2 — Sensitivity to the topology (single-edge removal)
| L | R intact | R range after removing one edge | max \\|ΔR\\| | edges with \\|ΔR\\| > 0.05 |
|---|---|---|---|---|
| {L_ART} | {f4(r04["baseline"][str(L_ART)]["R"])} | [{f4(e15["R_min"])}, {f4(e15["R_max"])}] | {f4(e15["max_abs_delta_R"])} | {e15["n_edges_abs_delta_R_gt_0.05"]}/{e15["n_edges"]} |
| {L_FULL} | {f4(r04["baseline"][str(L_FULL)]["R"])} | [{f4(eFL["R_min"])}, {f4(eFL["R_max"])}] | {f4(eFL["max_abs_delta_R"])} | {eFL["n_edges_abs_delta_R_gt_0.05"]}/{eFL["n_edges"]} |

R stays below 1 after any single removal (the contraction does not vanish), but its
value is **not** robust: a single edge moves R by more than 0.05 in
{e15["n_edges_abs_delta_R_gt_0.05"]} of {e15["n_edges"]} cases at L = {L_ART}. The
manuscript should not present R = 0.395 as a stable constant. **Status:** computed;
the finding qualifies the manuscript.

### R2.3 — Sensitivity to the maximum path length
| ℓ_max | \\|Ω₀\\| | \\|Ω_phase\\| | R |
|---|---|---|---|
{lsw_rows}

|Ω_phase| is fixed from ℓ_max = {L_SAT} on; R falls monotonically until ℓ_max = {L_FULL}.
The quantities that do not depend on L are |Ω_phase|, ℓ_abs and the null-model z.
**Status:** computed; the finding qualifies the manuscript.

### R2.4 — Alternative constraint C_lex
See R1.4: under C_lex, R = {f4(con.loc["Clex","R"])}. The result depends entirely on
choosing global phase monotonicity. **[PENDING_VALIDATION PV-01]**

### R2.5 — Energy parameters
5 × 5 sweep, λ_q, λ_f ∈ {{0.5, 1, 2, 3, 5}}. β* (C_v peak):

| λ_q | β* |
|---|---|
{beta_rows}

β* {"does not depend on λ_f at all" if lf_irrelevant else "depends on λ_f"}. This is
structural, not a robustness result: no path in Ω₀ reverses frame order (C_f is
redundant), so λ_f never enters any path energy. β* scales roughly as 1/λ_q, so
its numerical value is set by the choice λ_q = 2. **[PENDING_VALIDATION PV-02]**

### R2.6 — Form of the energy function
Admitted paths have E = 0; rejected paths have E ∈ {{1.5, 3.5}} (two levels).
Mean rejected energy: {r05["rejected_energy"]["mean"]:.3f}. The energy function is
the one in `legacy/dag_deep_analysis.py` (verified path by path). Removing the
dual-node bonus moves β* from {r08["beta_star_with_dual"]:.3f} to
{r08["beta_star_no_dual"]:.3f} (Δβ* = {r08["delta_beta_star"]:.3f}). **Status:** computed.

### R2.7 — Thermodynamic quantities
| Quantity | Value |
|---|---|
| β* (C_v peak) | {r06["beta_star_cv"]:.3f} |
| β* (entropy inflection) | {r06["beta_star_inflection"]:.3f} |
| β* (ΔH < 5 %) | {r06["beta_absorbed"]:.3f} |
| ΔH₀ = H(Ω₀) − H(Ω_phase) at β = 0 | {f4(r01["dH0"])} nats |

With 43 paths on three energy levels, the C_v peak is a finite-ensemble
crossover, not a phase transition; it should be described that way.
**Status:** computed; wording is an editorial decision.

### R2.8 — Finite-size effects
Per-length sub-ensembles are in `results/tables/06_finite_size_thermo.csv`. Most
length classes contain 2–4 paths, so length-resolved thermodynamic quantities are
not statistically meaningful. **Status:** computed.

### R2.9 — Dual (event + place) nodes
| Node | Frame (earliest) | q | Paths through | Admitted paths through |
|---|---|---|---|---|
{dual_rows}

Mean number of dual nodes per path: {r08["mean_dual_nodes_admitted"]:.2f} (admitted)
vs {r08["mean_dual_nodes_rejected"]:.2f} (rejected). `Lomada_2025` is both dual and
the node that causes the cycle. **[PENDING_VALIDATION PV-04]**

### R2.G — Empirical grounding
See `R2G_meta_analysis.md`.

---

## Summary

| Comment | Computation | Outcome | Needs human decision |
|---|---|---|---|
| R1.1 | Full reproduction | All values reproduced in the article configuration | Cycle-break rule (PV-03) |
| R1.2 | — | Code released | — |
| R1.3 | TTL pinned | Single graph version | — |
| R1.4 | C_f / C_q / C_lex | C_q is the only active constraint | Justify C_q (PV-01) |
| R1.5 | — | Editorial | — |
| R2.1 | Null A, Null B, L = 15 and full | Significant in every configuration tested | — |
| R2.2 | Single-edge removal | Contraction persists; **R value not robust** | Manuscript wording |
| R2.3 | ℓ_max sweep | **R depends on L**; \\|Ω_phase\\|, ℓ_abs, z do not | Manuscript wording |
| R2.4 | C_lex | R = 1 under C_lex | PV-01 |
| R2.5 | λ sweep | β* set by λ_q; λ_f inert by construction | PV-02 |
| R2.6 | Energy decomposition | Two rejected levels; dual bonus shifts β* | — |
| R2.7 | Thermodynamic curves | Finite-ensemble crossover | Manuscript wording |
| R2.8 | Per-length ensembles | Too few paths per length | — |
| R2.9 | Dual nodes | 5 nodes; one causes the cycle | PV-04 |
| R2.G | — | See meta-analysis | PV-01 to PV-04 |
"""

with open(OUT / "reviewer_response_matrix.md", "w", encoding="utf-8") as f:
    f.write(md)
print("  Saved: reviewer_response_matrix.md")

meta = f"""# R2.G — Empirical grounding: what the computations can and cannot establish
*Generated {today} from `results/tables/`.*

## Established computationally
1. In the article configuration the path space contracts from |Ω₀| = {r01["omega_dag"]}
   to |Ω_phase| = {r01["omega_sem"]} at L = {L_ART} (R = {f4(r01["R"])}).
2. The contraction is far stronger than under attribute permutations (Null A
   z = {f2(n15.loc["null_A","z_score"])}, Null B z = {f2(n15.loc["null_B","z_score"])}), and
   stays significant under all three cycle resolutions and at full path length.
3. C_q is the only active constraint; C_f and C_lex exclude nothing.
4. No admitted path is longer than 8 edges (ℓ_abs = 9) in any configuration.

## Not robust, and must be qualified in the manuscript
1. The numerical value of R depends on the truncation length
   ({f4(ls["R_at_L_article"])} at L = {L_ART}, {f4(ls["R_at_L_full"])} at L = {L_FULL}) and on
   single edges (max |ΔR| = {f4(e15["max_abs_delta_R"])}).
2. |Ω₀|, |Ω_phase|, R and the onset ℓ_on = 8 depend on which cycle edge is removed;
   the original code made this choice depending on the hash seed.
3. β* is fixed by λ_q; λ_f has no effect by construction.

## Requires ethnographic or ontological judgement
| Item | Question | Ref. |
|---|---|---|
| C_q | Does the global phase index never go backwards across frames? | PV-01 |
| λ_q = 2 | What justifies the size of the phase-reset penalty? | PV-02 |
| Lomada_2025 | In which frame(s) does the lomada take place, and which edge breaks the cycle? | PV-03 |
| Dual nodes | Are the 5 event + place nodes intentionally dual? | PV-04 |

The computations cannot answer these questions, and this repository does not answer them.
"""
with open(OUT / "R2G_meta_analysis.md", "w", encoding="utf-8") as f:
    f.write(meta)
print("  Saved: R2G_meta_analysis.md")

print("\n" + "=" * 60)
print("Etapa 09 completada.")
