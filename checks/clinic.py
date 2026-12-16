"""Frozen expected mappings and an independent calculation from the original 15-minute file."""

import json, zipfile, math
from collections import Counter
import pandas as pd
import requests
import ifcopenshell
from loader.neo import url, src, query, root, embed


def call(p, question=None, status=200):
    path = url + "/web/services/bems/api/" + p
    r = (
        requests.post(path, json=dict(question=question), timeout=90)
        if question
        else requests.get(path, timeout=90)
    )
    assert r.status_code == status, (p, r.status_code, r.text[:160])
    return r.json()["data"]


def close(a, b):
    assert math.isclose(a, b, abs_tol=1e-6, rel_tol=1e-6), (a, b)


def check():
    rooms = """2A01 2A02 2A03 2A04 2A05 2A06 2A07 2A08 2A09 2A10 2A11 2A12 2A13 2A14 2AC4
    2B01 2B10 2B11 2B12 2B13 2B14 2B15 2B16 2B17 2B18 2B19 2B21 2B23 2B24 2B3 2B4 2B7 2B8 2B9 2BC2 2BC3 2BC4 2BC5
    2C01 2C02 2C03 2C04 2C06 2C07 2C08 2C09 2C10 2C11 2C12 2C13 2C14 2C15 2C16 2C17 2C18 2C19 2C22 2C23 2C24 2CC1 2CC4
    2D01 2D02 2D03 2D04 2D04A 2D06 2D07 2D08 2D09 2D10 2D11 2D14 2D15 2D16 2D17 2D18 2D19 2D20 2D21 2DC1""".split()
    arch = ifcopenshell.open(str(src / "Clinic_Architectural.ifc"))
    spaces = {x.Name: x for x in arch.by_type("IfcSpace")}
    for code, vav in [
        ("2D18", 84),
        ("2D19", 77),
        ("2D20", 78),
        ("2D21", 78),
        ("2C22", 109),
    ]:
        d = call("space/" + spaces[code].GlobalId)
        tags = {"CLINIC.F2." + code + "." + metric for metric in ["ELEC", "OCC"]}
        if code == "2C22":
            tags.add("CLINIC.F2.2C22.WATER")
        tags.add(f"CLINIC.F2.Z-VAV-{vav}.TEMP")
        assert d["focus"]["code"] == code and Counter(
            x["tag"] for x in d["series"]
        ) == Counter(tags)
        assert all(
            len(x["points"]) == 24 and all(r[2] == 60 for r in x["points"])
            for x in d["series"]
        )
    b = call("equip/AHU-02/impact")
    assert Counter(r["guid"] for r in b["rooms"]) == Counter(
        spaces[k].GlobalId for k in rooms
    )
    assert Counter(x["tag"] for x in b["zones"]) == Counter(
        f"CLINIC.F2.Z-VAV-{i}.TEMP" for i in range(55, 116)
    )
    assert [x["tag"] for x in b["zones"] if x["alert"]] == ["CLINIC.F2.Z-VAV-78.TEMP"]
    assert not any(x["alert"] for x in call("equip/AHU-01/impact")["zones"])
    close(b["zones"][0]["delta"], 3)
    assert all(
        len(z["points"]) == 30 and all(r[2] == 10 for r in z["points"])
        for z in b["zones"]
    )
    c = call("rules/night")
    assert Counter((a["spaceCode"], a["rule"]) for a in c["alerts"]) == Counter(
        [("1A03", "NIGHT_POWER"), ("2C22", "NIGHT_LEAK")]
    )
    assert Counter(a["status"] for a in c["results"]) == Counter(NORMAL=35, ALERT=2)
    for a in c["alerts"]:
        close(
            a["observed"] / a["baseline"] if a["baseline"] else a["observed"] * 8,
            2.5 if a["baseline"] else 0.288,
        )
    print("A B C checked · 81 rooms, 61 zones, 3 alerts")
    expected = json.loads((root / "checks/aliases.json").read_text())
    score = 0
    for k, v in expected.items():
        z = call("find?q=" + k)
        assert z["focus"]["code"] == v
        score += z["matches"][0]["code"] == v
    print("hybrid Top-1", score, "/ 20")
    assert score >= 18
    text = query(
        "select R.node_id from TEXT_SEARCH(TABLE ONT_NODE AS N,TEXT N.search_text,QUERY_TEXT '탕비실',FILTER(N.node_class='bot:Space'),TOP_K 3) R"
    )
    assert [1074] in text
    vec = query(
        "select R.node_id from VECTOR_SEARCH(TABLE ONT_NODE AS N,VECTOR N.embedding,QUERY_VECTOR TO_VECTOR(?,1024),SPACE 'bems-node-bge-m3',METRIC COSINE,MODE EXACT,FILTER(N.node_class='brick:AHU'),TOP_K 2) R",
        embed(["탕비실"]),
    )
    assert len(vec) == 2 and set(map(tuple, vec)) == set(
        map(tuple, query("select node_id from ont_node where node_class='brick:AHU'"))
    )
    call("ask", "사무실 사용량", 409)
    call("ask", "날씨 알려줘", 422)
    none = call("ask", "옥상 면적당 전력 순위")
    assert (
        none["answer"] == "비교 가능한 실 없음"
        and none["population"]["excludedByReason"]["noMeter"] == 6
    )
    assert call("ask", "탕비실 수도 사용량")["focus"]["code"] == "2C22"
    assert len(call("ask", "AHU-02 영향 범위")["rooms"]) == 81
    assert len(call("ask", "야간 누수 과소비")["alerts"]) == 2
    d = call("ask", "1층과 2층 중 면적당 전력이 가장 높은 공간은?")
    assert d["population"] == dict(
        totalRooms=263,
        eligibleRooms=31,
        excludedByReason=dict(noMeter=232, noArea=0, incomplete=0),
    )
    with zipfile.ZipFile(src / "Building_59.zip") as z:
        raw = pd.read_csv(
            z.open("Bldg59_clean data/ele.csv"), index_col=0, parse_dates=True
        )
    order = "2D18 2C07 2C08 2D11 1B10 2C22 1A07 2B01 1E11 2D20 2D21 1E29 2A02 1A03 1A05 1A06 2A03 2D09 2B19 1E05 1E28 2D19 2B8 1A04 1A08 2A04 2B7 1E04 1C15 1B06 2B9".split()
    ref = {}
    for prefix, col in [("1", "mels_S"), ("2", "mels_N")]:
        codes = [k for k in order if k.startswith(prefix)]
        area = {
            k: next(
                q.AreaValue
                for r in spaces[k].IsDefinedBy
                if r.is_a("IfcRelDefinesByProperties")
                and r.RelatingPropertyDefinition.is_a("IfcElementQuantity")
                for q in r.RelatingPropertyDefinition.Quantities
                if q.Name == "GSA BIM Area"
            )
            for k in codes
        }
        weights = {
            k: area[k] * [85, 90, 95, 100, 105, 110, 115][i % 7]
            for i, k in enumerate(codes)
        }
        series = raw[col]
        energy = series.loc["2019-02-12 12:00":"2019-02-13 11:45"].sum() / 4
        for k in codes:
            value = energy
            if k == "1A03":
                night = pd.Timestamp("2019-02-12 22:00")

                def total(t):
                    return series.loc[t : t + pd.Timedelta("7h45min")].sum() / 4

                value += 2.5 * sum(
                    total(night - pd.Timedelta(days=i)) for i in range(1, 8)
                ) / 7 - total(night)
            ref[k] = value * weights[k] / sum(weights.values()) / area[k]
    assert Counter(a["code"] for a in d["rank"]) == Counter(ref.keys())
    for a, v in zip(d["rank"], sorted(ref.values(), reverse=True)):
        close(a["eui"], ref[a["code"]])
        close(a["eui"], v)
    assert {a["code"] for a in d["rank"] if a["place"] == 1} == {"2D20", "2B8"}
    print(
        "D",
        d["answer"],
        "equal leaders",
        [k for k, v in ref.items() if math.isclose(v, max(ref.values()))],
    )
    print("pass")


if __name__ == "__main__":
    check()
