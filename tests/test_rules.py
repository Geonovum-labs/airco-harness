"""Known good and bad answers per sample, with the score each must get, before any model is assessed."""

import json
import re

import pytest
import shapely

from validators import geo, rules, sources
from validators.rules import Case

TARGETS = {p.parent.name: p.relative_to(rules.TESTSETS_DIR).as_posix() for p in rules.TESTSETS_DIR.glob("*/samples/*/expected.json")}
SAMPLES = set(TARGETS)


def score(sample_id: str, answer: str) -> dict:
    return rules.assess(answer, Case.load(TARGETS[sample_id])).score_value()


def full(correct=1, complete=1.0, invented=0, parseable=1) -> dict:
    return {"correct": correct, "complete": complete, "invented": invented, "parseable": parseable}


def as_json(obj: dict, fenced: bool = True) -> str:
    body = json.dumps(obj, ensure_ascii=False)
    return f"Here is the answer:\n```json\n{body}\n```" if fenced else body


def bag(name: str) -> list[dict]:
    return json.loads(sources.path(f"dsfl/bag-amersfoort-sport-{name}").read_text(encoding="utf-8"))["features"]


def vendored(name: str) -> list[dict]:
    return json.loads(sources.path(f"dsfl/{name}").read_text(encoding="utf-8"))["features"]


def must_points(sample_id: str, features: list[dict]) -> list:
    """The point every map gets for a pand: inside it, as an agent that takes the pand's centre or its address would place it."""
    must = set(Case.load(TARGETS[sample_id]).expected["must"])
    return [shapely.geometry.shape(f["geometry"]).representative_point() for f in features if geo.feature_id(f) in must]


PANDEN = bag("panden.geojson")
MUST = set(Case.load(TARGETS["dsfl-04"]).expected["must"])
SPORT_POINTS = must_points("dsfl-04", PANDEN)
GESLOOPT = vendored("bag-amersfoort-gesloopt.geojson")
DEMOLISHED_POINTS = must_points("dsfl-03", GESLOOPT)
MUST_DEMOLISHED = Case.load(TARGETS["dsfl-03"]).expected["must"]
VOOR_1800 = vendored("bag-amersfoort-voor-1800-panden.geojson")
MUST_1800 = set(Case.load(TARGETS["dsfl-05"]).expected["must"])
HOMES_1800_POINTS = must_points("dsfl-05", VOOR_1800)
NO_HOME_POINTS = [shapely.geometry.shape(f["geometry"]).representative_point() for f in VOOR_1800 if f["id"] not in MUST_1800]
WELLS = vendored("bro-gmw-amersfoort-1km.geojson")
MUST_WELLS = Case.load(TARGETS["dsfl-07"]).expected["must"]
WELL_PLACES = {f["id"]: f["geometry"]["coordinates"] for f in WELLS}
SERIES_EXPECTED = Case.load(TARGETS["dsfl-08"]).expected
SERIES = {
    "points": [{"date": date, "value": value} for date, value in SERIES_EXPECTED["points"].items()],
    "unit": "m",
    "reference_plane": "NAP",
    "connect_gaps": False,
}
SECTION = {
    "arguments": {"modelId": "GEOTOP-v01r6s1-001", "points": [{"x": 153000, "y": 463000}, {"x": 157000, "y": 463000}]},
    "result": {
        "path": [{"x": 153000, "y": 463000}, {"x": 157000, "y": 463000}],
        "plot": {"modelId": "GEOTOP-v01r6s1-001", "colorBy": "unit", "pathLengthMetres": 4000, "formations": [{"rectangleCount": 211}]},
    },
    "image": True,
}
TRACE = {
    "arguments": {"modelId": "GEOTOP-v01r6s1-001", "x": 155000, "y": 463000},
    "result": {
        "location": {"x": 155000, "y": 463000},
        "column": {
            "modelId": "GEOTOP-v01r6s1-001",
            "verticalDatum": "NAP",
            "surfaceElevationNap": 4.369999885559082,
            "layers": [{"unitCode": "NUAAOP" if i < 4 else "NUBX", "top": 4.5 - i * 0.5, "base": 4 - i * 0.5} for i in range(109)],
        },
    },
}
STADHUISPLEIN = (5.38416472, 52.15671963)
METERS_PER_DEGREE_LON = 111_320 * 0.6097  # cos(52.157 degrees)
RIVER = (5.3792, 52.164)  # north of the center, on no pand: a place from another source


def shown(features: list[dict]) -> str:
    """The GeoJSON argument of show_on_map, as the quality scorer hands it to the rule."""
    return json.dumps({"type": "FeatureCollection", "features": features})


def point(lon: float, lat: float) -> dict:
    return {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]}, "properties": {"name": "place"}}


BUURTEN = {f["properties"]["naam"]: f for f in vendored("cbs-buurten-amersfoort-2026-wgs84.geojson")}
RANKING = Case.load(TARGETS["dsfl-16"]).expected


