# Pending Human Validation

Items that require expert ethnographic or ontological review before the
reanalysis results can be fully interpreted and the manuscript resubmitted.

## HIGH PRIORITY (required for resubmission)

### PV-01 — Ethnographic justification of C_q

**Claim:** Global phase monotonicity (C_q) is a valid constraint on Andean
ritual temporal sequences — i.e., the global ritual phase counter never
regresses across the full pilgrimage trajectory.

**What is needed:** Citation of or reference to ethnographic sources that
support this interpretation. If C_q is not ethnographically defensible,
the alternative C_lex should be adopted (which gives R=1.000, negating
the main result).

**Who should validate:** Ethnographer with field experience at Qoyllur Rit'i.

### PV-02 — Energy parameter calibration

**Claim:** λ_q=2.0 (phase-reset penalty) and λ_f=3.0 (frame-reversal penalty)
reflect the relative cultural weight of these constraint violations.

**What is needed:** Explicit justification or reference for these values.
Stage 05 shows the main thermodynamic conclusions are insensitive to λ_f,
but λ_q calibration affects β* significantly.

**Who should validate:** Author with knowledge of original parameterisation.

---

## MEDIUM PRIORITY (strengthens the manuscript)

### PV-03 — Cycle node ontology

**Situation:** One cycle was detected in the raw RDF and removed:
Lomada_2025 → CantoQespiCruz_2025 → Escalerachayoq → Lomada_2025.
Lomada_2025 is a dual node (event + place).

**What is needed:** Confirm that this cycle is an RDF modelling artefact and
not a genuine temporal loop in the ethnographic data. If it is intentional,
the DAG construction algorithm needs revision.

**Who should validate:** Ontologist or ethnographer familiar with the KG.

### PV-04 — Dual-node ontological review

**Situation:** 5 nodes are classified as dual (event + place):
ViajeVehicular_Paucartambo_Mahuayani_2025, Lomada_2025, Escalerachayoq,
IntiAlabado_2025, Pachakunapata.

**What is needed:** Confirm these are intentionally dual-role and that the
dual-bonus energy parameter has ethnographic support.

**Who should validate:** Ontologist or ethnographer.

### PV-05 — 7 nodes with incomplete temporal attributes

**Situation:** 7 EventoRitual nodes lack a complete (frame, order) pair:
Dia1–Dia5 day-level nodes and two night nodes. These are excluded from
the temporal backbone but present in the RDF.

**What is needed:** Confirm whether these should be included in the temporal
sequence analysis (requiring attribute completion) or excluded as intended.

**Who should validate:** Author with knowledge of the KG design.

---

## LOW PRIORITY (documentation quality)

### PV-06 — Individuals count discrepancy

**Situation:** The article claims 74 named individuals; the analysis finds 75.
The extra individual is likely a metadata or counting boundary difference.

**What is needed:** Confirm which counting method matches the article's claim.

### PV-07 — Longest-path interpretation

**Situation:** The longest DAG path has length 25. Its ethnographic
interpretation (as a complete pilgrimage trajectory) would strengthen
the narrative.

**What is needed:** Identify which nodes form this path and confirm it
corresponds to a plausible complete pilgrimage sequence.

---

*All computational evidence is in `results/`. This document should be
reviewed and each item marked RESOLVED or PENDING before manuscript submission.*
