"""The expected answers of the dsfl samples, derived again from the vendored sources."""

import csv
import datetime
import json
import math
import statistics
import zoneinfo

import pytest
import shapely
from lxml import etree

from validators import geo, rules, sources

AMSTERDAM = zoneinfo.ZoneInfo("Europe/Amsterdam")
STADHUISPLEIN_RD = (154792.05, 463172.16)


def expected(sample_id: str) -> dict:
    return json.loads((rules.TESTSETS_DIR / f"dsfl/samples/{sample_id}/expected.json").read_text(encoding="utf-8"))


def vendored(name: str) -> dict:
    return json.loads(sources.path(f"dsfl/{name}").read_text(encoding="utf-8"))


def test_dsfl_01_decade_with_most_existing_panden():
    counts = vendored("bag-amersfoort-bouwjaar-per-decade.json")["per_status"]
    existing: dict[str, int] = {}
    for status in sources.PAND_EXISTS:
        for decade, n in counts[status].items():
            existing[decade] = existing.get(decade, 0) + n
    assert int(max(existing, key=existing.get)) == expected("dsfl-01")["expected"]["decade"]
    assert sum(sum(c.values()) for c in counts.values()) == vendored("bag-amersfoort-bouwjaar-per-decade.json")["panden"]


def test_dsfl_02_area_with_most_panden_under_construction():
    wijken: dict[str, int] = {}
    for f in vendored("bag-amersfoort-bouw-gestart.json")["features"]:
        assert f["properties"]["status"] == "Bouw gestart"
        wijken[f["properties"]["wijknaam"]] = wijken.get(f["properties"]["wijknaam"], 0) + 1
    vathorst = {n: c for n, c in wijken.items() if n.startswith("Vathorst") or n == "Bedrijventerrein Vathorst"}
    parts = {**wijken, "Vathorst": sum(vathorst.values())}
    leaders = {name for name, n in parts.items() if n == max(parts.values())}
    assert leaders <= set(expected("dsfl-02")["expected"]["part"]["one_of"])
    assert max(wijken, key=wijken.get) in expected("dsfl-02")["expected"]["part"]["one_of"]


def test_dsfl_03_must_is_the_panden_demolished_in_the_last_ten_years_that_a_place_can_tell_apart():
    features = vendored("bag-amersfoort-gesloopt.geojson")["features"]
    reference = geo.Reference.load(expected("dsfl-03")["reference"])
    window = [f for f in features if f["properties"]["beginGeldigheid"] >= "2016-11-12"]
    alone = [f for f in window if reference.nearest(shapely.geometry.shape(f["geometry"]).representative_point(), 15) == f["id"]]
    assert {f["properties"]["status"] for f in features} == {"Pand gesloopt"}
    assert sorted(f["id"] for f in alone) == sorted(expected("dsfl-03")["must"])
    assert len(window) - len(alone) < 50


def test_dsfl_04_must_is_the_panden_with_a_sports_verblijfsobject_in_use():
    vbo = vendored("bag-amersfoort-sport-verblijfsobjecten.json")["features"]
    panden = {
        f["properties"]["pandidentificatie"]
        for f in vbo
        if f["properties"]["status"] == "Verblijfsobject in gebruik" and f["properties"]["gebruiksdoel"] == "sportfunctie"
    }
    assert sorted(panden) == expected("dsfl-04")["must"]


def test_dsfl_05_must_is_the_old_panden_with_a_home_in_use():
    result = vendored("bag-amersfoort-voor-1800-woningen.json")["features"]
    homes = [f for f in result if f["properties"]["objecttype"] == "verblijfsobject"]
    assert {h["properties"]["status"] for h in homes} <= {
        "Verblijfsobject in gebruik",
        "Verblijfsobject in gebruik (niet ingemeten)",
        "Verbouwing verblijfsobject",
    }
    assert all("woonfunctie" in h["properties"]["gebruiksdoel"] for h in homes)
    with_home = {p["title"] for h in homes for p in h["properties"]["maaktDeelUitVan"]}
    reference = vendored("bag-amersfoort-voor-1800-panden.geojson")["features"]
    assert sorted(with_home) == expected("dsfl-05")["must"]
    assert with_home <= {f["id"] for f in reference}
    assert all(f["properties"]["oorspronkelijkBouwjaar"] < 1800 and f["properties"]["status"] in sources.PAND_EXISTS for f in reference)