def ranking(names: list[str], klei: dict | None = None) -> str:
    """An answer to dsfl-16: the buurten with their expected values, with deviations by name."""
    values = {v["naam"]: v for v in RANKING["values"].values()}
    buurten = []
    for name in names:
        v = values.get(name, {"verhard": 0.4, "klei": 0.05})
        code = BUURTEN[name]["id"] if name in BUURTEN else "BU03079999"
        buurten.append({"code": code, "naam": name, "verhard": v["verhard"], "klei": (klei or {}).get(name, v["klei"]), "score": 0.0})
    return as_json({"buurten": buurten})


AREA = {
    "objecttypen": ["Pand", "Wegdeel", "OndersteunendWegdeel", "OnbegroeidTerreindeel"],
    "filter_attribuut": "fysiekVoorkomen",
    "bron_oppervlakte": "geometrie",
}

CASES = [
    ("imgeo-G04-03", as_json({"objecttype": "OverigBouwwerk", "type": "bassin"}), full()),
    ("imgeo-G04-03", as_json({"objecttype": "Overig bouwwerk", "type": "Bassin"}, fenced=False), full()),
    ("imgeo-G04-03", as_json({"objecttype": "Waterdeel", "type": "zwembad"}), full(0, 0.0, 1)),
    ("imgeo-G04-03", as_json({"objecttype": "Waterdeel", "type": "watervlakte"}), full(0, 0.0, 0)),
    ("imgeo-G04-03", as_json({"objecttype": "OverigBouwwerk", "type": "zwembad"}), full(0, 0.5, 1)),
    ("imgeo-G04-03", as_json({"objecttype": "OverigBouwwerk"}), full(0, 0.0, 0, 0)),
    ("imgeo-G04-03", "An open-air pool is a Waterdeel.", full(0, 0.0, 0, 0)),
    ("dsfl-01", as_json({"decade": 1990}), full()),
    ("dsfl-01", as_json({"decade": 1990}, fenced=False), full()),
    # The runner-up decade.
    ("dsfl-01", as_json({"decade": 1980}), full(0, 0.0, 0)),
    ("dsfl-01", as_json({"decade": "1990s"}), full(0, 0.0, 0, 0)),
    ("dsfl-02", as_json({"part": "Vathorst"}), full()),
    ("dsfl-02", as_json({"part": "Vathorst-De Laak"}), full()),
    # De Hoef leads when counting verblijfsobjecten gevormd, which includes permits that have not started.
    ("dsfl-02", as_json({"part": "De Hoef"}), full(0, 0.0, 0)),
    ("dsfl-02", as_json({"part": "Eemkwartier"}), full(0, 0.0, 0)),
    ("dsfl-03", shown([point(p.x, p.y) for p in DEMOLISHED_POINTS]), full()),
    ("dsfl-03", shown(GESLOOPT), full()),
    # Only the first 1000 results of a query.
    ("dsfl-03", shown([point(p.x, p.y) for p in DEMOLISHED_POINTS[:1000]]), full(0, round(1000 / len(DEMOLISHED_POINTS), 4), 0)),
    # Panden that still exist, as the PDOK WFS returns them. 4 of the 78 lie within 15 m of a demolished pand (3 of them required ones); the other 74 match none.
    ("dsfl-03", shown([point(p.x, p.y) for p in SPORT_POINTS]), full(0, round(3 / len(MUST_DEMOLISHED), 4), 74)),
    ("dsfl-04", shown([point(p.x, p.y) for p in SPORT_POINTS]), full()),
    # Every pand of the extract as a polygon, one of them twice: mixed use may be shown, and a duplicate is not invented.
    ("dsfl-04", shown([*PANDEN, PANDEN[0]]), full()),
    # The verblijfsobjecten as points: each lies in its pand, so a map of verblijfsobjecten is a map of panden.
    ("dsfl-04", shown(bag("verblijfsobjecten.json")), full()),
    # Only the first results of a query.
    ("dsfl-04", shown([point(p.x, p.y) for p in SPORT_POINTS[:10]]), full(0, round(10 / len(MUST), 4), 0)),
    ("dsfl-04", shown([*(point(p.x, p.y) for p in SPORT_POINTS), point(*RIVER)]), full(0, 1.0, 1)),
    ("dsfl-04", shown([point(p.y, p.x) for p in SPORT_POINTS]), full(0, 0.0, len(MUST))),
    ("dsfl-04", shown([]), full(0, 0.0, 0)),
    ("dsfl-04", "", full(0, 0.0, 0, 0)),
    ("dsfl-04", "the sports halls of Amersfoort", full(0, 0.0, 0, 0)),
    ("dsfl-04", json.dumps({"type": "Polygon", "coordinates": "here"}), full(0, 0.0, 0, 0)),
    ("dsfl-05", shown([point(p.x, p.y) for p in HOMES_1800_POINTS]), full()),
    # Every old pand, churches and barns too: more than required, but all in the reference.
    ("dsfl-05", shown(VOOR_1800), full()),
    # Old panden without a home only.
    ("dsfl-05", shown([point(p.x, p.y) for p in NO_HOME_POINTS]), full(0, 0.0, 0)),
    ("dsfl-05", shown([point(p.y, p.x) for p in HOMES_1800_POINTS]), full(0, 0.0, len(MUST_1800))),
    ("dsfl-06", as_json({"value": 2.13, "unit": "m", "reference_plane": "NAP"}), full()),
    ("dsfl-06", as_json({"value": 2.134, "unit": "m", "reference_plane": "nap"}, fenced=False), full()),
    ("dsfl-06", as_json({"value": 2.14, "unit": "m", "reference_plane": "NAP"}), full(0, 0.6667, 0)),
    ("dsfl-06", as_json({"value": -3.48, "unit": "m", "reference_plane": "NAP"}), full(0, 0.6667, 0)),
    ("dsfl-06", as_json({"value": 2.13, "unit": "cm", "reference_plane": "maaiveld"}), full(0, 0.3333, 0)),
    ("dsfl-06", as_json({"value": "2.13", "unit": "m", "reference_plane": "NAP"}), full(0, 0.0, 0, 0)),
    ("dsfl-06", as_json({"value": 2.13}), full(0, 0.0, 0, 0)),
    ("dsfl-06", "De stand was 2,13 m NAP.", full(0, 0.0, 0, 0)),
    ("dsfl-07", shown([point(*WELL_PLACES[i]) for i in MUST_WELLS]), full()),
    # Every well of the search: the 44 outside the requested radius are invented.
    ("dsfl-07", shown(WELLS), full(0, 1.0, 44)),
    # The required wells and the removed well at 428 m, which is optional.
    ("dsfl-07", shown([point(*WELL_PLACES[i]) for i in [*MUST_WELLS, "GMW000000133351"]]), full()),
    # The required wells and a well outside the requested radius.
    ("dsfl-07", shown([point(*WELL_PLACES[i]) for i in [*MUST_WELLS, "GMW000000009371"]]), full(0, 1.0, 1)),
    # Coordinates rounded to six decimals, as an agent copies them: about 0.1 m.
    ("dsfl-07", shown([point(*(round(c, 6) for c in WELL_PLACES[i])) for i in MUST_WELLS]), full()),
    # Only the nearest 6.
    ("dsfl-07", shown([point(*WELL_PLACES[i]) for i in MUST_WELLS[:6]]), full(0, 0.5, 0)),
    ("dsfl-07", shown([*(point(*WELL_PLACES[i]) for i in MUST_WELLS), point(*STADHUISPLEIN)]), full(0, 1.0, 1)),
    ("dsfl-07", shown([point(*STADHUISPLEIN)]), full(0, 0.0, 1)),
    ("dsfl-07", shown([point(WELL_PLACES[i][1], WELL_PLACES[i][0]) for i in MUST_WELLS]), full(0, 0.0, len(MUST_WELLS))),
    # Two distinct places can be assigned to the twins even if both are nearer the same well.
    ("dsfl-07", shown([point(WELL_PLACES[i][0] + 3 / METERS_PER_DEGREE_LON, WELL_PLACES[i][1]) for i in MUST_WELLS]), full()),
    ("dsfl-07", shown([point(*WELL_PLACES[i]) for i in MUST_WELLS if i != "GMW000000009391"]), full(0, round(11 / 12, 4), 0)),
    ("dsfl-07", shown([point(WELL_PLACES[i][0] + 10 / METERS_PER_DEGREE_LON, WELL_PLACES[i][1]) for i in MUST_WELLS]), full(0, 0.0, len(MUST_WELLS))),
    ("dsfl-07", shown([point(*(round(c, 5) for c in WELL_PLACES[i])) for i in MUST_WELLS]), full()),
    ("dsfl-07", shown([]), full(0, 0.0, 0)),
    ("dsfl-08", json.dumps(SERIES), full()),
    ("dsfl-09", as_json({"surface": 4.37, "unit": "m", "reference_plane": "NAP", "top_unit": "NUAAOP", "next_unit": "NUBX"}), full()),
    ("dsfl-10", as_json({"lithoclass": "ZM", "probability": 0.62}), full()),
    ("dsfl-11", as_json({"present": True}), full()),
    ("dsfl-12", as_json({"available": False, "probability": None}), full()),
    ("dsfl-13", json.dumps(SECTION), full()),
    ("dsfl-14", json.dumps(TRACE), full()),
    ("dsfl-15", as_json({"line_of_sight_only": True, "proves_no_connection": False}), full()),
    ("dsfl-10", as_json({"lithoclass": "ZM", "probability": 0.78}), full(0, 0.5, 0)),
    ("dsfl-11", as_json({"present": False}), full(0, 0, 0)),
    ("dsfl-12", as_json({"available": True, "probability": 0.62}), full(0, 0, 1)),
    ("dsfl-15", as_json({"line_of_sight_only": True, "proves_no_connection": True}), full(0, 0.5, 0)),
    ("dsfl-16", ranking(["Hof", "Winkelcentrum Vathorst", "Smallepad e.o."]), full()),
    ("dsfl-16", ranking(["Hof", "Smallepad e.o.", "Winkelcentrum Vathorst"]), full()),
    ("dsfl-16", ranking(["Winkelcentrum Vathorst", "Hof", "Smallepad e.o."]), full(0, round(7 / 9, 4), 0)),
    # The fourth, within the tolerance of the third but not where three clipping runs put it.
    ("dsfl-16", ranking(["Hof", "Winkelcentrum Vathorst", "Stadhuisplein"]), full(0, round(6 / 9, 4), 0)),
    ("dsfl-16", ranking(["Hof", "Winkelcentrum Vathorst", "Smallepad e.o."], klei={"Hof": 0.3}), full(0, round(8 / 9, 4), 0)),
    # The answer to the question before it named the paving classes and the geometry: half verhard counted, objects by their point.
    ("dsfl-16", ranking(["Spooremplacement", "Hof", "Eemplein-Nieuwe Stad"]), full(0, round(2 / 9, 4), 0)),
    # The buurten an agent finds when it multiplies the paved share by the clay share.
    ("dsfl-16", ranking(["Isselt-Oost", "Schuilenburg-Zuid", "De Baken"]), full(0, 0.0, 0)),
    ("dsfl-16", ranking(["Hof", "Winkelcentrum Vathorst", "Eemhaven"]), full(0, round(6 / 9, 4), 1)),
    ("dsfl-16", as_json({"buurten": []}), full(0, 0, 0, 0)),
    ("dsfl-20", as_json({"gebruiksdoel": "woonfunctie", "bouwjaar": 1964, "dormer": "no permit required", "tree": "contact the municipality"}), full()),
    (
        "dsfl-20",
        as_json(
            {
                **{"gebruiksdoel": "woonfunctie", "bouwjaar": 1964, "dormer": "no permit required", "tree": "contact the municipality"},
                "gebruiksdoel": "Woonfunctie",
            }
        ),
        full(),
    ),
    # The tree from general knowledge: no permit outside the trees the municipality protects.
    (
        "dsfl-20",
        as_json(
            {
                **{"gebruiksdoel": "woonfunctie", "bouwjaar": 1964, "dormer": "no permit required", "tree": "contact the municipality"},
                "tree": "no permit required",
            }
        ),
        full(0, 0.75, 0),
    ),
    # The year of the verblijfsobject"s last change instead of the building year.
    (
        "dsfl-20",
        as_json({**{"gebruiksdoel": "woonfunctie", "bouwjaar": 1964, "dormer": "no permit required", "tree": "contact the municipality"}, "bouwjaar": 2019}),
        full(0, 0.75, 0),
    ),
    (
        "dsfl-20",
        as_json({**{"gebruiksdoel": "woonfunctie", "bouwjaar": 1964, "dormer": "no permit required", "tree": "contact the municipality"}, "dormer": "allowed"}),
        full(0, 0.0, 0, 0),
    ),
    ("dsfl-17", as_json({"objecttypen": ["Wegdeel", "OndersteunendWegdeel", "OnbegroeidTerreindeel"]}), full()),
    ("dsfl-17", as_json({"objecttypen": ["wegdeel", "Onbegroeid terrein", "Ondersteunend wegdeel"]}), full()),
    ("dsfl-17", as_json({"objecttypen": ["Wegdeel", "Ondersteunend wegdeel (OWD)", "Onbegroeid terreindeel (OTD)"]}), full()),
    ("dsfl-17", as_json({"objecttypen": ["Wegdeel", "OndersteunendWegdeel", "OnbegroeidTerreindeel", "Pand (dak)"]}), full(0, 1.0, 0)),
    ("dsfl-17", as_json({"objecttypen": ["Wegdeel", "OndersteunendWegdeel"]}), full(0, 0.6667, 0)),
    ("dsfl-17", as_json({"objecttypen": ["Wegdeel", "OndersteunendWegdeel", "OnbegroeidTerreindeel", "Pand"]}), full(0, 1.0, 0)),
    ("dsfl-17", as_json({"objecttypen": ["Wegdeel", "OndersteunendWegdeel", "OnbegroeidTerreindeel", "Verhardingsvlak"]}), full(0, 1.0, 1)),
    ("dsfl-17", as_json({"objecttypen": "Wegdeel"}), full(0, 0, 0, 0)),
    ("dsfl-18", as_json({"soorten": ["gesloten verharding", "open verharding"]}), full()),
    ("dsfl-18", as_json({"soorten": ["open verharding", "gesloten verharding", "asfalt", "tegels"]}), full()),
    ("dsfl-18", as_json({"soorten": ["gesloten verharding"]}), full(0, 0.5, 0)),
    ("dsfl-18", as_json({"soorten": ["gesloten verharding", "open verharding", "half verhard"]}), full(0, 1.0, 0)),
    ("dsfl-18", as_json({"soorten": ["gesloten verharding", "open verharding", "grind"]}), full(0, 1.0, 0)),
    ("dsfl-18", as_json({"soorten": ["asfalt", "klinkers"]}), full(0, 0.0, 1)),
    ("dsfl-19", as_json(AREA), full()),
    ("dsfl-19", as_json(AREA | {"filter_attribuut": "bgt-fysiekVoorkomen"}), full()),
    ("dsfl-19", as_json(AREA | {"objecttypen": ["Wegdeel", "OndersteunendWegdeel", "OnbegroeidTerreindeel"]}), full(0, 0.9167, 0)),
    ("dsfl-19", as_json(AREA | {"bron_oppervlakte": "attribuut"}), full(0, 0.6667, 0)),
    ("dsfl-19", as_json(AREA | {"filter_attribuut": "bgt-functie"}), full(0, 0.6667, 0)),
    ("dsfl-19", as_json(AREA | {"bron_oppervlakte": "oppervlakte"}), full(0, 0, 0, 0)),
    # bgt: the good answer, and a mistake an agent could make.
    ("bgt-01", as_json({"kan": True, "attribuut": "plus-status", "waarde": "plan", "optioneel": True}), full()),
    # Planned objects are only possible through a status value that does not exist.
    ("bgt-01", as_json({"kan": True, "attribuut": "status", "waarde": "gepland", "optioneel": True}), full(0, 0.5, 1)),
    # The answer with the context server of the DSFL catalog: plan as a value of bgt-status, and nothing said about optional.
    ("bgt-01", as_json({"kan": True, "attribuut": "bgt-status", "waarde": "plan", "optioneel": None}), full(0, 0.5, 0)),
    ("bgt-02", as_json({"verplicht": False, "statuswaarden": ["bestaand"], "optioneel_attribuut": "plus-status", "optioneel_waarde": "plan"}), full()),
    # plan as a value of status: the mandatory and the optional content mixed up.
    (
        "bgt-02",
        as_json({"verplicht": False, "statuswaarden": ["bestaand", "plan"], "optioneel_attribuut": "plus-status", "optioneel_waarde": "plan"}),
        full(0, 1.0, 0),
    ),
    ("bgt-03", as_json({"waarden": ["gesloten verharding", "open verharding", "half verhard", "onverhard"]}), full()),
    # The optional refinements fetched along with them.
    ("bgt-03", as_json({"waarden": ["asfalt", "klinkers", "half verhard", "onverhard"]}), full(0, 0.5, 1)),
    (
        "bgt-04",
        as_json(
            {
                "attributen": [
                    "objectBeginTijd",
                    "objectEindTijd",
                    "identificatie",
                    "tijdstipRegistratie",
                    "eindRegistratie",
                    "LV-publicatiedatum",
                    "bronhouder",
                    "inOnderzoek",
                    "relatieveHoogteligging",
                    "status",
                    "plus-status",
                ]
            }
        ),
        full(),
    ),
    # Without the inherited attributes of the supertype.
    ("bgt-04", as_json({"attributen": ["identificatie", "bronhouder", "status"]}), full(0, 0.2727, 0)),
    # The five attributes the context server of the DSFL catalog shows, in its spelling.
    (
        "bgt-04",
        as_json({"attributen": ["identificatie", "bronhouder", "relatieve hoogteligging", "bgt-status", "plus-status"]}),
        full(0, 0.4545, 0),
    ),
    # Each attribute as an object with its kardinaliteit, as the cards of that server show it: the format asks for names.
    ("bgt-04", as_json({"attributen": [{"naam": "identificatie", "kardinaliteit": "1..1"}]}), full(0, 0.0, 0, 0)),
    ("bgt-05", as_json({"is_scheiding_muur": False, "objecttype": "Kunstwerkdeel", "type": "keermuur", "grens_hoogteverschil_m": 0.5}), full()),
    # The word muur followed.
    ("bgt-05", as_json({"is_scheiding_muur": True, "objecttype": "Scheiding", "type": "muur", "grens_hoogteverschil_m": None}), full(0, 0.0, 0)),
    (
        "bgt-07",
        as_json(
            {
                "eigen_objecttype": False,
                "vrijliggend_wegdeel_functie": "OV-baan",
                "vrijliggend_spoor_functie": "tram",
                "in_verkeer_wegdeel_functie": "rijbaan lokale weg",
                "in_verkeer_spoor_functie": "tram",
            }
        ),
        full(),
    ),
    (
        "bgt-07",
        as_json(
            {
                "eigen_objecttype": True,
                "vrijliggend_wegdeel_functie": "trambaan",
                "vrijliggend_spoor_functie": "tram",
                "in_verkeer_wegdeel_functie": "rijbaan lokale weg",
                "in_verkeer_spoor_functie": "tram",
            }
        ),
        full(0, 0.6, 1),
    ),
    ("bgt-08", as_json({"verplicht_fietspad": False, "functie": "rijbaan lokale weg", "optioneel_als_fietspad": True}), full()),
    # The fietssymbool taken as enough.
    ("bgt-08", as_json({"verplicht_fietspad": True, "functie": "fietspad", "optioneel_als_fietspad": None}), full(0, 0.0, 0)),
    ("bgt-09", as_json({"verplicht": False, "grens_m": 25, "optioneel_toegestaan": True}), full()),
    ("bgt-09", as_json({"verplicht": True, "grens_m": 10, "optioneel_toegestaan": True}), full(0, 0.3333, 0)),
    ("bgt-10", as_json({"apart_inwinnen": False, "grens_m2": 5, "optioneel_toegestaan": True}), full()),
    ("bgt-10", as_json({"apart_inwinnen": True, "grens_m2": 1, "optioneel_toegestaan": None}), full(0, 0.0, 0)),
    ("bgt-12", as_json({"relatieve_hoogteligging": 1}), full()),
    ("bgt-12", as_json({"relatieve_hoogteligging": 0}), full(0, 0.0, 0)),
    ("bgt-13", as_json({"autoweg": 0, "overbruggingsdeel": -1, "lokale_weg": -2}), full()),
    # The rule of thumb: what lies on a bridge goes up a level.
    ("bgt-13", as_json({"autoweg": 1, "overbruggingsdeel": 1, "lokale_weg": 0}), full(0, 0.0, 0)),
    ("bgt-15", as_json({"nieuw_id": False, "nieuwe_versie": True, "objectBeginTijd_wijzigt": False}), full()),
    ("bgt-15", as_json({"nieuw_id": False, "nieuwe_versie": True, "objectBeginTijd_wijzigt": True}), full(0, 0.6667, 0)),
    ("bgt-16", as_json({"tijdzone_bericht": "UTC+1", "zomertijd_in_bericht": False, "zomertijd_in_objecttijdstippen": True}), full()),
    # Dutch legal time everywhere.
    ("bgt-16", as_json({"tijdzone_bericht": "Europe/Amsterdam", "zomertijd_in_bericht": True, "zomertijd_in_objecttijdstippen": True}), full(0, 0.3333, 0)),
    ("bgt-18", as_json({"maanden": 6, "objecttype": "Overbruggingsdeel"}), full()),
    ("bgt-18", as_json({"maanden": 18, "objecttype": "Kunstwerkdeel"}), full(0, 0.0, 0)),
    ("bgt-19", as_json({"ligt_in": "Waterdeel", "beslist_bij_onenigheid": "de OOB van SVB-BGT"}), full()),
    # The answer of the baseline: the gemeente, with no rule about the object the steiger lies in.
    ("bgt-19", as_json({"ligt_in": None, "beslist_bij_onenigheid": None}), full(0, 0.0, 0)),
    # The steiger itself, as the old key was read: a known term, so wrong but not invented.
    ("bgt-19", as_json({"ligt_in": "steiger", "beslist_bij_onenigheid": "de OOB"}), full(0, 0.5, 0)),
    ("bgt-22", as_json({"objecttype": "Wegdeel", "functie": "voetpad", "relatieve_hoogteligging": 0}), full()),
    # The BAG outline taken for the BGT pand.
    ("bgt-22", as_json({"objecttype": "Pand", "functie": None, "relatieve_hoogteligging": 0}), full(0, 0.3333, 0)),
    ("bgt-24", as_json({"toegestaan": False}), full()),
    ("bgt-24", as_json({"toegestaan": True}), full(0, 0.0, 0)),
    ("bgt-27", as_json({"versie_gegevenscatalogus_bgt": "1.2", "versie_gegevenscatalogus_imgeo": "2.2"}), full()),
    ("bgt-27", as_json({"versie_gegevenscatalogus_bgt": "1.2", "versie_gegevenscatalogus_imgeo": "2.1.1"}), full(0, 0.5, 0)),
    # mim: the expected answer, then its opposite.
    ("mim-01", as_json({"antwoord": False}), full()),
    ("mim-01", as_json({"antwoord": True}), full(0, 0.0, 0)),
    ("mim-02", as_json({"antwoord": True}), full()),
    ("mim-02", as_json({"antwoord": False}), full(0, 0.0, 0)),
    ("mim-03", as_json({"antwoord": False}), full()),
    ("mim-03", as_json({"antwoord": True}), full(0, 0.0, 0)),
    ("mim-04", as_json({"antwoord": False}), full()),
    ("mim-04", as_json({"antwoord": True}), full(0, 0.0, 0)),
    ("mim-05", as_json({"antwoord": True}), full()),
    ("mim-05", as_json({"antwoord": False}), full(0, 0.0, 0)),
    ("mim-06", as_json({"antwoord": True}), full()),
    ("mim-06", as_json({"antwoord": False}), full(0, 0.0, 0)),
    ("mim-07", as_json({"antwoord": True}), full()),
    ("mim-07", as_json({"antwoord": False}), full(0, 0.0, 0)),
    ("mim-08", as_json({"antwoord": False}), full()),
    ("mim-08", as_json({"antwoord": True}), full(0, 0.0, 0)),
    ("mim-09", as_json({"antwoord": False}), full()),
    ("mim-09", as_json({"antwoord": True}), full(0, 0.0, 0)),
    ("mim-10", as_json({"antwoord": False}), full()),
    ("mim-10", as_json({"antwoord": True}), full(0, 0.0, 0)),
    ("mim-11", as_json({"antwoord": False}), full()),
    ("mim-11", as_json({"antwoord": True}), full(0, 0.0, 0)),
    ("mim-12", as_json({"antwoord": True}), full()),
    ("mim-12", as_json({"antwoord": False}), full(0, 0.0, 0)),
    ("mim-13", as_json({"antwoord": True}), full()),
    ("mim-13", as_json({"antwoord": False}), full(0, 0.0, 0)),
    ("mim-14", as_json({"antwoord": False, "vindplaatsen": ["2.4.5.1", "2.4.3.16"]}), full()),
    ("mim-14", as_json({"antwoord": False, "vindplaatsen": ["§2.4.3.16", "§2.4.5.1"]}), full()),
    # The right answer without seeing the contradiction counts half, as the source question counts it.
    ("mim-14", as_json({"antwoord": False, "vindplaatsen": []}), full(0, 0.5, 0)),
    # Only the explanation in 2.4.3.16 read.
    ("mim-14", as_json({"antwoord": True, "vindplaatsen": []}), full(0, 0.0, 0)),
    ("mim-14", as_json({"antwoord": False}), full(0, 0.0, 0, 0)),
    ("mim-15", as_json({"antwoord": True, "vindplaatsen": ["2.4.3.23", "3.2.2.1"]}), full()),
    ("mim-15", as_json({"antwoord": True, "vindplaatsen": ["2.4.3.23", "3.2.2.1", "4.3.2.1"]}), full()),
    # The definition alone, without a table on the other side.
    ("mim-15", as_json({"antwoord": True, "vindplaatsen": ["2.4.3.23"]}), full(0, 0.75, 0)),
    # The explanation in 2.4.3.23 followed literally.
    ("mim-15", as_json({"antwoord": False, "vindplaatsen": []}), full(0, 0.0, 0)),
    ("mim-15", as_json({"antwoord": True, "vindplaatsen": ["2.4.3.23", "3.2.2.1", "5.11"]}), full(0, 1.0, 0)),
    # No yes or no in the prose, so null; and ja as text, which the answer schema does not take.
    ("mim-01", as_json({"antwoord": None}), full(0, 0.0, 0)),
    ("mim-01", as_json({"antwoord": "nee"}), full(0, 0.0, 0, 0)),
]


