# Data dictionary

## Input

### `data/raw/qoyllurity_2025_article.ttl`
The 2025 Qoyllur Rit'i graph used in the article (RDF/Turtle, OWL).
Namespace `http://example.org/festividades#`. 746 triples, 74 `owl:NamedIndividual`.
SHA-256 (after CRLF→LF): `ae419bca13cc7dd3311b4dea65df678616350f097660f580b16e55bbde905db1`.

Classes (`owl:Class`): Colectivo, ConjuntoMultimedia, Danza, Danzante, EventoRitual,
Festividad, Individuo, Lugar, Nacion, ObjetoRitual, Participante, Peregrino,
PracticaCultural, RecursoMultimedia, Ukumari, Vestimenta.

Properties used to build the temporal backbone:

| Property | Count | Meaning in the pipeline |
|---|---|---|
| `defineMarcoTemporal` | 28 | frame → event membership |
| `tieneOrdenEvento` | 28 | phase index q of an event within its frame |
| `tieneOrden` | 7 | order f of the 7 frames |
| `antesDe` | 8 | explicit precedence between events |

Node roles:
- **Frame:** one of the 7 individuals carrying `tieneOrden` (Dia1–Dia5 and the two nights). Frames are also typed `EventoRitual`.
- **Event:** an `EventoRitual` that is not a frame (28).
- **Dual node:** typed both `EventoRitual` and `Lugar` (5).

## DAG edges (`rel` attribute)

| rel | Origin |
|---|---|
| `antesDe` | explicit RDF triple |
| `intra_frame_order` | consecutive events in a frame, sorted by q |
| `inter_frame_order` | consecutive frames, sorted by f |
| `cross_frame` | last event of frame k → first event of frame k+1 |

## Validation tables (`data/validation/`)
| File | Contents |
|---|---|
| `temporal_validation.csv` | nodes with temporal issues (written by stage 02) |
| `edge_validation.csv` | every DAG edge, its origin and an empty decision column |
| `field_constraints.csv` | constraints and parameters awaiting ethnographic validation |

## Results (`results/tables/`)
| File | Stage | Contents |
|---|---|---|
| `01_original_reproduction.json` | 01 | every reproduced value and any discrepancies |
| `01_original_paths.csv`, `01_node_inventory.csv`, `01_edge_inventory.csv` | 01 | paths, nodes, edges |
| `02_nodes.csv`, `02_edges_with_provenance.csv`, `02_cycles.csv` | 02 | backbone audit |
| `02_temporal_attribute_issues.csv` | 02 | Lomada_2025 (two frames), VisitaIglesiaCcatcca_2025 (no frame) |
| `02_cycle_resolution_sensitivity.csv` | 02 | all three cycle breaks × L ∈ {15, 25}, with null-model z |
| `03_constraint_comparison.csv`, `03_constraints_by_length.csv`, `03_rejected_paths.csv` | 03 | none / Cf / Cq / CfCq / Clex |
| `04_length_sweep.csv` | 04 | R for ℓ_max = 1…30 |
| `04_edge_removal_sensitivity.csv`, `04_robustness_report.json` | 04 | single-edge removal at L = 15 and 25 |
| `05_path_energies.csv`, `05_energy_parameter_sweep.csv`, `05_energy_audit_report.json` | 05 | energy decomposition, λ sweep |
| `06_thermodynamic_curves.csv`, `06_finite_size_thermo.csv`, `06_thermodynamics_report.json` | 06 | S, C_v, ⟨E⟩ vs β |
| `07_null_model_summary.csv`, `07_null_model_summary_full_length.csv`, `07_empirical_significance.csv` | 07 | Null A / B at L = 15 and 25 |
| `08_dual_node_inventory.csv`, `08_paths_dual_analysis.csv`, `08_dual_nodes_report.json` | 08 | dual nodes |

`results/reports/` (stage 09): `reviewer_response_matrix.md`, `R2G_meta_analysis.md`, `key_numbers.json`.
`results/figures/`: one PDF and one PNG per stage.
