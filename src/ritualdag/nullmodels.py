"""
nullmodels.py — Null model implementations.
"""
from __future__ import annotations
import random
import numpy as np


def permute_attributes_global(entities: dict, nodes: list, seed: int | None = None) -> dict:
    """
    Null A: permute frame_order and order globally among DAG nodes.
    Returns a NEW entities dict (shallow copy of each node, permuted attributes).
    """
    rng = random.Random(seed)
    nodes = sorted(nodes)  # deterministic given seed, independent of PYTHONHASHSEED
    fo_nodes = [n for n in nodes if entities.get(n, {}).get("frame_order") is not None]
    o_nodes = [n for n in nodes if entities.get(n, {}).get("order") is not None]

    fo_vals = [entities[n]["frame_order"] for n in fo_nodes]
    o_vals = [entities[n]["order"] for n in o_nodes]

    fo_shuffled = fo_vals[:]
    rng.shuffle(fo_shuffled)
    o_shuffled = o_vals[:]
    rng.shuffle(o_shuffled)

    perm = {n: dict(entities.get(n, {})) for n in nodes}
    for n in perm:
        perm[n]["frame_order"] = None
        perm[n]["order"] = None
    for n, v in zip(fo_nodes, fo_shuffled):
        perm[n]["frame_order"] = v
    for n, v in zip(o_nodes, o_shuffled):
        perm[n]["order"] = v
    return perm


def permute_order_within_frames(entities: dict, nodes: list,
                                frame_events: dict,
                                seed: int | None = None) -> dict:
    """
    Null B: permute order index within each frame, keeping frame assignments fixed.
    """
    rng = random.Random(seed)
    perm = {n: dict(entities.get(n, {})) for n in nodes}

    for frame in sorted(frame_events):  # deterministic frame order
        evs = frame_events[frame]
        # only events that carry an order value take part in the shuffle,
        # so values and events stay aligned
        event_ids = sorted(e for _, e in evs
                           if e in perm and entities.get(e, {}).get("order") is not None)
        orders = [entities[e]["order"] for e in event_ids]
        if not orders:
            continue
        shuffled = orders[:]
        rng.shuffle(shuffled)
        for eid, v in zip(event_ids, shuffled):
            perm[eid]["order"] = v
    return perm


def run_null_model(
    all_paths: list,
    entities: dict,
    nodes: list,
    n_perm: int,
    constraint_fn,
    energy_fn,
    betas: np.ndarray,
    permute_fn,
    seed_base: int = 42,
) -> dict:
    """
    Generic null model runner.

    Returns:
        R_null: array of shape (n_perm,)
        H_null: array of shape (n_perm, len(betas))
    """
    R_null = np.zeros(n_perm)
    H_null = np.zeros((n_perm, len(betas)))

    for i in range(n_perm):
        perm = permute_fn(entities, nodes, seed=seed_base + i)
        adm = [p for p in all_paths if constraint_fn(p, perm)]
        R_null[i] = len(adm) / len(all_paths) if all_paths else 0.0
        for j, beta in enumerate(betas):
            if adm:
                from .energy import boltzmann_entropy
                H_null[i, j] = boltzmann_entropy(all_paths, perm, beta)
            else:
                H_null[i, j] = 0.0

    return {"R_null": R_null, "H_null": H_null}