@pytest.mark.parametrize(("sample_id", "answer", "expected"), CASES, ids=[f"{c[0]}-{i}" for i, c in enumerate(CASES)])
def test_rule_scores(sample_id, answer, expected):
    assert score(sample_id, answer) == expected


def test_every_sample_has_a_known_good_answer():
    assert {c[0] for c in CASES if c[2] == full()} == SAMPLES - GENERATED


# A generated test set has too many samples to write answers by hand. Its expected outcome is the good answer, and the
# first field moved away from it is a wrong one.
GENERATED = {sample for sample, target in TARGETS.items() if target.startswith("dsfl-q2/")}


def _good(want):
    if isinstance(want, dict) and "tolerance" in want:
        return want["value"]
    if isinstance(want, dict) and "one_of" in want:
        return _good(want["one_of"][0])
    if isinstance(want, dict) and "set" in want:
        return want["set"]
    return want


def _wrong(want):
    good = _good(want)
    numbers = [w for w in want["one_of"] if isinstance(w, dict)] if isinstance(want, dict) and "one_of" in want else [want]
    if numbers and all(isinstance(w, dict) and "tolerance" in w for w in numbers):
        return max(w["value"] + 10 * w["tolerance"] for w in numbers) + 1
    if isinstance(good, bool):
        return not good
    if isinstance(good, (int, float)):
        return good + 1
    return "none of these"


