"""Compare the reference join with the supported split path on this snapshot."""

from checks.sql import template, time, query, call, close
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
    try:
        rows = query(recursive + join)
    except ValueError as error:
        if "MACHCLI-ERR-2362" not in str(error):
            raise
        print("BIM-003: recursive TAG join rejected (2362)")
    else:
        assert rows == expected
        print("BIM-003: recursive TAG join OK")


def check():
    check_cte()
    sync_rollups("BEMS_DATA")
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
        try:
            rows = query(template(key), args)
            print("combined", key, len(rows))
        except ValueError as e:
            assert "2362" in str(e), e
            print(key, "unsupported", round(1000 * (time.monotonic() - begin), 1), "ms")
    t = time.monotonic()
    impact = call("equip/AHU-02/impact")
    print("impact split", round(1000 * (time.monotonic() - t), 1), "ms")
    raw = np.load(data / "series.npz")
    for zone in impact["zones"]:
        values = raw[zone["tag"]][-1380:-1080].reshape(-1, 10).mean(axis=1)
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
    for ext in ["npy", "npz"]:
        opts = ",'array=annual'" if ext == "npz" else ""
        try:
            rows = query(
                f"""select mid,array_length(curve) from read('{data}/annual_2016.{ext}','format={ext}'{opts},
              'nan_as_null=true','project.mid=mid','type.mid=LONG','project.curve=curve','type.curve=DOUBLE[8784]') limit 1"""
            )
            print(ext, rows)
        except ValueError as e:
            print(ext, str(e).splitlines()[0][:110])
    print("split results matched")


if __name__ == "__main__":
    check()
