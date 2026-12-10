"""
loader.py — Load and parse Qoyllurity.ttl into structured entity dicts.
"""
from __future__ import annotations
from pathlib import Path
from collections import defaultdict
import rdflib
from rdflib.namespace import RDF, RDFS, OWL


def local_name(x: object) -> str:
    s = str(x)
    return s.split("#")[-1] if "#" in s else s.split("/")[-1]


def safe_int(x: object) -> int | None:
    try:
        return int(str(x))
    except Exception:
        return None


FRAME_IDS = {
    "Dia1_SabadoPreparacion",
    "Dia2_DomingoPartida",
    "Dia3_LunesAscenso",
    "NocheLunesMartes_Glaciar",
    "Dia4_MartesDescensoYLomada",
    "NocheMartesMiercoles_Lomada",
    "Dia5_MiercolesAlba",
}

IGNORE_PROPS = {"label", "comment", "type", "tieneOrden", "tieneOrdenEvento",
                "tieneFecha", "latitud", "longitud", "altitudMsnm",
                "tieneDuracionHoras"}


def load_ttl(ttl_path: str | Path) -> tuple[rdflib.Graph, dict]:
    """
    Parse TTL and return (rdflib_graph, entities_dict).

    entities_dict: {eid: {
        'types': set,
        'labels': list[str],
        'order': int|None,          # tieneOrdenEvento  (q)
        'frame_order': int|None,    # tieneOrden        (f)
        'frame': str|None,          # assigned frame id
        'is_event': bool,
        'is_place': bool,
        'is_dual': bool,
        'is_frame': bool,
        'relaciones': defaultdict(list),
    }}
    """
    g = rdflib.Graph()
    g.parse(str(ttl_path), format="turtle")

    entities: dict = {}

    def _ensure(eid: str) -> dict:
        if eid not in entities:
            entities[eid] = {
                "types": set(), "labels": [],
                "order": None, "frame_order": None, "frame": None,
                "relaciones": defaultdict(list),
            }
        return entities[eid]

    for s, p, o in g:
        sid = local_name(s)
        prop = local_name(p)
        _ensure(sid)

        if p == RDF.type or prop == "type":
            entities[sid]["types"].add(local_name(o))
        elif p == RDFS.label or prop == "label":
            entities[sid]["labels"].append(str(o).strip('"'))
        elif prop == "tieneOrdenEvento":
            v = safe_int(o)
            if v is not None:
                entities[sid]["order"] = v
        elif prop == "tieneOrden":
            v = safe_int(o)
            if v is not None:
                entities[sid]["frame_order"] = v
        elif prop not in IGNORE_PROPS and p not in {RDF.type, RDFS.label, OWL.sameAs}:
            if isinstance(o, rdflib.term.URIRef):
                entities[sid]["relaciones"][prop].append(local_name(o))
            # skip literal values for non-numeric props

    # Assign frame membership via defineMarcoTemporal
    for s, p, o in g:
        if local_name(p) == "defineMarcoTemporal":
            frame = local_name(s)
            event = local_name(o)
            _ensure(event)
            # allow multiple frames but log last
            entities[event]["frame"] = frame

    # Derived boolean flags
    for eid, ent in entities.items():
        ent["is_event"] = "EventoRitual" in ent["types"]
        ent["is_place"] = any(t in ent["types"] for t in
                              ("Lugar", "LugarSagrado", "Apu"))
        ent["is_dual"] = ent["is_event"] and ent["is_place"]
        ent["is_frame"] = eid in FRAME_IDS

    return g, entities


def triple_count(g: rdflib.Graph) -> int:
    return len(g)
