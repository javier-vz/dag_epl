# Reviewer Comment → Stage Mapping

This document maps each EPL reviewer comment to the analysis stage that addresses it.

| Comment | Stage | Script | Key Output |
|---------|-------|--------|------------|
| R1.1 Reproducibility | 01 | 01_reproduce_original.py | 01_original_reproduction.json |
| R1.2 Code availability | — | All scripts provided | README.md |
| R1.3 Data provenance | — | data/raw/qoyllurity_2025_article.ttl (SHA-256 pinned) | data_dictionary.md |
| R1.4 Constraint justification | 03 | 03_compare_constraints.py | 03_constraint_comparison.csv |
| R1.5 Terminology | — | Manuscript v2.5 | — |
| R2.1 Null models | 07 | 07_null_models.py | 07_null_model_summary.csv, 07_null_model_summary_full_length.csv |
| R2.2 Topology sensitivity | 02, 04 | 02_audit_backbone.py, 04_path_robustness.py | 02_cycle_resolution_sensitivity.csv, 04_edge_removal_sensitivity.csv |
| R2.3 Length sensitivity | 04 | 04_path_robustness.py | 04_length_sweep.csv |
| R2.4 C_lex alternative | 03 | 03_compare_constraints.py | 03_constraint_comparison.csv |
| R2.5 Energy parameters | 05 | 05_energy_audit.py | 05_energy_parameter_sweep.csv |
| R2.6 Energy alternatives | 05 | 05_energy_audit.py | 05_path_energies.csv |
| R2.7 Thermodynamic interp. | 06 | 06_thermodynamics.py | 06_thermodynamic_curves.csv |
| R2.8 Finite-size effects | 06 | 06_thermodynamics.py | 06_finite_size_thermo.csv |
| R2.9 Dual-role nodes | 08 | 08_dual_nodes.py | 08_dual_node_inventory.csv |
| R2.G Empirical grounding | 09 | 09_reports.py | R2G_meta_analysis.md |
