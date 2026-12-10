"""
energy.py — Energy model and Boltzmann ensemble.
"""
from __future__ import annotations
import numpy as np
from scipy.special import logsumexp


# Default parameters (from published article)
DEFAULT_PARAMS = {
    "lambda_q": 2.0,    # phase-reset penalty
    "lambda_f": 3.0,    # frame-reversal penalty
    "frame_forward_bonus": 0.1,  # bonus for f advancing
    "dual_bonus": 0.3,  # bonus for dual nodes
    # type-transition matrix: (from_type, to_type) -> cost
    # types: event, place, dual, frame, other
}

TYPE_COST = {
    ("event", "event"):  0.0,
    ("event", "place"):  0.5,
    ("event", "dual"):   0.0,
    ("event", "frame"):  0.0,
    ("place", "event"):  0.5,
    ("place", "place"):  2.0,
    ("place", "dual"):   0.5,
    ("place", "frame"):  0.0,
    ("dual",  "event"):  0.0,
    ("dual",  "place"):  0.5,
    ("dual",  "dual"):   0.0,
    ("dual",  "frame"):  0.0,
    ("frame", "event"):  0.0,
    ("frame", "place"):  0.5,
    ("frame", "dual"):   0.0,
    ("frame", "frame"):  0.0,
}


def node_type_key(ent: dict) -> str:
    if ent.get("is_dual"):
        return "dual"
    if ent.get("is_event"):
        return "event"
    if ent.get("is_place"):
        return "place"
    if ent.get("is_frame"):
        return "frame"
    return "other"


def edge_energy(u: str, v: str, entities: dict, params: dict | None = None) -> float:
    """Compute edge energy with four components, clamped at 0."""
    p = params or DEFAULT_PARAMS
    eu = entities.get(u, {})
    ev = entities.get(v, {})

    energy = 0.0

    # Type-transition cost
    tu = node_type_key(eu)
    tv = node_type_key(ev)
    energy += TYPE_COST.get((tu, tv), 1.0)

    # Frame component
    fo_u = eu.get("frame_order")
    fo_v = ev.get("frame_order")
    if fo_u is not None and fo_v is not None:
        if fo_v < fo_u:
            energy += p["lambda_f"]
        elif fo_v > fo_u:
            energy -= p["frame_forward_bonus"]

    # Phase-reset component
    o_u = eu.get("order")
    o_v = ev.get("order")
    if o_u is not None and o_v is not None and o_v < o_u:
        energy += p["lambda_q"]

    # Dual-node bonus
    if eu.get("is_dual") or ev.get("is_dual"):
        energy -= p["dual_bonus"]

    return max(0.0, energy)


def path_energy(path: list, entities: dict, params: dict | None = None,
                return_components: bool = False):
    """
    Total path energy. With return_components=True, returns (total, components_dict).
    """
    p = params or DEFAULT_PARAMS
    e_type = e_frame = e_order = e_dual = 0.0
    for i in range(len(path) - 1):
        u, v = path[i], path[i + 1]
        eu = entities.get(u, {})
        ev = entities.get(v, {})
        tu = node_type_key(eu)
        tv = node_type_key(ev)
        tc = TYPE_COST.get((tu, tv), 1.0)
        fo_u = eu.get("frame_order")
        fo_v = ev.get("frame_order")
        fc = 0.0
        if fo_u is not None and fo_v is not None:
            if fo_v < fo_u:
                fc = p["lambda_f"]
            elif fo_v > fo_u:
                fc = -p["frame_forward_bonus"]
        o_u = eu.get("order")
        o_v = ev.get("order")
        qc = p["lambda_q"] if (o_u is not None and o_v is not None and o_v < o_u) else 0.0
        dc = -p["dual_bonus"] if (eu.get("is_dual") or ev.get("is_dual")) else 0.0
        raw = tc + fc + qc + dc
        edge_e = max(0.0, raw)
        # Clamp proportionally to avoid negative total
        if raw < 0:
            e_dual += raw  # absorb discount into dual component
        else:
            e_type += max(0.0, tc)
            e_frame += max(0.0, fc)
            e_order += qc
            e_dual += dc
    total = e_type + e_frame + e_order + e_dual
    # Recalculate simply for correctness
    total = sum(edge_energy(path[i], path[i + 1], entities, params)
                for i in range(len(path) - 1))
    if return_components:
        return total, {"type": e_type, "frame": e_frame, "order": e_order, "dual": e_dual}
    return total


def count_phase_resets(path: list, entities: dict) -> int:
    n = 0
    for i in range(len(path) - 1):
        o_u = entities.get(path[i], {}).get("order")
        o_v = entities.get(path[i + 1], {}).get("order")
        if o_u is not None and o_v is not None and o_v < o_u:
            n += 1
    return n


# ─────────────────────────────────────────────────────────────────────────────
# Boltzmann ensemble
# ─────────────────────────────────────────────────────────────────────────────

def boltzmann_entropy(paths: list, entities: dict, beta: float,
                      params: dict | None = None) -> float:
    if not paths:
        return 0.0
    energies = np.array([path_energy(p, entities, params) for p in paths])
    log_w = -beta * energies
    log_w -= np.max(log_w)
    w = np.exp(log_w)
    Z = w.sum()
    probs = w / Z
    return float(-np.sum(probs * np.log(probs + 1e-15)))


def thermodynamic_curves(paths: list, entities: dict,
                         betas: np.ndarray,
                         params: dict | None = None) -> dict:
    """
    Compute H_beta, C_beta, <E>_beta, Var(E)_beta for a path ensemble.
    Uses logsumexp for numerical stability.
    """
    energies = np.array([path_energy(p, entities, params) for p in paths])
    n = len(energies)
    if n == 0:
        z = np.zeros_like(betas)
        return {"H": z, "C": z, "E_mean": z, "E_var": z, "log_Z": z}

    H_arr, C_arr, E_arr, Evar_arr, logZ_arr = [], [], [], [], []

    for beta in betas:
        log_w = -beta * energies
        log_Z = logsumexp(log_w)
        log_probs = log_w - log_Z
        probs = np.exp(log_probs)

        H = float(-np.sum(probs * log_probs))
        E_mean = float(np.sum(probs * energies))
        E_var = float(np.sum(probs * energies**2) - E_mean**2)
        C = beta**2 * E_var

        H_arr.append(H)
        C_arr.append(C)
        E_arr.append(E_mean)
        Evar_arr.append(E_var)
        logZ_arr.append(log_Z)

    H = np.array(H_arr)
    C = np.array(C_arr)
    idx_cv_peak = int(np.argmax(C))
    return {
        # canonical keys
        "H": H,
        "C": C,
        "E_mean": np.array(E_arr),
        "E_var": np.array(Evar_arr),
        "log_Z": np.array(logZ_arr),
        # aliases used by analysis scripts
        "entropy": H,
        "heat_capacity": C,
        "mean_energy": np.array(E_arr),
        "log_partition": np.array(logZ_arr),
        "beta_star_cv": float(betas[idx_cv_peak]),
    }
