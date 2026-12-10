#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
figB_with_null.py
=================
Generates figB (entropy vs beta) with null baseline integrated.

Null model: permute frame_order and order attributes of DAG nodes
while keeping topology fixed. Compute Hβ for N permutations and
plot mean ± 1 s.d. alongside empirical curves.

Usage:
    python figB_with_null.py

Requires:
    pip install rdflib networkx numpy matplotlib
"""

import numpy as np
import networkx as nx
import matplotlib.pyplot as plt
import matplotlib as mpl
from rdflib import Graph, Namespace
from collections import defaultdict
import random

mpl.rcParams.update({
    'font.family': 'serif', 'font.size': 11,
    'axes.labelsize': 12, 'axes.titlesize': 12,
    'legend.fontsize': 9, 'xtick.labelsize': 10,
    'ytick.labelsize': 10,
    'axes.spines.top': False, 'axes.spines.right': False,
    'figure.dpi': 150,
})

BLUE  = '#2563a8'
CORAL = '#e05c3a'
GREEN = '#1a7a3f'
GRAY  = '#888888'

TTL_PATH    = "Qoyllurity.ttl"
N_PERM      = 200     # permutations for null entropy curves
BETA_STAR   = 1.03
MAX_LENGTH  = 15

NS = Namespace("http://example.org/festividades#")

# ============================================================================
# 1. LOAD TTL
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
        if prop == 'label':           ent['labels'].append(str(o))
        elif prop == 'type':          ent['types'].add(oid)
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

# ============================================================================
# 2. BUILD DAG
# ============================================================================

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
        evs_sorted = sorted(evs, key=lambda x: x[0])
        for i in range(len(evs_sorted) - 1):
            u, v = evs_sorted[i][1], evs_sorted[i+1][1]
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

# ============================================================================
# 3. PATH ENUMERATION
# ============================================================================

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
# 4. CONSTRAINTS
# ============================================================================

def make_constraints(entities):
    def C1(path, entities):
        for i in range(len(path)-1):
            fo_u = entities.get(path[i],{}).get('frame_order')
            fo_v = entities.get(path[i+1],{}).get('frame_order')
            if fo_u is not None and fo_v is not None and fo_v < fo_u:
                return False
        return True
    def C2(path, entities):
        for i in range(len(path)-1):
            o_u = entities.get(path[i],{}).get('order')
            o_v = entities.get(path[i+1],{}).get('order')
            if o_u is not None and o_v is not None and o_v < o_u:
                return False
        return True
    return [C1, C2]

def is_admissible(path, entities, constraints):
    return all(C(path, entities) for C in constraints)

# ============================================================================
# 5. ENERGY & ENTROPY
# ============================================================================

def edge_energy(u, v, entities):
    eu, ev = entities.get(u,{}), entities.get(v,{})
    energy = 0.0
    fo_u, fo_v = eu.get('frame_order'), ev.get('frame_order')
    if fo_u is not None and fo_v is not None:
        if fo_v < fo_u:   energy += 3.0
        elif fo_v > fo_u: energy -= 0.1
    o_u, o_v = eu.get('order'), ev.get('order')
    if o_u is not None and o_v is not None and o_v < o_u:
        energy += 2.0
    if eu.get('is_dual') or ev.get('is_dual'):
        energy -= 0.3
    return max(0.0, energy)

def path_energy(path, entities):
    return sum(edge_energy(path[i], path[i+1], entities)
               for i in range(len(path)-1))

def boltzmann_entropy(paths, entities, beta):
    if not paths: return 0.0
    energies = np.array([path_energy(p, entities) for p in paths])
    log_w = -beta * energies
    log_w -= np.max(log_w)
    w = np.exp(log_w); Z = w.sum()
    probs = w / Z
    return float(-np.sum(probs * np.log(probs + 1e-15)))

# ============================================================================
# 6. NULL MODEL: permute semantics
# ============================================================================

def permute_semantics(entities, nodes_in_dag):
    """Permute frame_order and order among DAG nodes, keeping topology fixed."""
    nodes = list(nodes_in_dag)
    fo_nodes  = [n for n in nodes if entities.get(n,{}).get('frame_order') is not None]
    fo_values = [entities[n]['frame_order'] for n in fo_nodes]
    o_nodes   = [n for n in nodes if entities.get(n,{}).get('order') is not None]
    o_values  = [entities[n]['order'] for n in o_nodes]

    fo_shuffled = fo_values.copy(); random.shuffle(fo_shuffled)
    o_shuffled  = o_values.copy();  random.shuffle(o_shuffled)

    sem = {n: dict(entities.get(n, {})) for n in nodes}
    for n in sem:
        sem[n]['frame_order'] = None
        sem[n]['order']       = None
    for n, v in zip(fo_nodes, fo_shuffled):
        sem[n]['frame_order'] = v
    for n, v in zip(o_nodes, o_shuffled):
        sem[n]['order'] = v
    return sem

# ============================================================================
# 7. MAIN
# ============================================================================

def main():
    print("Loading TTL and building DAG...")
    g, entities = load_ttl(TTL_PATH)
    G, _ = build_full_dag(g, entities)
    nodes_in_dag = set(G.nodes())

    print("Enumerating paths...")
    all_paths = enumerate_paths(G, max_length=MAX_LENGTH)
    constraints = make_constraints(entities)
    admissible = [p for p in all_paths if is_admissible(p, entities, constraints)]
    print(f"  |ΩDAG|={len(all_paths)}, |Ωsem|={len(admissible)}")

    # Empirical entropy curves
    betas = np.linspace(0, 10, 1000)
    print("Computing empirical entropy curves...")
    H_dag = np.array([boltzmann_entropy(all_paths, entities, b) for b in betas])
    H_sem = np.array([boltzmann_entropy(admissible, entities, b) for b in betas])

    # Null entropy curves
    print(f"Computing null entropy curves (N={N_PERM})...")
    null_curves = []
    for i in range(N_PERM):
        perm = permute_semantics(entities, nodes_in_dag)
        curve = np.array([boltzmann_entropy(all_paths, perm, b) for b in betas])
        null_curves.append(curve)
        if (i+1) % 50 == 0:
            print(f"  {i+1}/{N_PERM}")

    null_mean = np.mean(null_curves, axis=0)
    null_std  = np.std(null_curves,  axis=0)

    # ── Figure ────────────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(6, 4))

    ax.plot(betas, H_dag, '-', color=BLUE, lw=2,
            label=r'$H_\beta(\Omega_{\mathrm{DAG}})$')
    ax.plot(betas, H_sem, '-', color=CORAL, lw=2,
            label=r'$H_\beta(\Omega_{\mathrm{sem}})$')
    ax.plot(betas, null_mean, '--', color=GRAY, lw=1.5,
            label=r'Null mean $\pm$ 1 s.d.')
    ax.fill_between(betas,
                    null_mean - null_std,
                    null_mean + null_std,
                    color=GRAY, alpha=0.18)
    ax.fill_between(betas, H_sem, H_dag, alpha=0.10, color=BLUE,
                    label=r'$\Delta H_\beta$')
    ax.axvline(BETA_STAR, color=GREEN, ls='--', lw=1.4,
               label=rf'$\beta^*={BETA_STAR}$')

    ax.set_xlabel(r'Inverse temperature $\beta$')
    ax.set_ylabel(r'$H_\beta$')
    ax.legend(fontsize=8.5, loc='upper right')
    ax.grid(alpha=0.25, linestyle='--')
    fig.tight_layout()
    fig.savefig('figB_fine_entropy_null.pdf', bbox_inches='tight')
    fig.savefig('figB_fine_entropy_null.png', bbox_inches='tight')
    plt.close()
    print("Saved: figB_fine_entropy_null.pdf / .png")

    # Summary
    print(f"\n=== NULL BASELINE SUMMARY ===")
    print(f"  Null H_β=0 mean ± std : {null_mean[0]:.4f} ± {null_std[0]:.4f}")
    print(f"  Empirical H_β=0 (DAG) : {H_dag[0]:.4f}")
    print(f"  Empirical H_β=0 (sem) : {H_sem[0]:.4f}")


if __name__ == "__main__":
    main()