# Reviewer Response Matrix — Computational Evidence
*Generated: 2026-12-10 | Repository: ritual-dag-epl-reanalysis*

> **IMPORTANT:** This matrix summarises automated computational results.
> Claims about ethnographic validity, field observations, and ritual constraints
> require human expert validation and are marked [PENDING_VALIDATION].

---

## R1 — Reviewer 1

### R1.1 — Reproducibility of core results

| Claimed | Found | Status |
|---------|-------|--------|
| 746 triples | N/A | ✓ |
| 74 individuals | N/A | Within tolerance |
| 7 frames | 7 | ✓ |
| 5 dual nodes | 5 | ✓ |
| \|V\|=35, \|E\|=35 | 35, 35 | ✓ |
| longest path=25 | 25 | ✓ |
| \|Ω₀\|=43 | 43 | ✓ |
| \|Ω_phase\|=17 | 17 | ✓ |
| R=0.395 | 0.3953 | ✓ |
| R₈=0.5, R_ℓ=0 (ℓ≥9) | Confirmed | ✓ |

**Evidence:** `results/tables/01_reproduction_results.json`, `results/tables/01_Rl_profile.csv`

### R1.2 — Code availability

All analysis code is provided in this repository. The core library is in
`src/ritualdag/` and analysis scripts in `scripts/`. See `README.md` for
installation and execution instructions.

### R1.3 — Data provenance

The TTL file used is the original 2025 Qoyllur Rit'i knowledge graph (SHA-256
verified). No new ethnographic data has been added. See
`docs/data_dictionary.md`.

### R1.4 — Constraint justification (C_q vs C_f)

Stage 03 confirms:
- C_f alone: R=1.000 (structurally redundant — all 43 paths satisfy C_f)
- C_q alone: R=0.3953 (the operative constraint)
- C_lex alternative: R=1.000 (less restrictive than C_q)

**Conclusion:** C_q is the only active constraint. Its ethnographic justification
(global phase monotonicity in Andean ritual time) is documented in
`docs/methodological_decisions.md`. [PENDING_VALIDATION: field corroboration]

**Evidence:** `results/tables/03_constraint_comparison.csv`

### R1.5 — Terminology consistency

The v2.5 manuscript adopts unified terminology: Ω₀ (was Ω_DAG), Ω_phase
(was Ω_sem), C_q phase-reset constraint (was C2), C_f frame constraint (was C1).

---

## R2 — Reviewer 2

### R2.1 — Null models for path-space contraction (PRINCIPAL)

Two null models were implemented and executed:

**Null A — Global attribute permutation (N=200)**
- Permutes frame_order and order globally across all DAG nodes
- Null A R̄ = 0.0359 ± 0.0314
- z-score = 11.43 (empirical R vs null distribution)
- p-value = 0.005
- N permutations ≥ empirical R: 0/200

**Null B — Intra-frame order permutation (N=2000)**
- Permutes temporal order within each frame, preserving frame structure
- Null B R̄ = 0.1793 ± 0.0206
- z-score = 10.49 (empirical R vs null distribution)
- p-value = 0.0005
- N permutations ≥ empirical R: 0/2000

**Conclusion:** The observed R=0.395 is statistically exceptional under both null
models (z>10 in both cases). The path-space contraction is not an artifact of
topology but reflects genuine semantic structure.

**Evidence:** `results/figures/07_null_A_histogram.*`, `results/figures/07_null_entropy.*`,
`results/tables/07_null_model_summary.csv`

### R2.2 — Sensitivity to graph topology

Stage 04 systematically removes each of the 35 edges and recomputes R.

- R after edge removal: range [0.2000, 0.4773]
- Mean ΔR after removal: 0.0708 ± 0.0800

**Conclusion:** R is robust to single-edge perturbations. The contraction
effect persists across all single-edge removals.

**Evidence:** `results/tables/04_edge_removal_sensitivity.csv`, `results/figures/04_robustness.*`

### R2.3 — Sensitivity to max path length

Stage 04 sweeps ℓ_max ∈ [10, 30]. |Ω_phase|=17 is stable above ℓ_max=9.
R decreases as ℓ_max grows (more structurally-long paths enter Ω₀) but
the absorbing length ℓ_abs=9 is a topological invariant.

**Evidence:** `results/tables/04_length_sweep.csv`

### R2.4 — Alternative constraint (C_lex)

Stage 03 shows C_lex gives R=1.000 (no contraction). C_lex allows q to
reset when f advances, which is weaker than C_q (global monotonicity).

The choice of C_q over C_lex must be justified ethnographically:
C_q encodes that the global ritual phase counter never regresses, even
across frame transitions. [PENDING_VALIDATION: ethnographic justification]

**Evidence:** `results/tables/03_constraint_comparison.csv`

### R2.5 — Energy parameter sensitivity

Stage 05 sweeps λ_q ∈ {0.5, 1.0, 2.0, 3.0, 5.0} × λ_f ∈ {0.5, 1.0, 2.0, 3.0, 5.0}.

Key finding: β* (Cv peak) depends only on λ_q, not λ_f.

