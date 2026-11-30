"""Source files of the standards under test: fetch, record provenance, read back.

    uv run airco-sources           # fetch everything and rewrite sources/sources.lock.json
    uv run airco-sources --check   # verify local files against the lock
    uv run airco-sources --only dsfl/   # fetch one group, keep the rest of the lock

Every source is a URL stored at a fixed path under sources/. A file from
GitHub is pinned to a commit in its URL. A source whose query is too long for
a GET is a POST, with a body built from a file fetched before it; the lock
then records the method and the sha256 of the body. A source that is too big
to keep is an Aggregate: its pages are fetched one by one, reduced to a small
JSON file, and the lock records method "GET, paged". A Reduced source is one
GET too big to keep, reduced to a small JSON file, and the lock records method
"GET, reduced". A Clipped source is one aggregate per CBS buurt, clipped to
its geometry, and the lock records method "POST per buurt, clipped". A Derived file is computed
from another source file, and the lock records method "derived". The lock records the sha256 and size
of each file, and Last-Modified and ETag when the server sends them. The MIM
XSD and the schemas it imports are stored under schemas/<host>/<path>, where
LocalSchemas finds them, so XML validation needs no network.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from functools import cache
from pathlib import Path
from typing import NamedTuple

from lxml import etree

from validators import area_sources

SOURCES_DIR = Path(__file__).resolve().parent.parent / "sources"
LOCK_FILE = SOURCES_DIR / "sources.lock.json"
MIM_XSD = "mim-1.1.1/MIMFORMAT_Mim_relatiesoort.xsd"
MIM_XSD_IMPORTS = ["MIMFORMAT_Mim.xsd", "MIMFORMAT_MimExt.xsd", "MIMFORMAT_MimRef.xsd", "xlink.xsd"]


def schema_path(schema_url: str) -> str:
    parts = urllib.parse.urlsplit(schema_url)
    return f"schemas/{parts.netloc}{parts.path}"


BAG_WFS = "https://service.pdok.nl/lv/bag/wfs/v2_0"
DSFL_SPORT_VBO = "dsfl/bag-amersfoort-sport-verblijfsobjecten.json"
DSFL_SPORT_PANDEN = "dsfl/bag-amersfoort-sport-panden.geojson"


def _bag_sport_amersfoort() -> str:
    """Verblijfsobjecten in gemeente Amersfoort (its woonplaatsen) whose gebruiksdoel includes sportfunctie, as GeoJSON in WGS84."""
    woonplaatsen = "".join(
        f"<PropertyIsEqualTo><ValueReference>woonplaats</ValueReference><Literal>{w}</Literal></PropertyIsEqualTo>"
        for w in ("Amersfoort", "Hoogland", "Hooglanderveen")
    )
    fes = (
        '<Filter xmlns="http://www.opengis.net/fes/2.0"><And>'
        '<PropertyIsLike wildCard="*" singleChar="." escapeChar="!"><ValueReference>gebruiksdoel</ValueReference><Literal>*sportfunctie*</Literal></PropertyIsLike>'
        f"<Or>{woonplaatsen}</Or></And></Filter>"
    )
    query = {"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": "bag:verblijfsobject",
             "outputFormat": "application/json", "srsName": "EPSG:4326", "count": "1000", "FILTER": fes}  # fmt: skip
    return f"{BAG_WFS}?{urllib.parse.urlencode(query)}"


class Post(NamedTuple):
    url: str
    body: bytes
    content_type: str = "application/xml"


def _bag_panden_of_sport_amersfoort() -> Post:
    """The panden of the verblijfsobjecten in DSFL_SPORT_VBO, as GeoJSON in WGS84. 112 ids are too long for a GET."""
    vbo = json.loads(path(DSFL_SPORT_VBO).read_text(encoding="utf-8"))
    ids = sorted({f["properties"]["pandidentificatie"] for f in vbo["features"]})
    clauses = "".join(
        f"<fes:PropertyIsEqualTo><fes:ValueReference>identificatie</fes:ValueReference><fes:Literal>{i}</fes:Literal></fes:PropertyIsEqualTo>" for i in ids
    )
    body = (
        '<wfs:GetFeature xmlns:wfs="http://www.opengis.net/wfs/2.0" xmlns:fes="http://www.opengis.net/fes/2.0" service="WFS" version="2.0.0" '
        'outputFormat="application/json" count="1000"><wfs:Query typeNames="bag:pand" srsName="EPSG:4326">'
        f"<fes:Filter><fes:Or>{clauses}</fes:Or></fes:Filter></wfs:Query></wfs:GetFeature>"
    )
    return Post(BAG_WFS, body.encode("utf-8"))


BAG_API = "https://bag.ldproxy.net/bag"
PAGE_SIZE = 5000
RETRIES = 4
RETRY_WAIT = 10
PAGE_PAUSE = 1
DSFL_DECADES = "dsfl/bag-amersfoort-bouwjaar-per-decade.json"
DSFL_BOUW_GESTART = "dsfl/bag-amersfoort-bouw-gestart.json"
DSFL_GESLOOPT = "dsfl/bag-amersfoort-gesloopt.geojson"
DSFL_VOOR_1800_PANDEN = "dsfl/bag-amersfoort-voor-1800-panden.geojson"
DSFL_VOOR_1800_WONINGEN = "dsfl/bag-amersfoort-voor-1800-woningen.json"
# CBS gemeentecode of Amersfoort; the BAG 2.0 Extract at bag.ldproxy.net carries it on every object.
AMERSFOORT = "0307"
# The statuses of a pand that exists; the stored query verblijfsobjecten-in-panden uses the first four by default.
PAND_EXISTS = ("Pand in gebruik", "Pand in gebruik (niet ingemeten)", "Verbouwing pand", "Sloopvergunning verleend", "Pand buiten gebruik")
DEMOLISHED_SINCE = "2015-11-12"


class Aggregate(NamedTuple):
    """A GET that is paged with offset and then reduced to one small JSON object, so a source of 100,000 features is not vendored."""

    url: str
    reduce: Callable[[list[dict]], dict]


def _ldproxy(path: str, **params: str | int) -> str:
    """A URL of bag.ldproxy.net. A stored query rejects the parameter f. The comma in `properties` has to stay literal: %2C gives HTTP 400."""
    return f"{BAG_API}/{path}?" + urllib.parse.urlencode(params, safe=",")


def _pand_items(**params: str | int) -> str:
    return _ldproxy("collections/pand/items", f="json", limit=PAGE_SIZE, gemeentecode=AMERSFOORT, **params)


def _per_decade(features: list[dict]) -> dict:
    """Panden by status and decade of oorspronkelijkBouwjaar. 9999 means unknown and is counted as its own decade, 9990."""
    counts: dict[str, dict[int, int]] = {}
    for f in features:
        p = f["properties"]
        by_decade = counts.setdefault(p["status"], {})
        decade = p["oorspronkelijkBouwjaar"] // 10 * 10
        by_decade[decade] = by_decade.get(decade, 0) + 1
    return {"panden": len(features), "per_status": {s: {str(d): n for d, n in sorted(c.items())} for s, c in sorted(counts.items())}}


class Derived(NamedTuple):
    """A file computed from another source file, so an expected answer needs no live service: the lock records it with the path it comes from."""

    source: str
    build: Callable[[bytes], bytes]


BRO = "https://publiek.broservices.nl"
# Stadhuisplein 1, 3811LM Amersfoort: the centroid of adresseerbaarobject 0307010000408914 in the PDOK Locatieserver (centroide_ll).
STADHUISPLEIN_LAT, STADHUISPLEIN_LON = 52.15671963, 5.38416472
DSFL_GMW_SEARCH = "dsfl/bro-gmw-amersfoort-1km.xml"
DSFL_GMW_WELLS = "dsfl/bro-gmw-amersfoort-1km.geojson"
DSFL_GMW_OBJECT = "dsfl/bro-gmw000000009441.xml"
DSFL_GMW_RELATIONS = "dsfl/bro-gmw000000009441-relations.json"
DSFL_GLD_SERIES = "dsfl/bro-gld000000025798.csv"
BRO_NS = {"d": "http://www.broservices.nl/xsd/dsgmw/1.1", "brocom": "http://www.broservices.nl/xsd/brocommon/3.0", "gml": "http://www.opengis.net/gml/3.2"}


def _gmw_search() -> Post:
    """The GMW characteristics of every well within 1 km of Stadhuisplein 1. The body is JSON, unlike the XML of the BAG POST."""
    body = {
        "registrationPeriod": {"beginDate": "2000-01-01", "endDate": "2026-11-12"},
        "area": {"enclosingCircle": {"center": {"lat": STADHUISPLEIN_LAT, "lon": STADHUISPLEIN_LON}, "radius": 1}},
    }
    return Post(f"{BRO}/gm/gmw/v1/characteristics/searches", json.dumps(body, separators=(",", ":")).encode("utf-8"), "application/json")


def _wells_geojson(search: bytes) -> bytes:
    """One Point per GMW_C of the search, from its standardizedLocation (EPSG:4258, latitude first in gml:pos), with the broId as id and identificatie."""
    wells = []
    for c in etree.fromstring(search).iter("{http://www.broservices.nl/xsd/dsgmw/1.1}GMW_C"):
        bro_id = c.findtext("brocom:broId", namespaces=BRO_NS)
        lat, lon = (float(v) for v in c.findtext("brocom:standardizedLocation/gml:pos", namespaces=BRO_NS).split())
        wells.append({
            "type": "Feature",
            "id": bro_id,
            "properties": {"identificatie": bro_id, "wellCode": c.findtext("d:wellCode", namespaces=BRO_NS), "removed": c.findtext("d:removed", namespaces=BRO_NS)},
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
        })  # fmt: skip
    wells.sort(key=lambda f: f["id"])
    return (json.dumps({"type": "FeatureCollection", "features": wells}, indent=1) + "\n").encode("utf-8")


class Reduced(NamedTuple):
    """A GET too big to keep, reduced to one small JSON object; the lock records method "GET, reduced"."""

    url: str
    reduce: Callable[[bytes], dict]


DSFL_BUURTEN = "dsfl/cbs-buurten-amersfoort-2026.geojson"
DSFL_BUURTEN_WGS84 = "dsfl/cbs-buurten-amersfoort-2026-wgs84.geojson"
DSFL_BGT_CLIPPED = "dsfl/bgt-amersfoort-verhard-per-buurt-geknipt.json"
DSFL_GEOTOP_KLEI = "dsfl/geotop-amersfoort-klei-per-buurt.json"
LDPROXY = "https://bag.ldproxy.net"
# What dsfl-16 counts as paved: open and closed paving, not "half verhard" (compacted or loose material, such as track bed).
PAVED = ("gesloten verharding", "open verharding")
BGT_AGGREGATE = f"{LDPROXY}/bgt/processes/aggregate-features/execution"
# A rectangle in RD (EPSG:28992) around gemeente Amersfoort, on whole hectometres so it matches the GeoTOP grid.
AMERSFOORT_RD = (149400, 457700, 161700, 470200)
# GeoTOP v01r6s1 at DINO's OPeNDAP server. x and y label the lower left corner of each 100 m cell, from (13600, 338500); z runs from -50 m NAP in 313 steps of 0.5 m.
GEOTOP_OPENDAP = "https://www.dinodata.nl/opendap/GeoTOP/geotop.nc"


class Clipped(NamedTuple):
    """Per buurt of the file `buurten` (WGS84), the number and area of current BGT objects at ground level, clipped to the buurt:
    only the part inside it counts, as the aggregate's clip does. At ground level the clipped surfaces of all collections add
    up to the area of the buurt. A buurt the server fails on is kept under "failed" with its error."""

    buurten: str
    sources: dict[str, dict]


def _get_clipped(clipped: Clipped) -> bytes:
    def one(feature: dict, source: dict) -> dict:
        inputs = {"source": source, "clip": {"geometry": feature["geometry"]}, "aggregates": ["count", {"function": "sum", "property": "$area"}]}
        body = json.dumps({"inputs": inputs}, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        try:
            total = json.loads(_get(BGT_AGGREGATE, body, "application/json")[0])["total"]
        except urllib.error.HTTPError as error:
            return {"error": f"HTTP {error.code}: {error.read().decode('utf-8', 'replace')[:300]}"}
        return {"count": total.get("count", 0), "area": round(total.get("sum($area)") or 0.0, 3)}

    features = json.loads(path(clipped.buurten).read_bytes())["features"]
    jobs = [(f["id"], name, f, source) for f in features for name, source in clipped.sources.items()]
    with ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(lambda job: one(job[2], job[3]), jobs))
    out: dict[str, dict] = {"buurten": {}, "failed": {}}
    for (code, name, _, _), answer in zip(jobs, answers):
        out["failed" if "error" in answer else "buurten"].setdefault(code, {})[name] = answer.get("error", answer)
    return (json.dumps(out, indent=1, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")


def _geotop_clay_url() -> str:
    x0, y0, x1, y1 = AMERSFOORT_RD
    xs, ys = f"{(x0 - 13600) // 100}:1:{(x1 - 13600) // 100 - 1}", f"{(y0 - 338500) // 100}:1:{(y1 - 338500) // 100 - 1}"
    return f"{GEOTOP_OPENDAP}.ascii?kans_2[{xs}][{ys}][0:1:312]"


# Beukenlaan 5, 3828BM Hoogland (gemeente Amersfoort): what is there, and the vergunningcheck of the DSO for a dormer and for felling a tree,
# with the answers the question gives, on the date it names. The DSO answers live, so a later fetch can differ when the rules change.
DSFL_BEUKENLAAN = "dsfl/bag-beukenlaan-5-hoogland.json"
DSFL_DSO_DAKKAPEL = "dsfl/dso-beukenlaan-5-dakkapel.json"
DSFL_DSO_KAPPEN = "dsfl/dso-beukenlaan-5-boom-kappen.json"
DSO_DATE = "27-11-2026"
DSO_DAKKAPEL_ANSWERS = {
    666057: True,  # Komt er dakbedekking rondom de dakkapel?
    666058: False,  # Komt de dakkapel uit boven de bestaande daknok?
    1467220: False,  # Monument of beschermd stadsgezicht?
    666060: False,  # Komt of ligt de dakkapel aan de voorkant van het gebouw?
    666061: False,  # Is het dakvlak gekeerd naar openbaar toegankelijk gebied?
    666065: True,  # Heeft de dakkapel een plat dak?
    666066: True,  # Is de dakkapel 1,75 meter of lager?
    666062: True,  # Afstand onderkant dakkapel tot dakvoet groter dan 0,5 m en kleiner dan 1 m?
    666064: True,  # Afstand bovenkant dakkapel tot daknok groter dan 0,5 m?
    666063: True,  # Afstand zijkant dakkapel tot grens van het dak groter dan 0,5 m?
}
DSO_KAPPEN_ANSWERS = {
    1064215: True,  # Staat de boom op het perceel bij een woning?
    1064222: True,  # Bent u eigenaar van het perceel?
    1064217: True,  # Staat de boom binnen het stedelijk gebied?
    1064218: False,  # Staat de boom in een beschermd natuurgebied?
    1064220: False,  # Kappen of snoeien in verband met dunning of onderhoud hakhout?
    1064221: True,  # Omtrek van de stam op 130 cm groter dan 35 cm?
    1064216: True,  # Gaat u de boom rooien?
    1154229: True,  # Staan alle bomen of andere beplanting op een erf of in een tuin? (provincie)
}


def _dakkapel_hier(activiteit: str, answers: dict[int, bool]) -> Callable[[], Post]:
    """The workflow dakkapel-hier of the DSO API at bag.ldproxy.net, executed synchronously with the answers of the question."""
    inputs = {
        "postcode": "3828BM",
        "huisnummer": "5",
        "activiteit": activiteit,
        "datum": DSO_DATE,
        "antwoorden": [{"id": i, "antwoord": "true" if a else "false"} for i, a in answers.items()],
    }
    body = json.dumps({"inputs": inputs}, separators=(",", ":")).encode("utf-8")
    return lambda: Post(f"{LDPROXY}/dso/processes/dakkapel-hier/execution?f=json", body, "application/json")


# Path under sources/ to a URL, an Aggregate, a Reduced, a Derived, or a function that gives the Post (URL, body, content type). Fetched in this order.
SOURCES: dict[str, str | Aggregate | Reduced | Derived | Callable[[], Post]] = {
    "imgeo-2.2/imgeo2.2-mim-logisch.xml": "https://raw.githubusercontent.com/Geonovum/IMGeo-dev/30d750029fc4b81998d30a95185f78ff2c314ced/mim/imgeo2.2-mim-logisch.xml",
    "imgeo-2.2/catalog-bgt.html": "https://docs.geostandaarden.nl/imgeo/catalogus/bgt/",
    "imgeo-2.2/catalog-imgeo.html": "https://docs.geostandaarden.nl/imgeo/catalogus/imgeo/",
    "imgeo-2.2/concept-register-imgeo.ttl": "https://definities.geostandaarden.nl/rest/v1/imgeo/data?format=text/turtle",
    MIM_XSD: "https://register.geostandaarden.nl/xmlschema/mim/1.1.1/MIMFORMAT_Mim_relatiesoort.xsd",
    **{schema_path(url): url for url in (f"https://register.geostandaarden.nl/xmlschema/mim/1.1.1/{name}" for name in MIM_XSD_IMPORTS)},
    DSFL_SPORT_VBO: _bag_sport_amersfoort(),
    DSFL_SPORT_PANDEN: _bag_panden_of_sport_amersfoort,
    DSFL_DECADES: Aggregate(_pand_items(properties="oorspronkelijkBouwjaar,status"), _per_decade),
    DSFL_BOUW_GESTART: _pand_items(status="Bouw gestart", properties="status,wijknaam,buurtnaam,beginGeldigheid"),
    DSFL_GESLOOPT: _pand_items(
        status="Pand gesloopt", filter=f"beginGeldigheid >= DATE('{DEMOLISHED_SINCE}')", properties="geometrie,status,oorspronkelijkBouwjaar,beginGeldigheid"
    ),
    DSFL_VOOR_1800_PANDEN: _pand_items(
        filter="oorspronkelijkBouwjaar < 1800 AND status IN (" + ",".join(f"'{s}'" for s in PAND_EXISTS) + ")",
        properties="geometrie,status,oorspronkelijkBouwjaar,beginGeldigheid",
    ),
    DSFL_VOOR_1800_WONINGEN: _ldproxy("search/verblijfsobjecten-in-panden", gebied=AMERSFOORT, bouwjaarTot=1799, gebruiksdoel="woonfunctie"),
    DSFL_GMW_SEARCH: _gmw_search,
    DSFL_GMW_WELLS: Derived(DSFL_GMW_SEARCH, _wells_geojson),
    DSFL_GMW_OBJECT: f"{BRO}/gm/gmw/v1/objects/GMW000000009441",
    DSFL_GMW_RELATIONS: f"{BRO}/gm/v1/gmw-relations/GMW000000009441",
    DSFL_GLD_SERIES: f"{BRO}/gm/gld/v1/seriesAsCsv/GLD000000025798",
    DSFL_BUURTEN: f"{LDPROXY}/wijkenbuurten/collections/buurt/items?f=json&limit=1000&gemeente={AMERSFOORT}&crs=http://www.opengis.net/def/crs/EPSG/0/28992",
    DSFL_BUURTEN_WGS84: f"{LDPROXY}/wijkenbuurten/collections/buurt/items?f=json&limit=1000&gemeente={AMERSFOORT}",
    DSFL_BGT_CLIPPED: Clipped(
        DSFL_BUURTEN_WGS84,
        {
            "panden": {"collection": "pand", "parameters": {"relatieveHoogteligging": 0}},
            "wegdelen": {
                "collection": "wegdeel",
                "parameters": {"relatieveHoogteligging": 0, "filter": "bgtFysiekVoorkomen IN (" + ",".join(f"'{v}'" for v in PAVED) + ")"},
            },
        },
    ),
    DSFL_BEUKENLAAN: _ldproxy("search/adres-op-postcode", postcode="3828BM", huisnummer=5, weglaten=""),
    DSFL_DSO_DAKKAPEL: _dakkapel_hier("dakkapel", DSO_DAKKAPEL_ANSWERS),
    DSFL_DSO_KAPPEN: _dakkapel_hier("kappen", DSO_KAPPEN_ANSWERS),
    DSFL_GEOTOP_KLEI: Reduced(_geotop_clay_url(), lambda raw: area_sources.geotop_clay_per_buurt(raw.decode("utf-8"), path(DSFL_BUURTEN).read_bytes())),
}


@cache
def lock() -> dict[str, dict[str, object]]:
    data = json.loads(LOCK_FILE.read_text(encoding="utf-8"))
    return {r["path"]: r for r in data["files"]}


def path(source: str) -> Path:
    return SOURCES_DIR / source


def read(file: Path, commit: str) -> str:
    """The text of a file of this repository as it was at `commit`, or as it is now when `commit` is empty."""
    if not commit:
        return file.read_text(encoding="utf-8")
    root = SOURCES_DIR.parent
    name = file.relative_to(root).as_posix()
    shown = subprocess.run(["git", "-C", str(root), "show", f"{commit}:{name}"], capture_output=True)
    if shown.returncode:
        error = shown.stderr.decode("utf-8", "replace").strip()
        raise FileNotFoundError(f"{name} at commit {commit}: {error}; a shallow clone lacks older commits, fetch the full history")
    return shown.stdout.decode("utf-8")


def url(source: str) -> str:
    return str(lock()[source]["url"])


def sha256(file: Path) -> str:
    return hashlib.sha256(file.read_bytes()).hexdigest()


class LocalSchemas(etree.Resolver):
    """Resolves http(s) references in schemas to sources/schemas/<host>/<path>.

    A schema that is not present locally is an error: validation must never
    silently depend on the network.
    """

    def resolve(self, system_url, public_id, context):
        if urllib.parse.urlsplit(system_url).scheme not in ("http", "https"):
            return None
        local = SOURCES_DIR / schema_path(system_url)
        if not local.exists():
            raise FileNotFoundError(f"schema not available locally: {system_url}; run airco-sources")
        return self.resolve_filename(str(local), context)


def mim_schema() -> etree.XMLSchema:
    """The MIM 1.1.1 XSD in the mode "relatiesoort leidend" that IMGeo uses, with its imports from the local copies."""
    parser = etree.XMLParser(no_network=True, resolve_entities=False)
    parser.resolvers.add(LocalSchemas())
    return etree.XMLSchema(etree.parse(str(path(MIM_XSD)), parser, base_url=url(MIM_XSD)))


def _get(source_url: str, body: bytes | None = None, content_type: str = "application/xml") -> tuple[bytes, dict[str, str]]:
    """The body and validators of a response. bag.ldproxy.net answers 404 on everything for about a minute after heavy paging, so a 404 or 5xx is retried."""
    headers = {"User-Agent": "airco-harness-sources/0.1"} | ({"Content-Type": content_type} if body else {})
    req = urllib.request.Request(source_url, data=body, headers=headers)
    for attempt in range(RETRIES):
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                headers = {k.lower().replace("-", "_"): resp.headers[k] for k in ("Last-Modified", "ETag") if resp.headers.get(k)}
                return resp.read(), headers
        except urllib.error.HTTPError as error:
            if error.code != 404 and error.code < 500 or attempt == RETRIES - 1:
                raise
        except urllib.error.URLError:
            if attempt == RETRIES - 1:
                raise
        time.sleep(RETRY_WAIT * 2**attempt)
    raise AssertionError("unreachable")


def _get_paged(aggregate: Aggregate) -> bytes:
    """All features of the url, fetched with our own offset: the `next` links of bag.ldproxy.net encode a space as %2B and fail with HTTP 400."""
    features: dict[str, dict] = {}
    while True:
        data, _ = _get(f"{aggregate.url}&offset={len(features)}")
        page = json.loads(data)["features"]
        if any(f["id"] in features for f in page):
            raise ValueError(f"paging returned a feature twice: {aggregate.url}")
        features |= {f["id"]: f for f in page}
        if len(page) < PAGE_SIZE:
            break
        time.sleep(PAGE_PAUSE)
    return (json.dumps(aggregate.reduce(list(features.values())), indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def _get_reduced(reduced: Reduced) -> bytes:
    return (json.dumps(reduced.reduce(_get(reduced.url)[0]), indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def fetch(prefix: str = "") -> None:
    """Fetch the sources whose path starts with `prefix`, and keep the lock records of the others."""
    kept = [r for r in json.loads(LOCK_FILE.read_text(encoding="utf-8"))["files"] if not r["path"].startswith(prefix)] if prefix else []
    records = []
    urls = {r["path"]: r["url"] for r in json.loads(LOCK_FILE.read_text(encoding="utf-8"))["files"]}
    for target, source in SOURCES.items():
        if not target.startswith(prefix):
            continue
        match source:
            case str():
                source_url, method = source, {}
                data, headers = _get(source)
            case Aggregate(source_url, _):
                method, headers = {"method": "GET, paged"}, {}
                data = _get_paged(source)
            case Reduced(source_url, _):
                method, headers = {"method": "GET, reduced"}, {}
                data = _get_reduced(source)
            case Clipped(buurten, _):
                source_url, method, headers = BGT_AGGREGATE, {"method": "POST per buurt, clipped", "derived_from": buurten}, {}
                data = _get_clipped(source)
            case Derived(origin, build):
                source_url, method, headers = urls[origin], {"method": "derived", "derived_from": origin}, {}
                data = build(path(origin).read_bytes())
            case _:
                source_url, body, content_type = source()
                method = {"method": "POST", "body_sha256": hashlib.sha256(body).hexdigest()}
                data, headers = _get(source_url, body, content_type)
        file = SOURCES_DIR / target
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)
        urls[target] = source_url
        records.append({"path": target, "url": source_url, **method, **headers, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)})
    payload = {"fetched": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "files": sorted(kept + records, key=lambda r: r["path"])}
    LOCK_FILE.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(records)} files recorded in {LOCK_FILE.relative_to(SOURCES_DIR.parent)}")


def check() -> int:
    files = json.loads(LOCK_FILE.read_text(encoding="utf-8"))["files"]
    bad = 0
    for r in files:
        file = SOURCES_DIR / r["path"]
        if not file.exists():
            print(f"missing: {r['path']}")
            bad += 1
        elif sha256(file) != r["sha256"]:
            print(f"checksum mismatch: {r['path']}")
            bad += 1
    print(f"{len(files) - bad} of {len(files)} files ok")
    return 1 if bad else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="airco-sources", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="only verify the files on disk against sources.lock.json; fetch nothing")
    parser.add_argument("--only", default="", metavar="PREFIX", help="fetch only the sources whose path starts with PREFIX, such as dsfl/")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    sys.exit(check() if args.check else fetch(args.only))
