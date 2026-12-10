"""
Core unit tests for the ritualdag package.
Run with: pytest tests/
"""
import sys
from pathlib import Path as _P
import os as _os
_ROOT = _P(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT / "src"))
_os.chdir(_ROOT)
import pytest
import networkx as nx
from ritualdag.loader import load_ttl
from ritualdag.dag import build_dag, dag_stats
from ritualdag.paths import enumerate_paths, apply_constraint, survival_stats
from ritualdag.energy import path_energy, thermodynamic_curves, DEFAULT_PARAMS
import numpy as np

from ritualdag.loader import DEFAULT_TTL
TTL = DEFAULT_TTL

@pytest.fixture(scope="module")
def kg():
    g, entities = load_ttl(TTL)
    return g, entities

@pytest.fixture(scope="module")
def dag(kg):
    g, entities = kg
    G, frame_events = build_dag(g, entities)
    return G, frame_events, entities

@pytest.fixture(scope="module")
def paths(dag):
    G, _, entities = dag
    all_p = enumerate_paths(G, max_length=15)
    sem_p = apply_constraint(all_p, entities, "Cq")
    return all_p, sem_p, entities

# ─── Graph tests ──────────────────────────────────────────────────────────────

class TestLoader:
    def test_triple_count(self, kg):
        g, _ = kg
        assert len(g) == 746

    def test_frames(self, kg):
        _, entities = kg
        n_frames = sum(1 for e in entities.values() if e["is_frame"])
        assert n_frames == 7

    def test_dual_nodes(self, kg):
        _, entities = kg
        n_dual = sum(1 for e in entities.values() if e["is_dual"])
        assert n_dual == 5

class TestDAG:
    def test_is_dag(self, dag):
        G, _, _ = dag
        assert nx.is_directed_acyclic_graph(G), "DAG must be acyclic"

    def test_node_count(self, dag):
        G, _, _ = dag
        assert len(G.nodes()) == 35

    def test_edge_count(self, dag):
        G, _, _ = dag
        assert len(G.edges()) == 35

    def test_sources(self, dag):
        G, _, _ = dag
        sources = [n for n in G.nodes() if G.in_degree(n) == 0]
        assert len(sources) == 2

    def test_sinks(self, dag):
        G, _, _ = dag
        sinks = [n for n in G.nodes() if G.out_degree(n) == 0]
        assert len(sinks) == 3

    def test_longest_path(self, dag):
        G, _, _ = dag
        lp = nx.dag_longest_path_length(G)
        assert lp == 25

class TestPaths:
    def test_omega_dag(self, paths):
        all_p, _, _ = paths
        assert len(all_p) == 43

    def test_omega_sem(self, paths):
        _, sem_p, _ = paths
        assert len(sem_p) == 17

    def test_R_value(self, paths):
        all_p, sem_p, _ = paths
        R = len(sem_p) / len(all_p)
        assert abs(R - 0.3953) < 0.001

    def test_onset_length(self, paths):
        all_p, sem_p, _ = paths
        stats = survival_stats(all_p, sem_p)
        assert stats["onset_length"] == 8

    def test_absorbing_length(self, paths):
        all_p, sem_p, _ = paths
        stats = survival_stats(all_p, sem_p)
        assert stats["absorbing_length"] == 9

    def test_Cf_redundant(self, paths):
        """C_f should admit all 43 paths (structurally redundant)."""
        all_p, _, entities = paths
        cf_p = apply_constraint(all_p, entities, "Cf")
        assert len(cf_p) == 43

    def test_Clex_admits_all(self, paths):
        """C_lex should admit all 43 paths at L=15."""
        all_p, _, entities = paths
        lex_p = apply_constraint(all_p, entities, "Clex")
        assert len(lex_p) == 43