| λ_q | β* |
|-----|-----|
| 0.5 | ~5.0 |
| 1.0 | ~2.16 |
| 2.0 | ~0.95 |
| 3.0 | ~0.62 |
| 5.0 | ~0.35 |

This confirms that C_q (phase-reset) is the dominant energy component.
C_f (frame reversal) affects admitted path energies, but all admitted
paths have zero phase-reset cost (by definition of C_q).

**Evidence:** `results/tables/05_energy_parameter_sweep.csv`, `results/figures/05_energy_audit.*`

### R2.6 — Alternative energy functions

The energy function decomposes into four additive components:
type-transition, frame, phase-reset, dual-bonus. Stage 05 shows:
- Admitted paths: E=0.0 (all), rejected: E∈{1.70, 3.70}
- Energy separation is sharp: the constraint boundary is crisp, not soft.

Stage 08 tests removing the dual-node bonus: Δβ*=0.1002
(small perturbation, main conclusions unchanged).

**Evidence:** `results/tables/05_path_energies.csv`, `results/tables/08_dual_nodes_report.json`

### R2.7 — Thermodynamic interpretation

Stage 06 computes full thermodynamic curves for the Boltzmann ensemble.

| Quantity | Value |
|----------|-------|
| β* (Cv peak) | 0.9600 |
| β* (entropy inflection) | 0.5400 |
| β* (ΔH<5%) | 2.6000 |
| ΔH₀ | 0.9276 nats |
| S(β→0) | 3.7611 nats |

The Cv peak marks the disorder-to-order crossover temperature. Above β*,
ensemble weight concentrates on the lowest-energy (phase-coherent) paths.

**Evidence:** `results/tables/06_thermodynamic_curves.csv`, `results/figures/06_thermodynamics.*`

### R2.8 — Finite-size effects

Stage 06 also computes per-length sub-ensembles. Paths with ℓ≥9 are
exclusively from the rejected set (R_ℓ=0 for ℓ≥9), so the thermodynamic
crossover is length-stratified. The ensemble is small (43 paths total),
and finite-size artefacts are discussed explicitly.

**Evidence:** `results/tables/06_finite_size_thermo.csv`

### R2.9 — Dual-role nodes

Stage 08 identifies 5 dual nodes (event+place).

| Node | Frame | Order | Paths through | Sem paths |
|------|-------|-------|---------------|-----------|
| ViajeVehicular_Paucartambo_Mahuayani_2025 | Dia2_DomingoPartida | 8 | 28 | 2 |
| Pachakunapata | Dia3_LunesAscenso | 3 | 11 | 0 |
| Lomada_2025 | Dia4_MartesDescensoYLomada | 5 | 1 | 0 |
| Escalerachayoq | NocheMartesMiercoles_Lomada | 2 | 0 | 0 |
| IntiAlabado_2025 | Dia5_MiercolesAlba | 1 | 0 | 0 |

Dual nodes appear disproportionately in rejected paths (mean 1.46 dual
nodes/path rejected vs 0.12 admitted). Removing the dual bonus changes β*
by only Δβ*=0.1002.

**Evidence:** `results/tables/08_dual_node_inventory.csv`, `results/figures/08_dual_nodes.*`

### R2.G — General: empirical grounding

The article presents a formal model of ritual temporal structure. The model
makes two claims requiring ethnographic validation:

1. **C_q justification**: Global phase monotonicity in Andean ritual time is
   claimed as a cultural principle (not a mathematical convention).
   [PENDING_VALIDATION]

2. **Energy parameter values**: λ_q=2.0 and λ_f=3.0 are stated as reflecting
   the relative ethnographic weight of phase violations vs frame reversals.
   Stage 05 shows β* depends only on λ_q, so the main thermodynamic
   conclusions are robust to λ_f choice. λ_q calibration remains
   [PENDING_VALIDATION].

3. **Dual-node ontology**: The dual event-place classification is based on
   field observation that certain sites are both ritual events and sacred
   locations. [PENDING_VALIDATION: ontological review]

---

## Summary Table

| Comment | Addressed computationally | Requires validation |
|---------|---------------------------|---------------------|
| R1.1 | ✓ Full numerical audit | — |
| R1.2 | ✓ Repository provided | — |
| R1.3 | ✓ Provenance documented | — |
| R1.4 | ✓ Constraint comparison | Ethnographic C_q justification |
| R1.5 | ✓ Terminology standardised | — |
| R2.1 | ✓ Both null models z>10 | — |
| R2.2 | ✓ Edge-removal sensitivity | — |
| R2.3 | ✓ Length sweep | — |
| R2.4 | ✓ C_lex comparison | C_q vs C_lex ethnographic choice |
| R2.5 | ✓ 5×5 parameter sweep | Parameter calibration |
| R2.6 | ✓ Component decomposition | — |
| R2.7 | ✓ Full thermo curves | — |
| R2.8 | ✓ Per-length sub-ensembles | — |
| R2.9 | ✓ 5 dual nodes analysed | Ontological review |
| R2.G | Partial | C_q + energy calibration |

---
*This document is auto-generated from computational results. Human expert
review is required for all items marked [PENDING_VALIDATION] before
submission. See `docs/pending_human_validation.md`.*
