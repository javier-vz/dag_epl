#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dag_figures.py
==============
Runs the full path-space analysis on Qoyllurity.ttl
and saves 4 independent publication-quality figures.

Usage:
    python dag_figures.py

Requires:
    pip install rdflib networkx numpy matplotlib
"""

import numpy as np
import networkx as nx
import matplotlib.pyplot as plt
import matplotlib as mpl
from rdflib import Graph, Namespace
from rdflib.namespace import RDF, OWL
from collections import defaultdict
import random
import math

# ── Plotting style ────────────────────────────────────────────────────────
mpl.rcParams.update({
    'font.family': 'serif',
    'font.size': 11,
    'axes.labelsize': 12,
    'axes.titlesize': 12,
    'legend.fontsize': 10,
    'xtick.labelsize': 10,
    'ytick.labelsize': 10,
    'axes.spines.top': False,
    'axes.spines.right': False,
    'figure.dpi': 150,
})

BLUE   = '#2563a8'
CORAL  = '#e05c3a'
GREEN  = '#1a7a3f'
PURPLE = '#6b3fa0'

TTL_PATH = "Qoyllurity.ttl"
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
        if prop == 'label':
            ent['labels'].append(str(o))
        elif prop == 'type':
            ent['types'].add(oid)
        elif prop == 'tieneOrdenEvento':
            try: ent['order'] = int(str(o))
            except: pass
        elif prop == 'tieneOrden':
            try: ent['frame_order'] = int(str(o))
            except: pass
        else:
            ent['relaciones'][prop].append(oid)
    for eid, ent in entities.items():
        ent['is_event'] = 'EventoRitual' in ent['types']
        ent['is_place'] = any(t in ent['types'] for t in ['Lugar','LugarSagrado','Apu'])
        ent['is_dual']  = ent['is_event'] and ent['is_place']
        ent['is_frame'] = eid in [
            'Dia1_SabadoPreparacion','Dia2_DomingoPartida',
            'Dia3_LunesAscenso','NocheLunesMartes_Glaciar',
            'Dia4_MartesDescensoYLomada','NocheMartesMiercoles_Lomada',
            'Dia5_MiercolesAlba'
        ]
    return g, entities


# ============================================================================
# 2. BUILD DAG
# ============================================================================

def build_full_dag(g, entities):
    relevant = {eid for eid, ent in entities.items()
                if ent['is_event'] or ent['is_frame']}
    G = nx.DiGraph()
    for eid in relevant:
        G.add_node(eid, **{k: v for k, v in entities[eid].items()
                           if k not in ['relaciones','types']})

    # (a) explicit antesDe
    for s, p, o in g:
        prop = str(p).split('#')[-1] if '#' in str(p) else str(p)
        if prop == 'antesDe':
            u = str(s).split('#')[-1]; v = str(o).split('#')[-1]
            if u in relevant and v in relevant:
                G.add_edge(u, v, rel='antesDe', weight=1.0)

    # (b) intra-frame ordering
    frame_events = defaultdict(list)
    for s, p, o in g:
        prop = str(p).split('#')[-1] if '#' in str(p) else str(p)
        if prop == 'defineMarcoTemporal':
            frame = str(s).split('#')[-1]
            event = str(o).split('#')[-1]
            order = entities.get(event, {}).get('order', 999)
            frame_events[frame].append((order, event))
    for frame, evs in frame_events.items():
        evs_sorted = sorted(evs, key=lambda x: x[0])
        for i in range(len(evs_sorted) - 1):
            u, v = evs_sorted[i][1], evs_sorted[i+1][1]
            if u in G and v in G and not G.has_edge(u, v):
                G.add_edge(u, v, rel='intra_frame_order', weight=1.0)

    # (c) inter-frame ordering
    frames_ordered = sorted(
        [(ent['frame_order'], eid) for eid, ent in entities.items()
         if ent.get('frame_order') is not None and eid in relevant],
        key=lambda x: x[0])
    for i in range(len(frames_ordered) - 1):
        u, v = frames_ordered[i][1], frames_ordered[i+1][1]
        if u in G and v in G and not G.has_edge(u, v):
            G.add_edge(u, v, rel='inter_frame_order', weight=1.0)

    # (d) last event of frame N -> first event of frame N+1
    for i in range(len(frames_ordered) - 1):
        fu, fv = frames_ordered[i][1], frames_ordered[i+1][1]
        evs_u = sorted(frame_events.get(fu, []), key=lambda x: x[0])
        evs_v = sorted(frame_events.get(fv, []), key=lambda x: x[0])
        if evs_u and evs_v:
            last_u, first_v = evs_u[-1][1], evs_v[0][1]
            if last_u in G and first_v in G and not G.has_edge(last_u, first_v):
                G.add_edge(last_u, first_v, rel='cross_frame', weight=1.0)

    # remove cycles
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
        if len(path) > 1:
            paths.append(list(path))
        if len(path) - 1 >= max_length:
            return
        for nb in G.successors(node):
            if nb not in path:
                path.append(nb)
                dfs(nb, path)
                path.pop()
    for src in sources:
        dfs(src, [src])
    return paths

def count_by_length(paths):
    d = defaultdict(int)
    for p in paths:
        d[len(p)-1] += 1
    return d


# ============================================================================
# 4. SEMANTIC CONSTRAINTS
# ============================================================================

def make_constraints(entities):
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
    return [C1, C2]

def is_admissible(path, entities, constraints):
    return all(C(path, entities) for C in constraints)


# ============================================================================
# 5. ENERGY & BOLTZMANN
# ============================================================================

def edge_energy(u, v, entities):
    eu, ev = entities.get(u,{}), entities.get(v,{})
    energy = 0.0
    fo_u, fo_v = eu.get('frame_order'), ev.get('frame_order')
    if fo_u is not None and fo_v is not None:
        if fo_v < fo_u: energy += 3.0
        elif fo_v > fo_u: energy -= 0.1
    o_u, o_v = eu.get('order'), ev.get('order')
    if o_u is not None and o_v is not None and o_v < o_u:
        energy += 2.0
    if eu.get('is_dual') or ev.get('is_dual'):
        energy -= 0.3
    return max(0.0, energy)

def path_energy(path, entities):
    return sum(edge_energy(path[i], path[i+1], entities) for i in range(len(path)-1))

def boltzmann_entropy(paths, entities, beta):
    if not paths: return 0.0
    energies = np.array([path_energy(p, entities) for p in paths])
    log_w = -beta * energies
    log_w -= np.max(log_w)
    w = np.exp(log_w); Z = w.sum()
    probs = w / Z
    return float(-np.sum(probs * np.log(probs + 1e-15)))

def weighted_random_walk(G, entities, beta, n_steps=30):
    sources = [n for n in G.nodes() if G.in_degree(n) == 0] or list(G.nodes())
    current = random.choice(sources)
    path = [current]
    for _ in range(n_steps):
        succs = list(G.successors(current))
        if not succs: break
        w = np.array([math.exp(-beta * edge_energy(current, s, entities)) for s in succs])
        w /= w.sum()
        current = np.random.choice(succs, p=w)
        path.append(current)
    return path


# ============================================================================
# 6. MAIN + FIGURES
# ============================================================================

def main():
    print("Loading TTL...")
    g, entities = load_ttl(TTL_PATH)

    print("Building DAG...")
    G, frame_events = build_full_dag(g, entities)
    print(f"  |V|={G.number_of_nodes()}, |E|={G.number_of_edges()}, DAG={nx.is_directed_acyclic_graph(G)}")

    print("Enumerating paths...")
    all_paths = enumerate_paths(G, max_length=15)
    length_dist = count_by_length(all_paths)

    print("Applying constraints...")
    constraints = make_constraints(entities)
    admissible  = [p for p in all_paths if is_admissible(p, entities, constraints)]
    adm_by_length = count_by_length(admissible)
    R_global = len(admissible) / len(all_paths) if all_paths else 0.0
    print(f"  |ΩDAG|={len(all_paths)}, |Ωsem|={len(admissible)}, R={R_global:.4f}")

    ls = sorted(length_dist.keys())
    R_by_length = {l: adm_by_length.get(l,0)/length_dist[l]
                   for l in ls if length_dist[l] > 0}

    print("Computing entropy...")
    betas = [0.0, 0.5, 1.0, 2.0, 5.0, 10.0]
    H_dag = [boltzmann_entropy(all_paths, entities, b) for b in betas]
    H_sem = [boltzmann_entropy(admissible, entities, b) for b in betas]
    for b, hd, hs in zip(betas, H_dag, H_sem):
        print(f"  β={b:.1f}: H_DAG={hd:.4f}  H_sem={hs:.4f}  ΔH={hd-hs:.4f}")

    print("Sampling random walks...")
    beta_s = 2.0
    N = 2000
    sampled_lens = [len(weighted_random_walk(G, entities, beta_s)) - 1
                    for _ in range(N)]

    # ── Figure 1: Path length distribution ──────────────────────────────
    dag_c = [length_dist[l] for l in ls]
    sem_c = [adm_by_length.get(l, 0) for l in ls]
    x = np.arange(len(ls)); w = 0.38

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(x - w/2, dag_c, w,
           label=r'$|\Omega_{\mathrm{DAG}}^{(\ell)}|$', color=BLUE, alpha=0.85)
    ax.bar(x + w/2, sem_c, w,
           label=r'$|\Omega_{\mathrm{sem}}^{(\ell)}|$', color=CORAL, alpha=0.85)
    ax.set_xticks(x)
    ax.set_xticklabels([str(l) for l in ls], fontsize=9)
    ax.set_xlabel(r'Path length $\ell$')
    ax.set_ylabel('Number of paths')
    ax.legend()
    ax.grid(axis='y', alpha=0.25, linestyle='--')
    fig.tight_layout()
    fig.savefig('fig1_path_length_distribution.pdf', bbox_inches='tight')
    fig.savefig('fig1_path_length_distribution.png', bbox_inches='tight')
    plt.close()
    print("Saved fig1")

    # ── Figure 2: Length-resolved contraction Rℓ ────────────────────────
    ls2  = sorted(R_by_length.keys())
    Rls  = [R_by_length[l] for l in ls2]

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(ls2, Rls, 'o-', color=GREEN, lw=2, ms=6, zorder=3)
    ax.fill_between(ls2, Rls, alpha=0.12, color=GREEN)
    ax.axhline(R_global, color='gray', ls='--', lw=1.2, alpha=0.8,
               label=f'Global $R={R_global:.3f}$')
    ax.set_xlabel(r'Path length $\ell$')
    ax.set_ylabel(r'$R_\ell$')
    ax.set_ylim(-0.05, 1.08)
    ax.legend()
    ax.grid(alpha=0.25, linestyle='--')
    fig.tight_layout()
    fig.savefig('fig2_contraction_ratio.pdf', bbox_inches='tight')
    fig.savefig('fig2_contraction_ratio.png', bbox_inches='tight')
    plt.close()
    print("Saved fig2")

    # ── Figure 3: Entropy vs beta ────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(betas, H_dag, 's-', color=BLUE, lw=2, ms=7,
            label=r'$H_\beta(\Omega_{\mathrm{DAG}})$')
    ax.plot(betas, H_sem, 'o-', color=CORAL, lw=2, ms=7,
            label=r'$H_\beta(\Omega_{\mathrm{sem}})$')
    ax.fill_between(betas, H_sem, H_dag, alpha=0.10, color=BLUE,
                    label=r'$\Delta H_\beta$')
    ax.set_xlabel(r'Inverse temperature $\beta$')
    ax.set_ylabel(r'$H_\beta$')
    ax.legend()
    ax.grid(alpha=0.25, linestyle='--')
    fig.tight_layout()
    fig.savefig('fig3_entropy_beta.pdf', bbox_inches='tight')
    fig.savefig('fig3_entropy_beta.png', bbox_inches='tight')
    plt.close()
    print("Saved fig3")

    # ── Figure 4: Sampled path lengths ──────────────────────────────────
    fig, ax = plt.subplots(figsize=(6, 4))
    max_l = max(sampled_lens) if sampled_lens else 1
    ax.hist(sampled_lens, bins=range(0, max_l + 2),
            color=PURPLE, alpha=0.85, edgecolor='white', density=True)
    ax.set_xlabel('Sampled path length')
    ax.set_ylabel('Probability')
    ax.set_title(rf'$\beta = {beta_s},\; N = {N}$', fontsize=11)
    ax.grid(axis='y', alpha=0.25, linestyle='--')
    fig.tight_layout()
    fig.savefig('fig4_sampled_lengths.pdf', bbox_inches='tight')
    fig.savefig('fig4_sampled_lengths.png', bbox_inches='tight')
    plt.close()
    print("Saved fig4")

    print("\nDone. All figures saved as PDF + PNG.")


if __name__ == "__main__":
    main()