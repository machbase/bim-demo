"""Compare the reference join with the supported split path on this snapshot."""

from checks.sql import template, time, query, call, close
from loader.neo import data, root
import numpy as np


def check():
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
    for unit in ["'hour',1", "'min',10"]:
        rows = query(
            f"select name,rollup({unit},time) as tm,count(value) from bems_data where time>=to_date('2026-12-15 12:00:00') and time<to_date('2026-12-16 12:00:00') group by name,tm"
        )
        print(unit, len(set(a for a, b, c in rows)), len(rows))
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
