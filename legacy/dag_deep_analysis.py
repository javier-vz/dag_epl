#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dag_deep_analysis.py
====================
Three deeper analyses for the EPL paper:

  A) Constraint attribution: which constraint kills long paths
  B) Fine-grained energy with spatial/type weights → richer Hβ
  C) Critical β: numerical and analytical estimate of β*

Run from the folder containing Qoyllurity.ttl.

Requires:
    pip install rdflib networkx numpy matplotlib scipy
"""

import numpy as np
import networkx as nx
import matplotlib.pyplot as plt
import matplotlib as mpl
from rdflib import Graph, Namespace
from collections import defaultdict
from scipy.optimize import brentq
import random, math

mpl.rcParams.update({
    'font.family': 'serif', 'font.size': 11,
    'axes.labelsize': 12, 'axes.titlesize': 12,
    'legend.fontsize': 10, 'xtick.labelsize': 10,
    'ytick.labelsize': 10,
    'axes.spines.top': False, 'axes.spines.right': False,
    'figure.dpi': 150,
})
BLUE   = '#2563a8'
CORAL  = '#e05c3a'
GREEN  = '#1a7a3f'
PURPLE = '#6b3fa0'
ORANGE = '#d97706'
TEAL   = '#0e7490'

TTL_PATH = "Qoyllurity.ttl"
NS = Namespace("http://example.org/festividades#")

# ============================================================================
# SHARED: load + build DAG (same as dag_figures.py)
# ============================================================================

def load_ttl(ttl_path):
    g = Graph()
    g.parse(ttl_path, format='turtle')
    entities = {}
    for s, p, o in g:
        sid  = str(s).split('#')[-1] if '#' in str(s) else str(s)
        prop = str(p).split('#')[-1] if '#' in str(p) else str(p)
        oid  = str(o).split('#')[-1] if '#' in str(o) else str(o)
        if sid not in entities:
            entities[sid] = {
                'labels': [], 'types': set(),
                'order': None, 'frame_order': None,
                'relaciones': defaultdict(list),
            }
        ent = entities[sid]
        if prop == 'label':       ent['labels'].append(str(o))
        elif prop == 'type':      ent['types'].add(oid)
        elif prop == 'tieneOrdenEvento':
            try: ent['order'] = int(str(o))
            except: pass
        elif prop == 'tieneOrden':
            try: ent['frame_order'] = int(str(o))
            except: pass
        else: ent['relaciones'][prop].append(oid)
    for eid, ent in entities.items():
        ent['is_event'] = 'EventoRitual' in ent['types']
        ent['is_place'] = any(t in ent['types'] for t in ['Lugar','LugarSagrado','Apu'])
        ent['is_dual']  = ent['is_event'] and ent['is_place']
        ent['is_frame'] = eid in [
            'Dia1_SabadoPreparacion','Dia2_DomingoPartida',
            'Dia3_LunesAscenso','NocheLunesMartes_Glaciar',
            'Dia4_MartesDescensoYLomada','NocheMartesMiercoles_Lomada',
            'Dia5_MiercolesAlba']
    return g, entities

def build_full_dag(g, entities):
    relevant = {eid for eid, ent in entities.items()
                if ent['is_event'] or ent['is_frame']}
    G = nx.DiGraph()
    for eid in relevant:
        G.add_node(eid, **{k:v for k,v in entities[eid].items()
                           if k not in ['relaciones','types']})
    for s, p, o in g:
        prop = str(p).split('#')[-1] if '#' in str(p) else str(p)
        if prop == 'antesDe':
            u = str(s).split('#')[-1]; v = str(o).split('#')[-1]
            if u in relevant and v in relevant:
                G.add_edge(u, v, rel='antesDe')
    frame_events = defaultdict(list)
    for s, p, o in g:
        prop = str(p).split('#')[-1] if '#' in str(p) else str(p)
        if prop == 'defineMarcoTemporal':
            frame = str(s).split('#')[-1]; event = str(o).split('#')[-1]
            order = entities.get(event, {}).get('order', 999)
            frame_events[frame].append((order, event))
    for frame, evs in frame_events.items():
        for i, (_, u) in enumerate(sorted(evs)):
            for _, v in sorted(evs)[i+1:i+2]:
                if u in G and v in G and not G.has_edge(u, v):
                    G.add_edge(u, v, rel='intra_frame_order')
    frames_ordered = sorted(
        [(ent['frame_order'], eid) for eid, ent in entities.items()
         if ent.get('frame_order') is not None and eid in relevant],
        key=lambda x: x[0])
    for i in range(len(frames_ordered)-1):
        u, v = frames_ordered[i][1], frames_ordered[i+1][1]
        if u in G and v in G and not G.has_edge(u, v):
            G.add_edge(u, v, rel='inter_frame_order')
    for i in range(len(frames_ordered)-1):
        fu, fv = frames_ordered[i][1], frames_ordered[i+1][1]
        evs_u = sorted(frame_events.get(fu,[]), key=lambda x: x[0])
        evs_v = sorted(frame_events.get(fv,[]), key=lambda x: x[0])
        if evs_u and evs_v:
            lu, fv2 = evs_u[-1][1], evs_v[0][1]
            if lu in G and fv2 in G and not G.has_edge(lu, fv2):
                G.add_edge(lu, fv2, rel='cross_frame')
    while not nx.is_directed_acyclic_graph(G):
        try:
            cycle = nx.find_cycle(G)
            G.remove_edge(cycle[-1][0], cycle[-1][1])
        except nx.NetworkXNoCycle:
            break
    return G, frame_events

def enumerate_paths(G, max_length=15):
    paths = []
    sources = [n for n in G.nodes() if G.in_degree(n) == 0]
    def dfs(node, path):
        if len(path) > 1: paths.append(list(path))
        if len(path)-1 >= max_length: return
        for nb in G.successors(node):
            if nb not in path:
                path.append(nb); dfs(nb, path); path.pop()
    for src in sources: dfs(src, [src])
    return paths


# ============================================================================
# A) CONSTRAINT ATTRIBUTION
# ============================================================================

def make_named_constraints(entities):
    """Returns list of (name, function) pairs."""

    def C1(path, entities):
        """Frame monotonicity: frame index must be non-decreasing."""
        for i in range(len(path)-1):
            fo_u = entities.get(path[i],{}).get('frame_order')
            fo_v = entities.get(path[i+1],{}).get('frame_order')
            if fo_u is not None and fo_v is not None and fo_v < fo_u:
                return False
        return True

    def C2(path, entities):
        """Intra-frame order: event order index must be non-decreasing within a frame."""
        for i in range(len(path)-1):
            o_u = entities.get(path[i],{}).get('order')
            o_v = entities.get(path[i+1],{}).get('order')
            if o_u is not None and o_v is not None and o_v < o_u:
                return False
        return True

    return [('C1 frame monotonicity', C1),
            ('C2 intra-frame order',  C2)]

def constraint_attribution(all_paths, entities):
    """
    For each forbidden path, record which constraint(s) kill it.
    Returns:
      - per_constraint_Rl: dict name -> {l: Rl}
      - first_killer: dict name -> count (which constraint fires first)
    """
    named = make_named_constraints(entities)
    all_constraints = [f for _, f in named]
    names = [n for n, _ in named]

    # per-constraint Rℓ: apply only that one constraint
    per_Rl = {name: defaultdict(lambda: [0, 0]) for name, _ in named}
    for p in all_paths:
        l = len(p) - 1
        for name, C in named:
            per_Rl[name][l][1] += 1  # total
            if C(p, entities):
                per_Rl[name][l][0] += 1  # passes

    # first killer among all constraints
    first_killer = defaultdict(int)
    for p in all_paths:
        for name, C in named:
            if not C(p, entities):
                first_killer[name] += 1
                break  # first one that fails

    return per_Rl, first_killer, names


# ============================================================================
# B) FINE-GRAINED ENERGY
# ============================================================================

# Node type categories
def node_type(eid, entities):
    ent = entities.get(eid, {})
    if ent.get('is_dual'):   return 'dual'
    if ent.get('is_event'):  return 'event'
    if ent.get('is_place'):  return 'place'
    if ent.get('is_frame'):  return 'frame'
    return 'other'

# Transition cost matrix (asymmetric)
# Rows = from_type, cols = to_type
# Values reflect semantic naturalness: lower = more natural
TRANSITION_COSTS = {
    ('event',  'event'):  0.0,   # natural sequential flow
    ('event',  'dual'):   0.0,   # event leads into dual node
    ('event',  'place'):  0.5,   # event at place: slight cost
    ('event',  'frame'):  0.2,
    ('dual',   'event'):  0.0,   # dual node bridges naturally
    ('dual',   'dual'):   0.1,
    ('dual',   'place'):  0.3,
    ('dual',   'frame'):  0.2,
    ('place',  'event'):  0.4,   # place before event
    ('place',  'dual'):   0.2,
    ('place',  'place'):  2.0,   # penalized by C3
    ('place',  'frame'):  1.0,
    ('frame',  'event'):  0.0,   # frame → first event: natural
    ('frame',  'dual'):   0.0,
    ('frame',  'place'):  0.8,
    ('frame',  'frame'):  0.3,
    ('other',  'other'):  1.0,
}

def fine_edge_energy(u, v, entities):
    """Multi-component energy with type transitions + order penalties."""
    eu, ev = entities.get(u,{}), entities.get(v,{})
    tu, tv = node_type(u, entities), node_type(v, entities)

    # Type transition cost
    e_type = TRANSITION_COSTS.get((tu, tv), 1.0)

    # Frame order penalty
    fo_u, fo_v = eu.get('frame_order'), ev.get('frame_order')
    e_frame = 0.0
    if fo_u is not None and fo_v is not None:
        if fo_v < fo_u:   e_frame = 3.0
        elif fo_v > fo_u: e_frame = -0.2  # bonus for forward

    # Intra-frame order penalty
    o_u, o_v = eu.get('order'), ev.get('order')
    e_order = 0.0
    if o_u is not None and o_v is not None:
        if o_v < o_u: e_order = 2.0

    # Dual bonus
    e_dual = -0.5 if (eu.get('is_dual') or ev.get('is_dual')) else 0.0

    return max(0.0, e_type + e_frame + e_order + e_dual)

def fine_path_energy(path, entities):
    return sum(fine_edge_energy(path[i], path[i+1], entities)
               for i in range(len(path)-1))

def boltzmann_entropy_fine(paths, entities, beta):
    if not paths: return 0.0
    energies = np.array([fine_path_energy(p, entities) for p in paths])
    log_w = -beta * energies
    log_w -= np.max(log_w)
    w = np.exp(log_w); Z = w.sum()
    probs = w / Z
    return float(-np.sum(probs * np.log(probs + 1e-15)))

def mean_energy(paths, entities, beta):
    """<E>_β = Σ E(π) P_β(π)"""
    if not paths: return 0.0
    energies = np.array([fine_path_energy(p, entities) for p in paths])
    log_w = -beta * energies
    log_w -= np.max(log_w)
    w = np.exp(log_w); Z = w.sum()
    probs = w / Z
    return float(np.sum(probs * energies))

def heat_capacity(paths, entities, beta):
    """C_β = β² * Var[E]_β"""
    if not paths: return 0.0
    energies = np.array([fine_path_energy(p, entities) for p in paths])
    log_w = -beta * energies
    log_w -= np.max(log_w)
    w = np.exp(log_w); Z = w.sum()
    probs = w / Z
    E_mean = np.sum(probs * energies)
    E2_mean = np.sum(probs * energies**2)
    var_E = E2_mean - E_mean**2
    return float(beta**2 * var_E)


# ============================================================================
# C) CRITICAL BETA
# ============================================================================

def find_beta_critical(all_paths, admissible, entities, method='heat_capacity'):
    """
    Estimate β* using three methods:
      1. Peak of heat capacity C_β (phase transition analogy)
      2. Max of |dH/dβ| (inflection of entropy curve)
      3. Crossing point where H_β(DAG) - H_β(sem) < threshold
    """
    betas = np.linspace(0.01, 15.0, 500)

    # Method 1: peak of C_β
    Cv = np.array([heat_capacity(all_paths, entities, b) for b in betas])
    beta_star_Cv = float(betas[np.argmax(Cv)])

    # Method 2: inflection of H_β(DAG) — max |dH/dβ|
    H_dag = np.array([boltzmann_entropy_fine(all_paths, entities, b) for b in betas])
    dH    = np.abs(np.gradient(H_dag, betas))
    beta_star_dH = float(betas[np.argmax(dH)])

    # Method 3: ΔH < 5% of initial ΔH
    H_sem = np.array([boltzmann_entropy_fine(admissible, entities, b) for b in betas])
    delta_H = H_dag - H_sem
    delta_H0 = delta_H[0]
    threshold = 0.05 * delta_H0
    crossings = np.where(delta_H < threshold)[0]
    beta_star_cross = float(betas[crossings[0]]) if len(crossings) > 0 else float(betas[-1])

    return betas, Cv, H_dag, H_sem, delta_H, beta_star_Cv, beta_star_dH, beta_star_cross


# ============================================================================
# MAIN
# ============================================================================

def main():
    print("Loading TTL and building DAG...")
    g, entities = load_ttl(TTL_PATH)
    G, frame_events = build_full_dag(g, entities)
    all_paths = enumerate_paths(G, max_length=15)

    named_constraints = make_named_constraints(entities)
    all_C = [f for _, f in named_constraints]
    admissible = [p for p in all_paths
                  if all(C(p, entities) for C in all_C)]

    ls = sorted(set(len(p)-1 for p in all_paths))
    length_dist = defaultdict(int)
    for p in all_paths: length_dist[len(p)-1] += 1

    print(f"  |ΩDAG|={len(all_paths)}, |Ωsem|={len(admissible)}")

    # ── A: Constraint attribution ─────────────────────────────────────────
    print("\n[A] Constraint attribution...")
    per_Rl, first_killer, names = constraint_attribution(all_paths, entities)

    print("  First-killer counts:")
    for name in names:
        print(f"    {name}: {first_killer.get(name, 0)} paths")

    # ── B: Fine-grained energy ────────────────────────────────────────────
    print("\n[B] Fine-grained energy Hβ...")
    betas_coarse = [0.0, 0.5, 1.0, 2.0, 3.0, 5.0, 8.0, 10.0]
    H_dag_fine = [boltzmann_entropy_fine(all_paths,  entities, b) for b in betas_coarse]
    H_sem_fine = [boltzmann_entropy_fine(admissible, entities, b) for b in betas_coarse]
    for b, hd, hs in zip(betas_coarse, H_dag_fine, H_sem_fine):
        print(f"  β={b:5.1f}: H_DAG={hd:.4f}  H_sem={hs:.4f}  ΔH={hd-hs:.4f}")

    # ── C: Critical beta ──────────────────────────────────────────────────
    print("\n[C] Finding β*...")
    betas, Cv, H_dag, H_sem, delta_H, b_Cv, b_dH, b_cross = \
        find_beta_critical(all_paths, admissible, entities)
    print(f"  β* from peak C_β       : {b_Cv:.3f}")
    print(f"  β* from max |dH/dβ|    : {b_dH:.3f}")
    print(f"  β* from ΔH < 5% ΔH₀   : {b_cross:.3f}")

    # ── FIGURES ───────────────────────────────────────────────────────────

    # Figure A1: Rℓ per constraint
    fig, ax = plt.subplots(figsize=(6, 4))
    colors_c = [BLUE, CORAL, GREEN, PURPLE]
    for (name, _), col in zip(named_constraints, colors_c):
        data = per_Rl[name]
        ls_c = sorted(data.keys())
        Rls  = [data[l][0]/data[l][1] if data[l][1] > 0 else 0 for l in ls_c]
        ax.plot(ls_c, Rls, 'o-', color=col, lw=2, ms=5, label=name)
    ax.set_xlabel(r'Path length $\ell$')
    ax.set_ylabel(r'$R_\ell$ (single constraint)')
    ax.set_ylim(-0.05, 1.08)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.25, linestyle='--')
    fig.tight_layout()
    fig.savefig('figA1_constraint_Rl.pdf', bbox_inches='tight')
    fig.savefig('figA1_constraint_Rl.png', bbox_inches='tight')
    plt.close()
    print("\nSaved figA1")

    # Figure A2: First-killer bar chart
    fig, ax = plt.subplots(figsize=(5, 3.5))
    fk_names  = [n for n in names if first_killer.get(n,0) > 0]
    fk_counts = [first_killer[n] for n in fk_names]
    short = [n.split(' ')[0] for n in fk_names]  # C1, C2, etc.
    bars = ax.bar(short, fk_counts, color=[BLUE, CORAL, GREEN, PURPLE][:len(fk_names)],
                  alpha=0.85, edgecolor='white')
    ax.bar_label(bars, padding=3)
    ax.set_xlabel('Constraint')
    ax.set_ylabel('Forbidden paths (first killer)')
    ax.grid(axis='y', alpha=0.25, linestyle='--')
    fig.tight_layout()
    fig.savefig('figA2_first_killer.pdf', bbox_inches='tight')
    fig.savefig('figA2_first_killer.png', bbox_inches='tight')
    plt.close()
    print("Saved figA2")

    # Figure B: Fine-grained Hβ (richer than original)
    betas_fine = np.linspace(0, 10, 200)
    H_dag_plot = [boltzmann_entropy_fine(all_paths,  entities, b) for b in betas_fine]
    H_sem_plot = [boltzmann_entropy_fine(admissible, entities, b) for b in betas_fine]

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(betas_fine, H_dag_plot, '-', color=BLUE, lw=2,
            label=r'$H_\beta(\Omega_{\mathrm{DAG}})$')
    ax.plot(betas_fine, H_sem_plot, '-', color=CORAL, lw=2,
            label=r'$H_\beta(\Omega_{\mathrm{sem}})$')
    ax.fill_between(betas_fine, H_sem_plot, H_dag_plot,
                    alpha=0.10, color=BLUE, label=r'$\Delta H_\beta$')
    ax.axvline(b_Cv, color=GREEN, ls='--', lw=1.4,
               label=rf'$\beta^*={b_Cv:.2f}$ (peak $C_\beta$)')
    ax.set_xlabel(r'Inverse temperature $\beta$')
    ax.set_ylabel(r'$H_\beta$')
    ax.legend(fontsize=9)
    ax.grid(alpha=0.25, linestyle='--')
    fig.tight_layout()
    fig.savefig('figB_fine_entropy.pdf', bbox_inches='tight')
    fig.savefig('figB_fine_entropy.png', bbox_inches='tight')
    plt.close()
    print("Saved figB")

    # Figure C: β* — heat capacity + ΔH
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))

    # C_β
    ax1.plot(betas, Cv, '-', color=TEAL, lw=2)
    ax1.axvline(b_Cv, color=ORANGE, ls='--', lw=1.5,
                label=rf'$\beta^*={b_Cv:.2f}$')
    ax1.set_xlabel(r'$\beta$')
    ax1.set_ylabel(r'$C_\beta = \beta^2 \mathrm{Var}[E]_\beta$')
    ax1.set_title('Heat capacity')
    ax1.legend()
    ax1.grid(alpha=0.25, linestyle='--')

    # ΔH vs β
    ax2.plot(betas, delta_H, '-', color=PURPLE, lw=2)
    ax2.axvline(b_cross, color=ORANGE, ls='--', lw=1.5,
                label=rf'$\beta^*={b_cross:.2f}$ ($\Delta H < 5\%$)')
    ax2.axhline(0.05 * delta_H[0], color='gray', ls=':', lw=1,
                label=r'$5\%$ threshold')
    ax2.set_xlabel(r'$\beta$')
    ax2.set_ylabel(r'$\Delta H_\beta = H_\beta(\Omega_{\mathrm{DAG}}) - H_\beta(\Omega_{\mathrm{sem}})$')
    ax2.set_title(r'Entropy gap $\Delta H_\beta$')
    ax2.legend(fontsize=9)
    ax2.grid(alpha=0.25, linestyle='--')

    fig.tight_layout()
    fig.savefig('figC_beta_critical.pdf', bbox_inches='tight')
    fig.savefig('figC_beta_critical.png', bbox_inches='tight')
    plt.close()
    print("Saved figC")

    # Summary
    print("\n" + "="*55)
    print("SUMMARY FOR PAPER")
    print("="*55)
    print(f"  Dominant first-killer constraint: "
          f"{max(first_killer, key=first_killer.get)}")
    print(f"  β* (heat capacity peak): {b_Cv:.3f}")
    print(f"  β* (entropy inflection): {b_dH:.3f}")
    print(f"  β* (ΔH < 5% threshold) : {b_cross:.3f}")
    print(f"  ΔH at β=0 (fine energy): {H_dag_plot[0]-H_sem_plot[0]:.4f}")


if __name__ == "__main__":
    main()