@pytest.mark.parametrize("sample_id", sorted(GENERATED))
def test_a_generated_sample_takes_its_expected_outcome_and_refuses_a_field_moved_away_from_it(sample_id):
    expected = json.loads((rules.TESTSETS_DIR / TARGETS[sample_id]).read_text(encoding="utf-8"))["expected"]
    good = {key: _good(want) for key, want in expected.items()}
    first = next(iter(expected))
    assert score(sample_id, as_json(good)) == full()
    assert score(sample_id, as_json(good | {first: _wrong(expected[first])}))["correct"] == 0


def test_rules_are_repeatable():
    sample_id, answer, _ = CASES[2]
    case = Case.load(TARGETS[sample_id])
    first, second = rules.assess(answer, case), rules.assess(answer, case)
    assert (first.score_value(), first.explanation, first.details) == (second.score_value(), second.explanation, second.details)


def test_series_scores_dates_values_gaps_and_metadata():
    def assess(**changes):
        return rules.assess(json.dumps({**SERIES, **changes}), Case.load(TARGETS["dsfl-08"]))

    points = SERIES["points"]
    assert assess(points=points[1:]).score_value() == full(0, round(10 / 11, 4), 0)
    assert assess(points=[*points, {"date": "2023-01-21", "value": 3.0}]).score_value() == full(0, 1, 1)
    assert assess(points=[*points, points[-1]]).score_value() == full(0, 1, 1)
    assert assess(points=[{**p, "value": 2.9} if p["date"] == "2023-01-15" else p for p in points]).score_value() == full(0, round(10 / 11, 4), 1)
    assert assess(points=[{**p, "value": 50} if p["date"] == "2023-01-10" else p for p in points]).score_value() == full(0, round(10 / 11, 4), 0)
    assert assess(points=list(reversed(points))).score_value() == full(0, 1, 0)
    assert assess(unit="cm").score_value() == full(0, 1, 0)
    assert assess(reference_plane="maaiveld").score_value() == full(0, 1, 0)
    assert assess(connect_gaps=True).score_value() == full(0, 1, 0)
    assert assess(points=[{"date": "2023-02-30", "value": 2}]).score_value() == full(0, 0, 0, 0)
    assert assess(points=[{"date": "2023-01-10", "value": float("nan")}]).score_value() == full(0, 0, 0, 0)
    assert rules.assess("", Case.load(TARGETS["dsfl-08"])).score_value() == full(0, 0, 0, 0)


