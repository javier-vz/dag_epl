# Methodological decisions

Every decision in the reanalysis, with its rationale and status. Decisions that
need ethnographic or ontological judgement point to `pending_human_validation.md`.

## 1. Input graph

**Decision.** Only `data/raw/qoyllurity_2025_article.ttl` is read. Its SHA-256
(computed after normalising CRLF to LF) is pinned in `ritualdag.loader`, and
`load_ttl()` rejects any other file.

**Rationale.** This file has 746 triples and 74 `owl:NamedIndividual`
declarations, the values reported in the article. A second file with a
case-only name difference (`Qoyllurity.ttl`, 1,060 triples, 87 individuals) was
among the inputs. It is a different version of the graph and was removed from
the repository: the research plan forbids new graph versions, and on Windows
the two names collide.

**Status.** Enforced by code and by `test_other_ttl_version_rejected`.

## 2. Determinism

**Decision.** Every iteration over RDF triples, nodes, frames and events is
sorted. Permutation null models sort their node lists before shuffling.

**Rationale.** The original scripts iterate in rdflib/set order, which depends on
`PYTHONHASHSEED`. Run on the article TTL, `legacy/dag_deep_analysis.py` gives
43/17 paths and β* = 1.031 with seed 1, and 50/19 paths and β* = 1.182 with seed 3.

**Status.** Enforced by `test_dag_independent_of_hash_seed`.

## 3. Cycle resolution

**Fact.** The raw construction contains exactly one cycle,
`Lomada_2025 → CantoQespiCruz_2025 → Escalerachayoq → Lomada_2025`. It arises
because `Lomada_2025` is the last event (q = 5) of both frame 5
(`Dia4_MartesDescensoYLomada`) and frame 6 (`NocheMartesMiercoles_Lomada`).

**Decision.** The removed edge is explicit (`drop_edges` in `build_dag`), and the
code never removes an edge silently. The default is
`ARTICLE_CYCLE_BREAK = (Escalerachayoq, Lomada_2025)` because it is the
configuration that produced the published numbers. It is the default **only**
for the reproduction, and it is not an ethnographic claim.

**Sensitivity.** Stage 02 computes all three options
(`results/tables/02_cycle_resolution_sensitivity.csv`). |Ω₀|, |Ω_phase|, R and
ℓ_on change between them; ℓ_abs = 9 and significance against both null models do not.

**Status.** [PENDING_VALIDATION PV-03]

## 4. Truncation length L

**Decision.** L = 15 is used to reproduce the article; L = 25 (the longest DAG
path, i.e. the complete path space) is reported alongside it in stages 04 and 07.

**Finding.** |Ω_phase| = 17 for every L ≥ 8, but |Ω₀| grows until L = 25, so
R = 0.395 at L = 15 and 0.210 at L = 25. R is a property of the truncation, not
of the graph alone. The null-model z-scores are identical at both lengths.

**Status.** Computed. The manuscript needs to state and justify L (editorial).

## 5. Constraints

C_q (global phase monotonicity) is the only active constraint. C_f and C_lex
admit all 43 paths at L = 15. Choosing C_q over C_lex is a substantive claim
about ritual time. [PENDING_VALIDATION PV-01]

## 6. Energy model

**Decision.** `ritualdag.energy` is a verbatim port of `TRANSITION_COSTS` and
`fine_edge_energy` from `legacy/dag_deep_analysis.py` (λ_q = 2.0, λ_f = 3.0,
frame-forward bonus 0.2, dual bonus 0.5, 17-entry transition matrix).

**Correction log.** The first version of this repository used a
reimplementation with different values (dual bonus 0.3, forward bonus 0.1, nine
transition costs changed). It gave β* = 0.955 instead of 1.03. That was a
porting error and has been replaced; `test_energy_matches_original_script` now
compares energies path by path.

**Finding.** λ_f has no effect on any result, because no path in Ω₀ reverses
frame order. β* scales roughly as 1/λ_q. [PENDING_VALIDATION PV-02]

## 7. Null models

- Null A: global permutation of `tieneOrden` (f) and `tieneOrdenEvento` (q)
  values among DAG nodes, N = 200 (as in the original `null.py`).
- Null B: permutation of q within each frame, keeping frame membership, N = 2000.

Both keep the topology fixed. p = (n_exceeding + 1)/(N + 1). Seeds are fixed (42 + i, 100 + i).

## 8. Counting conventions

- Individuals: `owl:NamedIndividual` declarations (74).
- Events: `EventoRitual` individuals excluding the 7 frames, which are also typed
  `EventoRitual` (35 − 7 = 28).
- An event's reported "frame" is its earliest frame; all memberships are kept in `frames`.

## 9. Integrity

No ethnographic evidence, temporal relation, field observation or constraint has
been added. No parameter, representation or null model was chosen for its
effect on the results. Where the default reproduces the article (cycle break,
L = 15), the alternatives are computed and reported next to it. Negative findings
(R depends on L and on single edges; ℓ_on = 8 depends on the cycle break; λ_f is
inert) are reported as they are.
