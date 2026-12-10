# Methodological Decisions

This document records every methodological decision made in the reanalysis,
with rationale. Decisions requiring ethnographic validation are flagged.

## 1. TTL file selection

**Decision:** Use `data/raw/qoyllurity.ttl` (original 2025 file from the article).

**Rationale:** The integrity constraint in the research plan prohibits using
newer versions of the ethnographic graph.

**Status:** Verified (SHA-256 matches original).

---

## 2. Max path length L=15

**Decision:** Enumerate paths up to length 15, as in the original article.

**Rationale:** The article defines Ω₀ at L=15. Stage 04 shows that extending
to L=25 or L=30 adds no new admissible paths (|Ω_phase|=17 is stable above L=9),
confirming that the choice of L=15 captures the full semantically-admissible space.

**Status:** Computationally verified.

---

## 3. C_q as the operative constraint

**Decision:** C_q (global phase monotonicity) is the primary constraint.
C_f is included for completeness but is structurally redundant.

**Rationale:** Stage 03 shows C_f kills zero additional paths beyond C_q.
Under C_f alone, R=1.000.

**Ethnographic implication:** C_q encodes that the global ritual phase counter
(tieneOrden values) never regresses across the entire pilgrimage trajectory.
This is a strong claim about Andean ritual temporality.

**Status:** Computationally certain. [PENDING_VALIDATION: ethnographic justification]

---

## 4. Energy parameter defaults (λ_q=2.0, λ_f=3.0)

**Decision:** Use DEFAULT_PARAMS from the original article.

**Rationale:** These are the published values. Stage 05 shows β* is insensitive
to λ_f (all admitted paths have zero frame-reversal cost), and sensitive to λ_q.

**Status:** [PENDING_VALIDATION: calibration rationale]

---

## 5. Null model design

**Decision:** Two null models:
- Null A: global permutation of (frame_order, order) across all DAG nodes
- Null B: intra-frame permutation of (order) within each frame

**Rationale:** Null A tests whether topology alone predicts R.
Null B tests whether within-frame structure alone predicts R.
Both are more conservative (more similar to empirical) than a uniform random baseline.

**Status:** Computationally verified. z>10 for both.

---

## 6. Cycle handling

**Decision:** Remove cycle-creating edges (one cycle detected: Lomada_2025 → CantoQespiCruz_2025 → Escalerachayoq → Lomada_2025).

**Rationale:** A DAG is required for path enumeration. The cycle is likely
an RDF modelling artefact (Lomada_2025 is a dual node with complex temporal role).

**Status:** [PENDING_VALIDATION: ontological review of cycle nodes]

---

## 7. Energy component decomposition

**Decision:** Four additive components: type-transition, frame, phase-reset, dual-bonus.

**Rationale:** Follows the article's energy function definition.

**Status:** Computationally verified. All admitted paths have E=0.

---

## 8. No result fabrication

**Confirmed:** No ethnographic evidence, field observations, ritual constraints,
temporal relations, or parameter values have been invented or selected to
reproduce the published values. Negative results (structural redundancy of C_f,
small dual-node effect on β*) are reported as-is.