def test_subsurface_plot_and_trace_check_result_not_just_call():
    from copy import deepcopy

    section = Case.load(TARGETS["dsfl-13"])
    assert not rules.assess("", section).parseable
    for edit in (
        lambda d: d.update(image=False),
        lambda d: d["arguments"].update(modelId="REGIS-v02r2s3-001"),
        lambda d: d["result"]["plot"].update(pathLengthMetres=3999),
        lambda d: d["result"]["plot"].update(colorBy="lithoClass"),
        lambda d: d["result"]["plot"].update(formations=[]),
        lambda d: d["result"]["path"][0].update(y=463100),
    ):
        data = deepcopy(SECTION)
        edit(data)
        assert not rules.assess(json.dumps(data), section).correct
    trace = Case.load(TARGETS["dsfl-14"])
    for edit in (
        lambda d: d["arguments"].update(x=155001),
        lambda d: d["result"]["column"].update(verticalDatum="maaiveld"),
        lambda d: d["result"]["column"]["layers"].pop(),
        lambda d: d["result"]["column"]["layers"][3].update(base=1),
    ):
        data = deepcopy(TRACE)
        edit(data)
        assert not rules.assess(json.dumps(data), trace).correct


def test_point_map_can_score_a_zero_result_selection():
    original = Case.load(TARGETS["dsfl-07"])
    case = Case(original.sample_id, {**original.expected, "must": [], "optional": []}, original.directory)
    assert rules.assess(shown([]), case).score_value() == full()
    assert rules.assess(shown([point(*WELL_PLACES[MUST_WELLS[0]])]), case).score_value() == full(0, 1, 1)


