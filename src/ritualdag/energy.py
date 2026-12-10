"""
energy.py — Energy model and Boltzmann ensemble.
"""
from __future__ import annotations
import numpy as np
from scipy.special import logsumexp


# Energy model ported verbatim from the script that produced the published
# thermodynamic results: legacy/dag_deep_analysis.py, lines 218-265
# (TRANSITION_COSTS and fine_edge_energy). Any change here is a change to the
# article's model and must be reported as such.
DEFAULT_PARAMS = {
    "lambda_q": 2.0,             # phase-reset penalty            (legacy e_order = 2.0)
    "lambda_f": 3.0,             # frame-reversal penalty         (legacy e_frame = 3.0)
    "frame_forward_bonus": 0.2,  # bonus when frame order advances (legacy -0.2)
    "dual_bonus": 0.5,           # bonus if either endpoint is dual (legacy -0.5)
}

# Asymmetric type-transition costs (legacy TRANSITION_COSTS). Pairs not listed
# cost 1.0, as in the legacy .get(..., 1.0).
TYPE_COST = {
    ("event", "event"): 0.0,
    ("event", "dual"):  0.0,
    ("event", "place"): 0.5,
    ("event", "frame"): 0.2,
    ("dual",  "event"): 0.0,
    ("dual",  "dual"):  0.1,
    ("dual",  "place"): 0.3,
    ("dual",  "frame"): 0.2,
    ("place", "event"): 0.4,
    ("place", "dual"):  0.2,
    ("place", "place"): 2.0,
    ("place", "frame"): 1.0,
    ("frame", "event"): 0.0,
    ("frame", "dual"):  0.0,
    ("frame", "place"): 0.8,
    ("frame", "frame"): 0.3,
    ("other", "other"): 1.0,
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


def edge_components(u: str, v: str, entities: dict,
                    params: dict | None = None) -> dict:
    """Unclamped energy components of one edge (legacy fine_edge_energy)."""
    p = params or DEFAULT_PARAMS
    eu = entities.get(u, {})
    ev = entities.get(v, {})
    c = {"type": TYPE_COST.get((node_type_key(eu), node_type_key(ev)), 1.0),
         "frame": 0.0, "order": 0.0, "dual": 0.0}
    fo_u, fo_v = eu.get("frame_order"), ev.get("frame_order")
    if fo_u is not None and fo_v is not None:
        if fo_v < fo_u:
            c["frame"] = p["lambda_f"]
        elif fo_v > fo_u:
            c["frame"] = -p["frame_forward_bonus"]
    o_u, o_v = eu.get("order"), ev.get("order")
    if o_u is not None and o_v is not None and o_v < o_u:
        c["order"] = p["lambda_q"]
    if eu.get("is_dual") or ev.get("is_dual"):
        c["dual"] = -p["dual_bonus"]
    return c


def edge_energy(u: str, v: str, entities: dict, params: dict | None = None) -> float:
    """Edge energy = max(0, type + frame + order + dual), as in the legacy code."""
    return max(0.0, sum(edge_components(u, v, entities, params).values()))


def path_energy(path: list, entities: dict, params: dict | None = None,
                return_components: bool = False):
    """
    Total path energy. With return_components=True returns (total, comps) where
    comps sums the unclamped components over edges plus a "clamp" term
    (>= 0) that restores the max(0, .) per edge, so sum(comps) == total.
    """
    comps = {"type": 0.0, "frame": 0.0, "order": 0.0, "dual": 0.0, "clamp": 0.0}
    total = 0.0
    for i in range(len(path) - 1):
        c = edge_components(path[i], path[i + 1], entities, params)
        raw = sum(c.values())
        e = max(0.0, raw)
        total += e
        for k, val in c.items():
            comps[k] += val
        comps["clamp"] += e - raw
    if return_components:
        return total, comps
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
