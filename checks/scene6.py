"""6장 실습. 그래프 이웃, 급기 경로 역추적, 공조기별 영향 범위를 교차 확인한다."""

import math

import requests

from loader.neo import query, root, url


def get(path):
    response = requests.get(f"{url}/web/services/bems/api/{path}", timeout=30)
    response.raise_for_status()
    return response.json()


def main():
    for depth, expected in [(1, (5, 4)), (2, (18, 23))]:
        graph = get(f"graph?focus=3026&depth={depth}")["data"]
        counts = len(graph["nodes"]), len(graph["edges"])
        assert counts == expected
        print(f"depth={depth}   nodes={counts[0]}   edges={counts[1]}")
        if depth == 1:
            assert {tuple(e[:3]) for e in graph["edges"]} == {
                (2026, "brick:feeds", 3026),
                (3026, "brick:hasPart", 1106),
                (3026, "brick:hasPart", 1107),
                (3026, "brick:hasPoint", 11080),
            }

    upstream = (root / "sql/templates/upstream.sql").read_text()
    for code, expected in [
        ("2D20", ["Z-VAV-78", "VAV-78", "AHU-2"]),
        ("2D21", ["Z-VAV-78", "VAV-78", "AHU-2"]),
        ("2D18", ["Z-VAV-84", "VAV-84", "AHU-2"]),
        ("1A03", ["Z-VAV-11", "VAV-11", "AHU-1"]),
        ("F2", []),
    ]:
        rows = query(upstream, [code])
        assert [(d, c) for d, _, c in rows] == list(enumerate(expected))
        if code == "2D20":
            assert [row[1] for row in rows] == [3026, 2026, 2000]
        if rows:
            print(code, " / ", "  →  ".join(r[2] for r in rows))

    result = get("equip/AHU-02/impact")
    data = result["data"]
    assert len(data["rooms"]) == len({r["id"] for r in data["rooms"]}) == 81
    assert len(data["zones"]) == len({z["tag"] for z in data["zones"]}) == 61
    assert [step["rows"] for step in result["trace"]] == [61, 1830]
    (alert,) = [z for z in data["zones"] if z["alert"]]
    assert alert["id"] == 3026 and set(alert["rooms"]) == {1106, 1107}
    assert alert["tag"] == "CLINIC.F2.Z-VAV-78.TEMP"
    assert math.isclose(alert["delta"], 3, abs_tol=1e-6, rel_tol=1e-6)
    print(f"AHU-02   {len(data['zones'])}구역   {len(data['rooms'])}실")
    print(alert["tag"], f"{alert['delta']:+.1f} °C")


if __name__ == "__main__":
    main()
