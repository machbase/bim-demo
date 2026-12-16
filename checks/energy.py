import zipfile, math, time
import numpy as np
import pandas as pd
import requests
from checks.clinic import call, close
from checks.sql import reject
from loader.neo import query, data, src, url, root
import json

nodes = json.loads((data / "tree.json").read_text())
from loader.tree_validation import verify_tree


def run():
    verify_tree(nodes)
    try:
        verify_tree([[1, 2], [2, 1]])
    except ValueError:
        pass
    else:
        raise AssertionError("cycle")
    with zipfile.ZipFile(src / "bdg.zip") as z:
        raw = pd.read_csv(
            z.open(
                next(f for f in z.namelist() if f.endswith("/electricity_cleaned.csv"))
            ),
            index_col=0,
        )
        meta = pd.read_csv(
            z.open(
                next(f for f in z.namelist() if f.endswith("/metadata/metadata.csv"))
            )
        )
    cols = meta[meta.site_id.isin(["Bobcat", "Fox"]) & (meta.electricity == "Yes")]
    raw = raw.loc[:, cols.building_id]
    assert raw.shape == (17544, 172)
    tags = {nodes[n[1] - 1][3]: n[5] for n in nodes if n[4] == "electricity"}
    assert set(tags) == set(cols.building_id)
    counts = {
        k: (n, m, v)
        for k, n, m, v in query(
            "select name,count(*),count(distinct time),ksum(value) from et_usage group by name"
        )
    }
    assert sum(v[0] for v in counts.values()) == 6942045
    for name, tag in tags.items():
        n, m, v = counts.get(tag, (0, 0, 0))
        assert n == m == raw[name].count()
        close(v, raw[name].sum())
    assert query(
        "select yr,count(*),min(array_length(curve)),max(array_length(curve)) from et_annual group by yr order by yr"
    ) == [[2016, 422, 8784, 8784], [2017, 422, 8760, 8760]]
    csv_rows = query(
        f"select c1,count(*),ksum(c3) from read('{data}/usage.csv','format=csv','header=false') group by c1"
    )
    assert len(csv_rows) == len(counts)
    totals = {n[5]: [0, 0.0] for n in nodes if n[2] == "METER"}
    for tag, n, amount in csv_rows:
        assert n == counts[tag][0] == counts[tag][1]
        close(amount, counts[tag][2])
    for yr in [2016, 2017]:
        npy = np.load(data / f"annual_{yr}.npy")
        npz = np.load(data / f"annual_{yr}.npz")["annual"]
        np.testing.assert_array_equal(npy["mid"], npz["mid"])
        np.testing.assert_array_equal(npy["curve"], npz["curve"])
        for n, arr in npy:
            tag = nodes[n - 1][5]
            totals[tag][0] += int(np.isfinite(arr).sum())
            totals[tag][1] += np.nansum(arr)
    assert len(totals) == 422
    for tag, (n, v) in totals.items():
        cnt, distinct, total = counts.get(tag, (0, 0, 0))
        assert n == cnt == distinct
        close(v, total)
    print("422 meters · CSV, NPY, NPZ, TAG totals pass")
    fox = next(n[0] for n in nodes if n[1] == 163 and n[3] == "Education")
    for node in [1, 2, 3, 4, 5, 163, fox]:
        group = cols
        if node != 1:
            group = group[group.site_id == ("Fox" if node >= 163 else "Bobcat")]
        if node in (3, fox):
            group = group[group.primaryspaceusage == "Education"]
        if node in (4, 5):
            group = group[group.building_id == "Bobcat_education_Miki"]
        expected = raw.loc[
            "2017-01-01 00:00:00":"2017-01-07 23:00:00", group.building_id
        ]
        begin = time.monotonic()
        r = call(f"energy/usage?nodeId={node}&count=168")
        assert set(r["keys"]) == {tags[k] for k in group.building_id}
        assert len(r["slots"]) == 168
        for slot, (t, row) in zip(r["slots"], expected.iterrows()):
            assert t == slot[0] and slot[2] == row.count(), (t, slot)
            if not row.count():
                assert slot[1] is None
            else:
                close(slot[1], row.sum())
        close(r["total"], expected.sum().sum())
        print(node, len(r["keys"]), r["total"], round(time.monotonic() - begin, 3))
    for yr, n in [(2016, 8784), (2017, 8760)]:
        ref = raw.loc[raw.index.str.startswith(str(yr)), "Bobcat_education_Miki"].values
        for start, count, stride in [(0, n, 1), (0, 7, 24), (n - 1, 1, 1)]:
            d = call(
                f"energy/curve?meterId=5&year={yr}&start={start}&count={count}&stride={stride}"
            )
            assert d["length"] == n and d["size"] == count
            vals = ref[start : start + count * stride : stride]
            np.testing.assert_allclose(
                np.array(d["values"], float)[:, 1],
                vals,
                rtol=1e-6,
                atol=1e-6,
                equal_nan=True,
            )
            assert (
                d["mask"] == np.packbits(np.isfinite(vals), bitorder="little").tolist()
            )
        for ext in ["npy", "npz"]:
            resp = requests.post(
                url + "/web/services/bems/api/energy/export",
                json=dict(meterId=5, year=yr, format=ext),
                timeout=60,
            ).json()
            d = resp["data"]
            assert d and d["rows"] == n and d["valid"] == np.isfinite(ref).sum(), resp[
                "error"
            ]
            close(d["total"], np.nansum(ref))
            path = root / ".cache/run/files/bim-demo/web/download" / d["file"]
            x = np.load(path, allow_pickle=False)
            np.testing.assert_array_equal(x["slot_no"], np.arange(n))
            np.testing.assert_allclose(
                x["v"], ref, rtol=1e-6, atol=1e-6, equal_nan=True
            )
            assert np.all(x["meter_id"] == 5) and np.all(x["yr"] == yr)
            if ext == "npz":
                reject(f"select * from read('{path}','format=npz','array=absent')")
            reject(f"copy (select 1 as x) to file '{path}' format {ext}")
            path.unlink()
    print("Energy Tree pass")


if __name__ == "__main__":
    run()
