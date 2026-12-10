# Reviewer response matrix — computational evidence
*Generated 2026-12-10 by `scripts/09_reports.py` from `results/tables/`. No value below is typed by hand.*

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
Lomada_2025 → CantoQespiCruz_2025 → Escalerachayoq → Lomada_2025. Results at L=15:

| Edge removed | Edge type | Sources/sinks | \|Ω₀\| | \|Ω_phase\| | R | ℓ_on | ℓ_abs | z (Null A) | z (Null B) | |
|---|---|---|---|---|---|---|---|---|---|---|
| `Lomada_2025 -> CantoQespiCruz_2025` | cross_frame | 3/2 | 50 | 19 | 0.3800 | 3 | 9 | 9.61 | 8.97 | |
| `CantoQespiCruz_2025 -> Escalerachayoq` | intra_frame_order | 3/3 | 50 | 18 | 0.3600 | 2 | 9 | 8.71 | 6.26 | |
| `Escalerachayoq -> Lomada_2025` | intra_frame_order | 2/3 | 43 | 17 | 0.3953 | 8 | 9 | 11.20 | 10.70 | **article** |

*Null A: N = 200 permutations; Null B: N = 500 in this table (stage 07 uses N = 2000 for the article configuration).*

The published numbers correspond to the configuration marked **article**. In every
configuration the contraction stays significant against both null models and
ℓ_abs = 9. But |Ω₀|, |Ω_phase| and R change, and the sharp onset at ℓ_on = 8
(R_ℓ = 1 for ℓ ≤ 7) appears **only** in the article configuration (ℓ_on is
3, 2
in the alternatives). Which edge to remove is an ethnographic decision.
**[PENDING_VALIDATION PV-03]**

**0.3 R depends on the truncation length.** |Ω_phase| = 17
for every ℓ_max ≥ 8, but |Ω₀| keeps growing until ℓ_max = 25 (the longest path),
so R = 0.3953 at the article's L = 15 and R = 0.2099
over the complete path space. The value R = 0.395 is a property of the
truncation L = 15, not of the graph alone.

---

## R1 — Reviewer 1

### R1.1 — Reproducibility of the reported values
Stage 01 recomputes every value in the manuscript (article configuration, L = 15):

| Quantity | Found |
|---|---|
| Triples / owl:NamedIndividual | 746 / 74 |
| Events (EventoRitual excluding the 7 frames) / frames / dual nodes | 28 / 7 / 5 |
| \|V\|, \|E\|, sources, sinks, longest path | 35, 35, 2, 3, 25 |
| \|Ω₀\|, \|Ω_phase\|, R | 43, 17, 0.3953 |
| ℓ_on, ℓ_abs | 8, 9 |
| β* (C_v peak), ΔH₀ | 1.036, 0.9280 nats |

Discrepancies with the manuscript: None. Every value checked in stage 01 matches the manuscript.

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
| Constraint | Admitted / total (L = 15) | R |
|---|---|---|
| none | 43 / 43 | 1.0000 |
| Cf | 43 / 43 | 1.0000 |
| Cq | 17 / 43 | 0.3953 |
| CfCq | 17 / 43 | 0.3953 |
| Clex | 43 / 43 | 1.0000 |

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
| Null A (global permutation of f and q) | 15 | 0.3953 | 0.0355 ± 0.0321 | 11.20 | 0.0050 | 0/200 |
| Null B (q permuted within frames) | 15 | 0.3953 | 0.1796 ± 0.0206 | 10.48 | 0.0005 | 0/2000 |
| Null A | 25 | 0.2099 | 0.0188 ± 0.0171 | 11.20 | 0.0050 | 0/200 |
| Null B | 25 | 0.2099 | 0.0953 ± 0.0109 | 10.48 | 0.0005 | 0/2000 |

No permutation reaches the empirical R. The z-scores are identical at L = 15 and
L = 25 because every path longer than 15 edges is rejected both empirically and
under every permutation, so the empirical and null R scale by the same factor.
p-values are bounded by the number of permutations ((0+1)/(N+1)). The significance
holds under all three cycle resolutions (§0.2).

Length-resolved survival R_ℓ, empirical vs Null A (article configuration, L = 15):

| ℓ | paths of length ℓ | R_ℓ empirical | R_ℓ Null A (mean ± sd) |
|---|---|---|---|
| 1 | 2 | 1.00 | 0.49 ± 0.36 |
| 2 | 2 | 1.00 | 0.20 ± 0.30 |
| 3 | 2 | 1.00 | 0.06 ± 0.16 |
| 4 | 2 | 1.00 | 0.01 ± 0.08 |
| 5 | 3 | 1.00 | 0.00 ± 0.02 |
| 6 | 3 | 1.00 | 0.00 ± 0.00 |
| 7 | 2 | 1.00 | 0.00 ± 0.00 |
| 8 | 2 | 0.50 | 0.00 ± 0.00 |
| 9 | 2 | 0.00 | 0.00 ± 0.00 |
| 10 | 3 | 0.00 | 0.00 ± 0.00 |
| 11 | 4 | 0.00 | 0.00 ± 0.00 |
| 12 | 4 | 0.00 | 0.00 ± 0.00 |
| 13 | 4 | 0.00 | 0.00 ± 0.00 |
| 14 | 4 | 0.00 | 0.00 ± 0.00 |
| 15 | 4 | 0.00 | 0.00 ± 0.00 |