def test_dsfl_06_daily_mean_of_tube_one_in_m_nap():
    rows = list(csv.DictReader(sources.path("dsfl/bro-gld000000025798.csv").read_text(encoding="utf-8").splitlines()))
    day = datetime.date(2026, 9, 21)
    levels = []
    for r in rows:
        value = r["Voorlopige Waarde [m]"]
        moment = datetime.datetime.fromtimestamp(int(r["Tijdstip"]) / 1000, datetime.timezone.utc)
        if value and moment.astimezone(AMSTERDAM).date() == day:
            levels.append(float(value))
    fields = expected("dsfl-06")["expected"]
    assert len(levels) == 24
    assert statistics.mean(levels) == pytest.approx(fields["value"]["value"])
    assert fields["value"]["tolerance"] == 0.005
    assert (fields["unit"], fields["reference_plane"]) == ("m", "NAP")
    relations = json.loads(sources.path("dsfl/bro-gmw000000009441-relations.json").read_text(encoding="utf-8"))
    assert [(t["tubeNumber"], [g["broId"] for g in t["gldReferences"]]) for t in relations["monitoringTubeReferences"]] == [(1, ["GLD000000025798"])]
    well = etree.parse(str(sources.path("dsfl/bro-gmw000000009441.xml"))).getroot()
    assert float(well.findtext(".//{*}groundLevelPosition")) == 5.61


def gmw_wells() -> dict[str, tuple[tuple[float, float], str]]:
    """The delivered RD location and the removed flag of every well of the vendored search, by broId."""
    wells = {}
    for c in etree.parse(str(sources.path("dsfl/bro-gmw-amersfoort-1km.xml"))).getroot().iter("{*}GMW_C"):
        x, y = (float(v) for v in c.findtext("{*}deliveredLocation/{*}pos").split())
        wells[c.findtext("{*}broId")] = ((x, y), c.findtext("{*}removed"))
    return wells


def test_dsfl_07_must_is_the_wells_within_500_m_that_are_not_removed():
    wells = gmw_wells()
    within = {i: math.dist(STADHUISPLEIN_RD, xy) for i, (xy, _) in wells.items() if math.dist(STADHUISPLEIN_RD, xy) <= 500}
    assert (len(wells), len(within), max(within.values())) == (57, 13, pytest.approx(466.06, abs=0.01))
    assert min(math.dist(STADHUISPLEIN_RD, xy) for i, (xy, _) in wells.items() if i not in within) == pytest.approx(505.93, abs=0.01)
    assert sorted(i for i in within if wells[i][1] == "nee") == expected("dsfl-07")["must"]
    assert {i for i in within if wells[i][1] == "ja"} == {"GMW000000133351"}
    assert sorted(i for i in within if wells[i][1] == "ja") == expected("dsfl-07")["optional"]


def test_dsfl_07_reference_is_the_wells_of_the_search_as_points():
    features = vendored("bro-gmw-amersfoort-1km.geojson")["features"]
    assert sorted(f["id"] for f in features) == sorted(gmw_wells())
    assert {f["geometry"]["type"] for f in features} == {"Point"}
    assert all(f["id"] == f["properties"]["identificatie"] for f in features)
    assert set(expected("dsfl-07")["must"]) <= {f["id"] for f in features}


def test_dsfl_07_tolerance_keeps_required_wells_apart_from_the_rest():
    wells = gmw_wells()
    tolerance = expected("dsfl-07")["tolerance_m"]
    must = set(expected("dsfl-07")["must"])
    close = min(math.dist(wells[a][0], wells[b][0]) for a in must for b in must if a < b)
    gap = min(math.dist(wells[a][0], wells[b][0]) for a in must for b in wells if b not in must)
    assert (close, gap) == (pytest.approx(0.8, abs=0.01), pytest.approx(138.4, abs=0.1))
    assert 1 < tolerance < gap / 2  # above five-decimal rounding, far below the distance to a well that is not required