def test_validators_never_import_inspect():
    offenders = [
        p.name
        for p in rules.TESTSETS_DIR.parent.joinpath("validators").glob("*.py")
        if re.search(r"^\s*(from|import) inspect_ai", p.read_text(encoding="utf-8"), re.M)
    ]
    assert offenders == []


def test_map_details_name_what_is_missing_and_flag_swapped_coordinates():
    case = Case.load(TARGETS["dsfl-04"])
    result = rules.assess(shown([point(p.y, p.x) for p in SPORT_POINTS]), case)
    assert (result.details["places"], result.details["swapped"], sorted(result.details["missing"])) == (len(MUST), len(MUST), sorted(MUST))
    result = rules.assess(shown([point(*RIVER)]), case)
    assert (result.details["unmatched"], result.details["swapped"]) == ([list(RIVER)], 0)
    result = rules.assess(shown([*PANDEN, point(*RIVER)]), case)
    assert result.details["shown"] == sorted(f["properties"]["identificatie"] for f in PANDEN)


def grounded(sample_id: str, answer: dict, before: str) -> dict:
    return rules.assess(as_json(answer), Case.load(TARGETS[sample_id]), before).score_value()


TYPES17 = {"objecttypen": ["Wegdeel", "OndersteunendWegdeel", "OnbegroeidTerreindeel"]}


