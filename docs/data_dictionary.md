# Data Dictionary

## Source data

### `data/raw/qoyllurity.ttl`

The original 2025 Qoyllur Rit'i knowledge graph in RDF/Turtle format.

| Property | Value |
|----------|-------|
| Format | RDF/Turtle (OWL ontology) |
| Triples | 746 |
| Named individuals | ~74–75 (counting boundary) |
| Ontology prefix | `rit:` |
| Key classes | EventoRitual, LugarSagrado, MarcoTemporal, UnidadRitual |

**Key properties used in analysis:**

| Property | Usage |
|----------|-------|
| `rit:antesDe` | Explicit temporal precedence edges |
| `rit:tieneOrdenEvento` | Intra-frame event order (integer) |
| `rit:tieneOrden` | Global phase order (integer) |
| `rit:perteneceAMarco` | Frame membership |
| `rit:esLugarSagrado` | Dual event-place flag |

---

## Derived data

### `data/validation/temporal_validation.csv`

Nodes and their temporal attribute completeness. Columns:
- `node_id`: RDF local name
- `has_frame`: boolean
- `has_order_q`: boolean (tieneOrden present)
- `has_order_f`: boolean (tieneOrdenEvento present)
- `issues`: pipe-separated list of issues

### `data/validation/edge_validation.csv`

DAG edges with provenance. Columns:
- `source`, `target`: node IDs
- `provenance`: one of {antesDe, intra_frame_order, inter_frame_order, cross_frame}

### `data/validation/field_constraints.csv`

Placeholder file for ethnographically-validated temporal constraints.
Columns: `constraint_id`, `description`, `source`, `validated`.
Currently empty — requires [PENDING_VALIDATION PV-01].

---

## Results

### `results/tables/`

| File | Contents |
|------|----------|
| `01_reproduction_results.json` | Audit of all claimed article values |
| `01_Rl_profile.csv` | R_ℓ at each path length |
| `02_nodes.csv` | Node inventory with attributes |
| `02_edges_with_provenance.csv` | All DAG edges with construction method |
| `02_cycles.csv` | Detected cycles |
| `02_cycle_resolution_sensitivity.csv` | Effect of cycle removal |
| `03_constraint_comparison.csv` | R values for none/Cf/Cq/CfCq/Clex |
| `03_constraints_by_length.csv` | R_ℓ by constraint |
| `03_rejected_paths.csv` | Paths rejected by each constraint |
| `04_edge_removal_sensitivity.csv` | R after removing each edge |
| `04_length_sweep.csv` | R vs ℓ_max |
| `05_path_energies.csv` | Energy decomposition per path |
| `05_energy_parameter_sweep.csv` | β* vs (λ_q, λ_f) |
| `06_thermodynamic_curves.csv` | S, Cv, ⟨E⟩ vs β |
| `06_finite_size_thermo.csv` | Per-length sub-ensemble thermodynamics |
| `07_null_model_summary.csv` | Null A and B R, z, p values |
| `08_dual_node_inventory.csv` | 5 dual nodes with path statistics |
| `09_key_numbers.json` | Consolidated summary |

### `results/figures/`

One PDF + PNG per stage.

### `results/reports/`

| File | Contents |
|------|----------|
| `reviewer_response_matrix.md` | Full comment-by-comment response |
| `R2G_meta_analysis.md` | Empirical grounding meta-analysis |
| `key_numbers.json` | Numbers for manuscript tables |