def test_dsfl_08_daily_means_and_gaps_are_from_the_same_tube():
    rows = csv.DictReader(sources.path("dsfl/bro-gld000000025798.csv").read_text(encoding="utf-8").splitlines())
    points = expected("dsfl-08")["points"]
    levels = {date: [] for date in points}
    for row in rows:
        date = datetime.datetime.fromtimestamp(int(row["Tijdstip"]) / 1000, datetime.timezone.utc).astimezone(AMSTERDAM).date().isoformat()
        if date in levels and row["Voorlopige Waarde [m]"]:
            levels[date].append(float(row["Voorlopige Waarde [m]"]))
    assert {date: len(values) for date, values in levels.items()} == dict(zip(points, [24, 24, 24, 21, 0, 0, 0, 0, 11, 24, 24]))
    for date, values in levels.items():
        if values:
            assert points[date] == pytest.approx(statistics.mean(values))
        else:
            assert points[date] is None
    data = expected("dsfl-08")
    assert (data["unit"], data["reference_plane"], data["connect_gaps"], data["tolerance"]) == ("m", "NAP", False, 0.005)
    relations = json.loads(sources.path("dsfl/bro-gmw000000009441-relations.json").read_text(encoding="utf-8"))
    assert [(t["tubeNumber"], [g["broId"] for g in t["gldReferences"]]) for t in relations["monitoringTubeReferences"]] == [(1, ["GLD000000025798"])]


@pytest.mark.parametrize("sample_id", [f"dsfl-0{n}" for n in range(1, 9)])
def test_every_dsfl_sample_names_its_origin_and_its_source(sample_id):
    data = expected(sample_id)
    assert data["note"].startswith("Deck wording: " if sample_id < "dsfl-06" else "Origin: ") and "sources/dsfl/" in data["source"]


def test_dsfl_20_what_is_at_the_address_and_the_conclusions_of_the_vergunningcheck():
    data = expected("dsfl-20")
    assert data["note"].startswith("Origin: ") and "sources/dsfl/" in data["source"]
    features = {f["properties"]["objecttype"]: f for f in vendored("bag-beukenlaan-5-hoogland.json")["features"]}
    vbo, pand = features["verblijfsobject"], features["pand"]
    assert [p["title"] for p in vbo["properties"]["maaktDeelUitVan"]] == [pand["id"]] and vbo["properties"]["status"] == "Verblijfsobject in gebruik"
    assert data["expected"]["gebruiksdoel"] in vbo["properties"]["gebruiksdoel"]
    assert data["expected"]["bouwjaar"] == pand["properties"]["oorspronkelijkBouwjaar"]
    dakkapel, kappen = vendored("dso-beukenlaan-5-dakkapel.json"), vendored("dso-beukenlaan-5-boom-kappen.json")
    # Every check has a conclusion, so the answers the question gives are all the checks ask for.
    assert None not in dakkapel["conclusie"] and None not in kappen["conclusie"]
    assert sorted(dakkapel["conclusie"]) == ["Niet van toepassing", "Toestemmingsvrij"] and data["expected"]["dormer"] == "no permit required"
    municipal = kappen["checkVoor"].index("Boom kappen of houtopstand vellen")
    assert kappen["conclusie"][municipal] == "Neem contact op met" and data["expected"]["tree"] == "contact the municipality"
    assert {c for i, c in enumerate(kappen["conclusie"]) if i != municipal} == {"Niet van toepassing"}


UPPER_VOXELS = 10  # 5 m of GeoTOP voxels of 0.5 m
CLAY_PERCENT = 5


def sensitivity(upper_voxels: int = UPPER_VOXELS) -> dict[str, dict]:
    """Per buurt: paved share (BGT panden and wegdelen with open or closed paving, clipped to the buurt, over its area) and share of upper voxels
    with P(klei) > 5%. A buurt the server failed on counts with what it did return."""
    clipped = vendored("bgt-amersfoort-verhard-per-buurt-geknipt.json")["buurten"]
    clay = vendored("geotop-amersfoort-klei-per-buurt.json")
    out = {}
    for f in vendored("cbs-buurten-amersfoort-2026.geojson")["features"]:
        code = f["id"]
        voxels = [v for column in clay[code]["kolommen"].values() for v in column[:upper_voxels]]
        paved = sum(part["area"] for part in clipped[code].values()) / shapely.geometry.shape(f["geometry"]).area
        share = sum(v > CLAY_PERCENT for v in voxels) / len(voxels)
        out[code] = {"naam": f["properties"]["naam"], "verhard": paved, "klei": share}
    return out


