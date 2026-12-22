"""Regression checks for the original SQL and HTTP requests on the pinned build."""

import json

from checks.sql import template, time, query, call
from loader.neo import data, root, sync_rollups
import numpy as np


def check_buckets(raw):
    # Verify the engine directly. The UI can also merge 10-minute buckets.
    start = 1797303600000000000  # 2026-12-15 12:00 KST
    for unit, minutes in [("'hour',1", 60), ("'min',10", 10)]:
        rows = query(
            f"""SELECT name,ROLLUP({unit},time) AS tm,COUNT(value),SUM(value),MAX(value)
            FROM BEMS_DATA WHERE time>=TO_DATE('2026-12-15 12:00:00')
            AND time<TO_DATE('2026-12-16 12:00:00') GROUP BY name,tm"""
        )
        buckets = {
            (name, tm): (count, total, peak) for name, tm, count, total, peak in rows
        }
        assert len(rows) == len(buckets) == 187 * (1440 // minutes)
        for tag in raw.files:
            ref = raw[tag][-1440:].reshape(-1, minutes)
            actual = np.array(
                [
                    buckets[tag, start + i * minutes * 60_000_000_000]
                    for i in range(len(ref))
                ]
            )
            assert (actual[:, 0] == minutes).all(), tag
            np.testing.assert_allclose(
                actual[:, 1], ref.sum(axis=1), atol=1e-6, rtol=1e-6, err_msg=tag
            )
            np.testing.assert_allclose(
                actual[:, 2], ref.max(axis=1), atol=1e-6, rtol=1e-6, err_msg=tag
            )
        print(unit, len(raw.files), "tags", len(rows), "buckets checked")


def check_cte():
    # Same meter, same TAG join. Change only the way the scope is constructed.
    nested = """WITH r(i,tag) AS (
        WITH m AS (SELECT node_id,tag_name FROM ET_NODE WHERE parent_id=4)
        SELECT * FROM m
    ) """
    recursive = """WITH RECURSIVE r(i,tag) AS (
        SELECT node_id,tag_name FROM ET_NODE WHERE node_id=4
        UNION ALL
        SELECT n.node_id,n.tag_name FROM ET_NODE n,r WHERE n.parent_id=r.i
    ) """
    join = "SELECT COUNT(*) FROM r,ET_USAGE d WHERE r.tag=d.name AND r.i=5"
    expected = query("SELECT COUNT(*) FROM ET_USAGE WHERE name='BDG2.M5'")
    assert expected == [[12124]] and query(nested + join) == expected
    assert query(recursive + "SELECT i FROM r WHERE tag='BDG2.M5'") == [[5]]
    tx = "SELECT COUNT(*) FROM r,ET_NODE d WHERE r.tag=d.tag_name AND r.i=5"
    assert query(recursive + tx) == [[1]]
    assert query(
        "WITH b AS (" + recursive + "SELECT i FROM r) SELECT COUNT(*) FROM b"
    ) == [[5]]
    print("Nested CTE, nested recursion, recursive TRANSACTION join OK")
    assert query(recursive + join) == expected
    assert (
        query(
            recursive + "SELECT COUNT(*) FROM ET_USAGE WHERE name IN "
            "(SELECT tag FROM r WHERE i=5)"
        )
        == expected
    )
    assert query(
        recursive + "SELECT d.name FROM r,ET_USAGE d "
        "WHERE r.tag=d.name AND r.i=5 LIMIT 1"
    ) == [["BDG2.M5"]]
    print("BIM-003: recursive TAG join, IN, single row OK")


def check_arrays():
    # A successful scalar projection need not imply the array can cross HTTP.
    assert query("select [1,2,3]") == [[[1, 2, 3]]]
    assert query("select array_length(array_slice([1,2,3],?,?))", [0, 2]) == [[2]]
    for expr, source, expected in [
        ("array_slice([1,2,3],0,2)", "", [1, 2]),
        (
            "array_slice(curve,0,2)",
            " from et_annual where curve_id=52016",
            [71.0001, 71.5],
        ),
        (
            "curve",
            " from et_annual where curve_id=52016",
            np.load(data / "annual_2016.npy")["curve"][0],
        ),
    ]:
        scalar = query(
            f"select array_length({expr}),array_at({expr},0),array_at({expr},1)"
            + source
        )
        assert scalar == [[len(expected), *expected[:2]]]
        try:
            rows = query(f"select {expr}" + source)
        except ValueError as e:
            if "invalid ARRAY payload size" not in str(e):
                raise
            print("BIM-010 OPEN:", expr, str(e).splitlines()[0])
        else:
            np.testing.assert_allclose(
                np.array(rows[0][0], float),
                expected,
                equal_nan=True,
                rtol=1e-6,
                atol=1e-6,
            )
            print("BIM-010 OK:", expr)
    for value in ("KSUM(value)", "CAST(KSUM(value) AS DOUBLE)"):
        rows = query(
            f"""SELECT ARG_MAX(bucket,v),ARG_MIN(bucket,v),FIRST_NOT_NULL(v),KSUM(v)
            FROM (SELECT time AS bucket,{value} AS v,COUNT(*) AS n FROM ET_USAGE
            WHERE name='BDG2.M5' AND time>=TO_DATE('2017-01-01 00:00:00')
            AND time<TO_DATE('2017-01-08 00:00:00') GROUP BY time ORDER BY bucket) hours
            WHERE n=1"""
        )
        assert rows[0][:2] == [1483340400000000000, 1483380000000000000]
        np.testing.assert_allclose(
            rows[0][2:], [50.75, 2891.7498], atol=1e-6, rtol=1e-6
        )
    print("BIM-006: direct binds and KSUM to ARG_MAX OK")


def check_files():
    nodes = json.loads((data / "tree.json").read_text())
    assert query("SELECT * FROM ET_NODE ORDER BY node_id") == nodes
    print("BIM-008: all 618 CSV nodes including empty fields OK")
    for year in [2016, 2017]:
        ref = np.load(data / f"annual_{year}.npy")
        for ext in ["npy", "npz"]:
            opts = ",'array=annual'" if ext == "npz" else ""
            rows = query(
                f"""select mid,array_length(curve),array_valid_mask(curve),array_at(curve,0)
                from read('{data}/annual_{year}.{ext}','format={ext}'{opts},
                'nan_as_null=true','project.mid=mid','type.mid=LONG',
                'project.curve=curve','type.curve=DOUBLE[8784]') order by mid"""
            )
            assert len(rows) == len(ref) == 422
            for (mid, size, mask, v), (key, a) in zip(rows, ref):
                assert mid == key and size == len(a)
                assert (
                    bytes.fromhex(mask[2:])
                    == np.packbits(np.isfinite(a), bitorder="little").tobytes()
                )
                if np.isnan(a[0]):
                    assert v is None
                else:
                    np.testing.assert_allclose(v, a[0], atol=1e-6, rtol=1e-6)
            print(
                "BIM-005:", year, ext, len(rows), "IDs, lengths, masks, first values OK"
            )


def check():
    check_cte()
    sync_rollups("BEMS_DATA")
    combined = {}
    for key, args in [
        (
            "impact_join",
            dict(
                ahu_id=2000, from_ts="2026-12-15 13:00:00", to_ts="2026-12-15 18:00:00"
            ),
        ),
        (
            "tree",
            dict(
                root_id=1,
                meter_kind="electricity",
                t0="2017-01-01 00:00:00",
                t1="2017-01-02 00:00:00",
            ),
        ),
    ]:
        begin = time.monotonic()
        sql = template(key)
        rows = query(sql, args)
        print(
            "combined",
            key,
            len(rows),
            round(1000 * (time.monotonic() - begin), 1),
            "ms",
        )
        for name, value in args.items():
            sql = sql.replace(":" + name, repr(value))
        assert query(sql) == rows
        combined[key] = rows
    nodes = json.loads((data / "tree.json").read_text())
    meters = {n[0] for n in nodes if n[4] == "electricity"}
    curves = np.load(data / "annual_2017.npy")
    grid = np.array([a[:24] for mid, a in curves if mid in meters])
    assert grid.shape == (172, 24)
    tree = combined["tree"]
    assert [r[0] for r in tree] == [
        1483196400000000000 + i * 3600000000000 for i in range(24)
    ]
    assert [r[2] for r in tree] == np.isfinite(grid).sum(axis=0).tolist()
    np.testing.assert_allclose(
        [r[1] for r in tree], np.nansum(grid, axis=0), rtol=1e-6, atol=1e-6
    )
    zones = {(z, t): v for z, t, v in combined["impact_join"]}
    assert len(zones) == len(combined["impact_join"]) == 1830
    t = time.monotonic()
    impact = call("equip/AHU-02/impact")
    print("impact split", round(1000 * (time.monotonic() - t), 1), "ms")
    raw = np.load(data / "series.npz")
    for zone in impact["zones"]:
        values = raw[zone["tag"]][-1380:-1080].reshape(-1, 10).mean(axis=1)
        joint = [
            zones[zone["id"], 1797307200000000000 + i * 600000000000] for i in range(30)
        ]
        np.testing.assert_allclose(joint, values, rtol=1e-6, atol=1e-6)
        np.testing.assert_allclose(
            [p[1] for p in zone["points"]], values, rtol=1e-6, atol=1e-6
        )
    check_buckets(raw)
    for floor in ["3eM8WbY_59RR5TDWs3wwJP", "3eM8WbY_59RR5TDWs3wwJN"]:
        for s in call("space/" + floor)["series"]:
            assert len(s["points"]) == 24
            ref = raw[s["tag"]][-1440:].reshape(-1, 60)
            agg = {"OCC": np.max, "TEMP": np.mean, "ELEC": np.sum, "WATER": np.sum}[
                s["metric"]
            ]
            np.testing.assert_allclose(
                [p[1] for p in s["points"]], agg(ref, axis=1), rtol=1e-6, atol=1e-6
            )
    print("BIM-003: both combined results and split temperatures matched")
    check_arrays()
    check_files()


if __name__ == "__main__":
    check()