class TestEnergy:
    def test_admitted_paths_zero_energy(self, paths):
        """All admitted paths should have E=0."""
        _, sem_p, entities = paths
        for p in sem_p:
            E = path_energy(p, entities)
            assert E == 0.0, f"Path {p[:3]}... has E={E}"

    def test_rejected_paths_positive_energy(self, paths):
        """Rejected paths should have E>0."""
        all_p, sem_p, entities = paths
        rejected = [p for p in all_p if p not in sem_p]
        for p in rejected:
            E = path_energy(p, entities)
            assert E > 0.0, f"Rejected path {p[:3]}... has E=0"

    def test_thermodynamics_shape(self, paths):
        all_p, _, entities = paths
        betas = np.linspace(0.01, 3.0, 50)
        thermo = thermodynamic_curves(all_p, entities, betas)
        assert "entropy" in thermo
        assert "heat_capacity" in thermo
        assert len(thermo["entropy"]) == 50

    def test_entropy_decreasing(self, paths):
        """Entropy should be non-increasing in β."""
        all_p, _, entities = paths
        betas = np.linspace(0.01, 5.0, 100)
        thermo = thermodynamic_curves(all_p, entities, betas)
        S = thermo["entropy"]
        diffs = np.diff(S)
        # Allow tiny numerical noise
        assert np.all(diffs <= 1e-6), "Entropy should be non-increasing"

    def test_delta_H(self, paths):
        all_p, _, entities = paths
        betas = np.linspace(0.01, 10.0, 200)
        thermo = thermodynamic_curves(all_p, entities, betas)
        delta_H = thermo["entropy"][0] - thermo["entropy"][-1]
        assert abs(delta_H - 0.928) < 0.01


# ─── Reproducibility and fidelity to the original scripts ────────────────────

import subprocess, importlib.util, os

def test_dag_independent_of_hash_seed():
    """The original scripts gave 43/17 or 50/19 depending on PYTHONHASHSEED."""
    code = ("import sys; sys.path.insert(0, 'src');"
            "from ritualdag.loader import load_ttl; from ritualdag.dag import build_dag;"
            "from ritualdag.paths import enumerate_paths, apply_constraint;"
            "g, e = load_ttl(); G, _ = build_dag(g, e); P = enumerate_paths(G, max_length=15);"
            "print(sorted(G.edges()), len(P), len(apply_constraint(P, e, 'Cq')))")
    outs = {subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                           env=dict(os.environ, PYTHONHASHSEED=str(h)), check=True).stdout
            for h in (1, 3, 6)}
    assert len(outs) == 1


def test_other_ttl_version_rejected(tmp_path):
    from ritualdag.loader import DEFAULT_TTL
    other = tmp_path / "other.ttl"
    other.write_bytes(DEFAULT_TTL.read_bytes() + b"\n# modified\n")
    with pytest.raises(ValueError):
        load_ttl(other)


def test_all_cycle_breaks_give_dag():
    from ritualdag.dag import CYCLE_EDGES
    g, entities = load_ttl(TTL)
    for edge in CYCLE_EDGES:
        G, _ = build_dag(g, entities, drop_edges=[edge])
        assert nx.is_directed_acyclic_graph(G)
        assert G.number_of_nodes() == 35 and G.number_of_edges() == 35


def test_energy_matches_original_script(paths):
    """energy.py must reproduce legacy/dag_deep_analysis.py fine_path_energy."""
    all_p, _, entities = paths
    spec = importlib.util.spec_from_file_location(
        "legacy_deep", _ROOT / "legacy" / "dag_deep_analysis.py")
    legacy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(legacy)
    for p in all_p:
        assert abs(path_energy(p, entities) - legacy.fine_path_energy(p, entities)) < 1e-12


def test_beta_star_matches_article(paths):
    all_p, _, entities = paths
    betas = np.linspace(0.01, 15.0, 500)   # grid of the original script
    C = thermodynamic_curves(all_p, entities, betas)["heat_capacity"]
    assert abs(betas[np.argmax(C)] - 1.03) < 0.005