Most length classes contain only 2–4 paths, so each R_ℓ is a ratio of very small
counts; compare the profile as a whole, not single values. **Status:** computed.

### R2.2 — Sensitivity to the topology (single-edge removal)
| L | R intact | R range after removing one edge | max \|ΔR\| | edges with \|ΔR\| > 0.05 |
|---|---|---|---|---|
| 15 | 0.3953 | [0.2581, 0.5385] | 0.1431 | 14/35 |
| 25 | 0.2099 | [0.2000, 0.4773] | 0.2674 | 19/35 |

R stays below 1 after any single removal (the contraction does not vanish), but its
value is **not** robust: a single edge moves R by more than 0.05 in
14 of 35 cases at L = 15. The
manuscript should not present R = 0.395 as a stable constant. **Status:** computed;
the finding qualifies the manuscript.

### R2.3 — Sensitivity to the maximum path length
| ℓ_max | \|Ω₀\| | \|Ω_phase\| | R |
|---|---|---|---|
| 8 | 18 | 17 | 0.9444 |
| 9 | 20 | 17 | 0.8500 |
| 10 | 23 | 17 | 0.7391 |
| 12 | 31 | 17 | 0.5484 |
| 15 | 43 | 17 | 0.3953 |
| 20 | 68 | 17 | 0.2500 |
| 25 | 81 | 17 | 0.2099 |
| 30 | 81 | 17 | 0.2099 |

|Ω_phase| is fixed from ℓ_max = 8 on; R falls monotonically until ℓ_max = 25.
The quantities that do not depend on L are |Ω_phase|, ℓ_abs and the null-model z.
**Status:** computed; the finding qualifies the manuscript.

### R2.4 — Alternative constraint C_lex
See R1.4: under C_lex, R = 1.0000. The result depends entirely on
choosing global phase monotonicity. **[PENDING_VALIDATION PV-01]**

### R2.5 — Energy parameters
5 × 5 sweep, λ_q, λ_f ∈ {0.5, 1, 2, 3, 5}. β* (C_v peak):

| λ_q | β* |
|---|---|
| 0.5 | 4.45 |
| 1.0 | 2.56 |
| 2.0 | 1.04 |
| 3.0 | 0.65 |
| 5.0 | 0.37 |

β* does not depend on λ_f at all. This is
structural, not a robustness result: no path in Ω₀ reverses frame order (C_f is
redundant), so λ_f never enters any path energy. β* scales roughly as 1/λ_q, so
its numerical value is set by the choice λ_q = 2. **[PENDING_VALIDATION PV-02]**

### R2.6 — Form of the energy function
Admitted paths have E = 0; rejected paths have E ∈ {1.5, 3.5} (two levels).
Mean rejected energy: 2.577. The energy function is
the one in `legacy/dag_deep_analysis.py` (verified path by path). Removing the
dual-node bonus moves β* from 1.032 to
0.851 (Δβ* = 0.180). **Status:** computed.

### R2.7 — Thermodynamic quantities
| Quantity | Value |
|---|---|
| β* (C_v peak) | 1.040 |
| β* (entropy inflection) | 0.560 |
| β* (ΔH < 5 %) | 2.930 |
| ΔH₀ = H(Ω₀) − H(Ω_phase) at β = 0 | 0.9280 nats |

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
| Escalerachayoq | NocheMartesMiercoles_Lomada | 2 | 0 | 0 |
| IntiAlabado_2025 | Dia5_MiercolesAlba | 1 | 0 | 0 |
| Lomada_2025 | Dia4_MartesDescensoYLomada | 5 | 1 | 0 |
| Pachakunapata | Dia3_LunesAscenso | 3 | 11 | 0 |
| ViajeVehicular_Paucartambo_Mahuayani_2025 | Dia2_DomingoPartida | 8 | 28 | 2 |

Mean number of dual nodes per path: 0.12 (admitted)
vs 1.46 (rejected). `Lomada_2025` is both dual and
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
| R2.3 | ℓ_max sweep | **R depends on L**; \|Ω_phase\|, ℓ_abs, z do not | Manuscript wording |
| R2.4 | C_lex | R = 1 under C_lex | PV-01 |
| R2.5 | λ sweep | β* set by λ_q; λ_f inert by construction | PV-02 |
| R2.6 | Energy decomposition | Two rejected levels; dual bonus shifts β* | — |
| R2.7 | Thermodynamic curves | Finite-ensemble crossover | Manuscript wording |
| R2.8 | Per-length ensembles | Too few paths per length | — |
| R2.9 | Dual nodes | 5 nodes; one causes the cycle | PV-04 |
| R2.G | — | See meta-analysis | PV-01 to PV-04 |