def ranked(values: dict[str, dict]) -> list[str]:
    return sorted(values, key=lambda c: -values[c]["verhard"])


def test_dsfl_16_every_buurt_has_geotop_columns_and_clipped_bgt_areas_but_one_failed_on_the_server():
    clay = vendored("geotop-amersfoort-klei-per-buurt.json")
    assert len(clay) == 145 and all(len(b["kolommen"]) > 0 for b in clay.values())
    assert all(len(column) == 12 for b in clay.values() for column in b["kolommen"].values())
    clipped = vendored("bgt-amersfoort-verhard-per-buurt-geknipt.json")
    assert set(clipped["buurten"]) == set(clay) and all("panden" in b for b in clipped["buurten"].values())
    # The note of the expected answer says why this one does not change the answer.
    assert {code: list(parts) for code, parts in clipped["failed"].items()} == {"BU03071003": ["wegdelen"]}


def test_dsfl_16_ranking_and_values_of_the_expected_buurten():
    values = sensitivity()
    want = expected("dsfl-16")
    top = ranked(values)
    assert [top[0]] == want["ranking"][0]
    assert set(top[1:3]) == set(want["ranking"][1]) == set(want["ranking"][2])
    for code, v in want["values"].items():
        assert v == {"naam": values[code]["naam"], **{k: round(values[code][k], 4) for k in ("verhard", "klei")}}


def test_dsfl_16_the_first_place_is_clear_and_places_two_and_three_lie_within_the_tolerance():
    values, tolerance = sensitivity(), expected("dsfl-16")["tolerance"]["verhard"]
    first, second, third = (values[c]["verhard"] for c in ranked(values)[:3])
    assert first - second > 2 * tolerance and second - third < tolerance


def test_dsfl_16_the_most_paved_buurten_have_no_clay_with_one_voxel_less():
    values = sensitivity(UPPER_VOXELS - 1)
    assert [values[c]["klei"] for c in ranked(values)[:3]] == [0, 0, 0]


PAVED = {"gesloten verharding", "open verharding", "half verhard"}
# The paving dsfl-16 counts, and so dsfl-18: half verhard does not.
SEALED = {"gesloten verharding", "open verharding"}


def _first(item):
    return item["one_of"][0] if isinstance(item, dict) else item


def test_dsfl_17_and_19_name_the_object_types_whose_fysiekvoorkomen_can_be_paved():
    model = rules.refmodel().data
    paved = {
        name
        for name, ot in model["object_types"].items()
        for attribute, a in ot["attributes"].items()
        if attribute == "bgt-fysiekvoorkomen" and PAVED & {v["value"] for v in model["domains"][a["type"]]["values"]}
    }
    assert {_first(i) for i in expected("dsfl-17")["expected"]["objecttypen"]["set"]} == paved
    assert {_first(i) for i in expected("dsfl-19")["expected"]["objecttypen"]["set"]} == paved | {"Pand"}


def test_dsfl_18_allows_the_imgeo_plus_values_under_open_or_closed_paving_and_no_others():
    model = rules.refmodel().data
    plus = {
        v["value"]
        for name, d in model["domains"].items()
        if name.startswith("FysiekVoorkomen") and name.endswith("Plus")
        for v in d["values"]
        if SEALED & set(v.get("parents", []))
    }
    want = expected("dsfl-18")["expected"]["soorten"]
    assert ({_first(i) for i in want["set"]}, set(want["optional"])) == (SEALED, plus)


def test_dsfl_19_no_object_type_has_an_area_attribute():
    attributes = {a for ot in rules.refmodel().data["object_types"].values() for a in ot["attributes"]}
    assert not [a for a in attributes if "oppervlakte" in a.lower()]
