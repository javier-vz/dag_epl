# ritual-dag-epl-reanalysis

Computational reanalysis of the EPL submission  
*"Phase-coherence constraints and path-space contraction in a ritual knowledge graph"*

This repository provides reproducible evidence addressing all reviewer comments
(R1.1–R1.5, R2.1–R2.9, R2.G) on the EPL resubmission.

---

## Quick start

```bash
# 1. Install dependencies
pip install -e ".[dev]" --break-system-packages
# or: conda env create -f environment.yml && conda activate ritualdag

# 2. Run all analysis stages
python scripts/run_all.py

# 3. Run test suite
pytest tests/ -v
```

---

## Repository structure

```
ritual-dag-epl-reanalysis/
├── src/ritualdag/           # Python package
│   ├── loader.py            # RDF/TTL parser
│   ├── dag.py               # DAG builder
│   ├── paths.py             # Path enumeration + constraints
│   ├── energy.py            # Boltzmann energy model
│   └── nullmodels.py        # Null model implementations
│
├── scripts/
│   ├── 01_reproduce_original.py   # Audit all article values
│   ├── 02_audit_backbone.py       # DAG topology audit
│   ├── 03_compare_constraints.py  # C_f/C_q/C_lex comparison
│   ├── 04_path_robustness.py      # Edge-removal + length sweep
│   ├── 05_energy_audit.py         # Parameter sensitivity
│   ├── 06_thermodynamics.py       # Full thermodynamic curves
│   ├── 07_null_models.py          # Statistical baselines
│   ├── 08_dual_nodes.py           # Dual-role node analysis
│   ├── 09_reports.py              # Reviewer response reports
│   └── run_all.py                 # Master pipeline runner
│
├── data/
│   ├── raw/qoyllurity.ttl         # Original 2025 KG (do not modify)
│   └── validation/                # Validation tables
│
├── results/
│   ├── figures/                   # PDF + PNG for each stage
│   ├── tables/                    # CSV + JSON outputs
│   └── reports/                   # Reviewer response markdown
│
├── docs/
│   ├── reviewer_matrix.md         # Comment → stage mapping
│   ├── methodological_decisions.md
│   ├── pending_human_validation.md
│   └── data_dictionary.md
│
├── tests/
│   └── test_core.py               # 21 unit tests (all pass)
│
└── legacy/                        # Original analysis scripts
```

---

## Key results (all verified in Stage 01)

| Quantity | Claimed | Found | Status |
|----------|---------|-------|--------|
| Triples | 746 | 746 | ✓ |
| Frames | 7 | 7 | ✓ |
| DAG \|V\| | 35 | 35 | ✓ |
| DAG \|E\| | 35 | 35 | ✓ |
| \|Ω₀\| | 43 | 43 | ✓ |
| \|Ω_phase\| | 17 | 17 | ✓ |
| R | 0.395 | 0.3953 | ✓ |
| ℓ_on | 8 | 8 | ✓ |
| ℓ_abs | 9 | 9 | ✓ |
| ΔH₀ | 0.928 nats | 0.928 nats | ✓ |

## Null model results (Stage 07)

| Model | R̄_null | z | p |
|-------|--------|---|---|
| Null A (global permutation, N=200) | 0.036 ± 0.031 | 11.43 | 0.005 |
| Null B (intra-frame, N=2000) | 0.179 ± 0.021 | 10.49 | 0.0005 |

The empirical R=0.395 is statistically exceptional under both null models.

---

## Integrity constraints

The following constraints were enforced throughout:

1. No ethnographic evidence, field observations, ritual constraints, or
   temporal relations have been invented.
2. Parameters were not selected to produce favourable results.
3. Negative results (structural redundancy of C_f, small dual-node effect)
   are reported as-is.
4. Only the original 2025 TTL file is used (no new KG versions).
5. Reviewer response comments are not marked resolved until computationally verified.

See `docs/pending_human_validation.md` for items requiring expert review.

---

## Reviewer → stage mapping

See `docs/reviewer_matrix.md` for the complete mapping.

The consolidated response matrix is at `results/reports/reviewer_response_matrix.md`.

---

## Dependencies

- Python ≥ 3.11
- rdflib, networkx, numpy, scipy, matplotlib, pandas
- pytest (for tests)

```bash
pip install rdflib networkx numpy scipy matplotlib pandas pytest \
    --break-system-packages
```
