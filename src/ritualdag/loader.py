"""
loader.py — Load and parse the article's 2025 TTL (qoyllurity_2025_article.ttl) into structured entity dicts.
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


# ─────────────────────────────────────────────────────────────────────────────
# Article TTL pinning
# The article's graph is the 2025 file with 746 triples / 74 named individuals.
# Hash is computed with CRLF→LF normalisation so it survives line-ending changes.
# ─────────────────────────────────────────────────────────────────────────────
ARTICLE_TTL_NAME = "qoyllurity_2025_article.ttl"
ARTICLE_TTL_SHA256_LF = "ae419bca13cc7dd3311b4dea65df678616350f097660f580b16e55bbde905db1"
ARTICLE_TTL_TRIPLES = 746
REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TTL = REPO_ROOT / "data" / "raw" / ARTICLE_TTL_NAME


def normalized_sha256(path: str | Path) -> str:
    import hashlib
    data = Path(path).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def verify_article_ttl(path: str | Path) -> None:
    """Raise if `path` is not the TTL used in the article."""
    h = normalized_sha256(path)
    if h != ARTICLE_TTL_SHA256_LF:
        raise ValueError(
            f"{path} is not the article's 2025 TTL "
            f"(sha256={h[:12]}…, expected {ARTICLE_TTL_SHA256_LF[:12]}…). "
            "The reanalysis must run on the original graph only."
        )


def load_ttl(ttl_path: str | Path = DEFAULT_TTL,
             require_article_version: bool = True) -> tuple[rdflib.Graph, dict]:
    """
    Parse TTL and return (rdflib_graph, entities_dict).
    By default refuses any file other than the article's 2025 TTL.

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
    if require_article_version:
        verify_article_ttl(ttl_path)
    g = rdflib.Graph()
    g.parse(str(ttl_path), format="turtle")
    if require_article_version and len(g) != ARTICLE_TTL_TRIPLES:
        raise ValueError(f"Expected {ARTICLE_TTL_TRIPLES} triples, parsed {len(g)}")

    entities: dict = {}

    def _ensure(eid: str) -> dict:
        if eid not in entities:
            entities[eid] = {
                "types": set(), "labels": [],
                "order": None, "frame_order": None, "frame": None,
                "relaciones": defaultdict(list),
            }
        return entities[eid]

    # Sorted iteration: rdflib's triple order depends on PYTHONHASHSEED.
    triples = sorted(g, key=lambda t: (str(t[0]), str(t[1]), str(t[2])))

    for s, p, o in triples:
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

    # Frame membership via defineMarcoTemporal. An event can belong to more
    # than one frame (Lomada_2025 is in frames 5 and 6). All memberships are
    # kept in "frames"; "frame" is the earliest one (lowest tieneOrden), a
    # deterministic convention used only for reporting.
    for s, p, o in triples:
        if local_name(p) == "defineMarcoTemporal":
            _ensure(local_name(o)).setdefault("frames", []).append(local_name(s))
    for eid, ent in entities.items():
        fr = sorted(set(ent.get("frames", [])),
                    key=lambda f: (entities.get(f, {}).get("frame_order") or 10**6, f))
        ent["frames"] = fr
        ent["frame"] = fr[0] if fr else None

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