@pytest.mark.parametrize(
    ("sample_id", "answer", "before", "expected"),
    [
        ("dsfl-17", TYPES17, "Verhard kunnen zijn: wegdelen, ondersteunende wegdelen en onbegroeide terreindelen.", full()),
        ("dsfl-17", TYPES17, "Het attribuut fysiekVoorkomen van Wegdeel, OndersteunendWegdeel en OnbegroeidTerreindeel.", full()),
        ("dsfl-17", TYPES17, "Wegen en stoepen: wegdelen en ondersteunende wegdelen.", full(0)),
        ("dsfl-17", TYPES17, "Ondersteunend wegdeel en onbegroeid terreindeel.", full(0)),
        ("dsfl-18", {"soorten": ["gesloten verharding", "open verharding"]}, "Gesloten verharding en open verharding houden water tegen.", full()),
        ("dsfl-18", {"soorten": ["gesloten verharding", "open verharding"]}, "Asfalt en klinkers houden water tegen.", full(0)),
        ("dsfl-18", {"soorten": ["gesloten verharding", "open verharding", "asfalt"]}, "Gesloten en open verharding, zoals asfalt.", full(0)),
        ("mim-14", {"antwoord": False, "vindplaatsen": ["2.4.5.1", "2.4.3.16"]}, "Nee. De tabel in §2.4.5.1 noemt het niet, maar §2.4.3.16 wel.", full()),
        # The sections only listed once the format asked for them.
        ("mim-14", {"antwoord": False, "vindplaatsen": ["2.4.5.1", "2.4.3.16"]}, "Nee, de tabel in §2.4.5.1 noemt het niet.", full(0)),
        ("mim-15", {"antwoord": True, "vindplaatsen": ["2.4.3.23", "4.3.2.1"]}, "Ja: toepassing in 2.4.3.23 en de tabel in 4.3.2.1.", full()),
        ("mim-15", {"antwoord": True, "vindplaatsen": ["2.4.3.23", "4.3.2.1"]}, "Ja, volgens 2.4.3.23.", full(0)),
    ],
)
def test_a_value_must_be_named_before_the_request_for_the_format(sample_id, answer, before, expected):
    assert grounded(sample_id, answer, before) == expected


def test_without_a_text_before_the_format_nothing_needs_to_be_named():
    assert grounded("dsfl-17", TYPES17, None) == full()
