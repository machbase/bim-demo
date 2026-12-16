"""Convert BDG2 local calendar labels to a fixed clock and preserve missing values."""

import csv, json, zipfile
import pandas as pd
import numpy as np
from tree_validation import verify_tree
from neo import finish_batch, query, data, src, script, write


def convert():
    nodes = []

    def add(parent, kind, label, metric=""):
        i = len(nodes) + 1
        nodes.append([i, parent, kind, label, metric, f"BDG2.M{i}" if metric else ""])
        return i

    root = add(0, "ROOT", "전체")
    with zipfile.ZipFile(src / "bdg.zip") as z:

        def read(name, **kw):
            return pd.read_csv(
                z.open(next(f for f in z.namelist() if f.endswith("/" + name))), **kw
            )

        meta = read("metadata/metadata.csv")
        grid = pd.date_range("2016-01-01", "2017-12-31 23:00", freq="h")
        meters = {}
        for name in [
            "electricity",
            "gas",
            "water",
            "chilledwater",
            "hotwater",
            "solar",
        ]:
            wide = read(
                f"meters/cleaned/{name}_cleaned.csv",
                usecols=lambda s: s == "timestamp" or s.startswith(("Fox_", "Bobcat_")),
                index_col=0,
                parse_dates=True,
            )
            assert wide.index.equals(grid)
            meters[name] = wide
        curves = {}
        for site in ["Bobcat", "Fox"]:
            sid = add(root, "SITE", site)
            for usage, rows in meta[meta.site_id == site].groupby("primaryspaceusage"):
                uid = add(sid, "USE", usage)
                for _, row in rows.iterrows():
                    bid = add(uid, "BUILDING", row.building_id)
                    for k, d in meters.items():
                        exists = row.building_id in d
                        assert (row[k] == "Yes") == exists, (row.building_id, k)
                        if exists:
                            curves[add(bid, "METER", k, k)] = d[
                                row.building_id
                            ].to_numpy(float)
        assert len(curves) == 422 and sum(n[2] == "BUILDING" for n in nodes) == 173
    verify_tree(nodes)
    (data / "tree.json").write_text(json.dumps(nodes, ensure_ascii=False))
    with (data / "tree.csv").open("w") as f:
        w = csv.writer(f)
        w.writerow(["node_id", "parent_id", "kind", "label", "meter_kind", "tag_name"])
        w.writerows([[v if v != "" else "-" for v in n] for n in nodes])
    with (data / "axis.csv").open("w") as f:
        f.write("yr,slot_no\n")
        for year, size, start in [(2016, 8784, 0), (2017, 8760, 8784)]:
            for j in range(size):
                f.write(f"{year},{j}\n")
            rows = np.empty(
                len(curves), dtype=[("mid", "<i8"), ("curve", "<f8", (size,))]
            )
            rows["mid"] = list(curves)
            rows["curve"] = np.array(list(curves.values()))[:, start : start + size]
            assert not np.isinf(rows["curve"]).any()
            np.save(data / f"annual_{year}.npy", rows, allow_pickle=False)
            np.savez_compressed(data / f"annual_{year}.npz", annual=rows)
            # Long structured NumPy fields fail direct projection on this CI build.
            # Verify both media before converting the NPY records to JSONL.
            records = np.load(data / f"annual_{year}.npy", allow_pickle=False)
            with np.load(data / f"annual_{year}.npz", allow_pickle=False) as compressed:
                member = compressed["annual"]
                for field in ("mid", "curve"):
                    np.testing.assert_array_equal(records[field], member[field])
            with (data / f"annual_{year}.jsonl").open("w") as out:
                for mid, curve in records:
                    out.write(
                        json.dumps(dict(mid=int(mid), curve=curve.tolist())).replace(
                            "NaN", "null"
                        )
                        + "\n"
                    )
    return curves, grid


def load():
    curves, grid = convert()
    if not query("select name from m$sys_tables where name='ET_NODE'"):
        script("sql/energy_tree/schema.sql")
    for table, file in [("ET_NODE", "tree"), ("ET_AXIS", "axis")]:
        if not query("select count(*) from " + table)[0][0]:
            query(
                f"insert into {table} select * from read('{data}/{file}.csv','format=csv','header=true')"
            )
        print(table, query("select count(*) from " + table), flush=True)
    for y in [2016, 2017]:
        if not query(f"select count(*) from et_annual where yr={y}")[0][0]:
            query(f"""insert into et_annual select mid*10000+{y},mid,{y},curve
            from read('{data}/annual_{y}.jsonl','format=jsonl','project.mid=mid','type.mid=LONG',
                      'project.curve=curve','type.curve=DOUBLE[8784]')""")
        print(
            y,
            query(
                f"select count(*),min(array_length(curve)) from et_annual where yr={y}"
            ),
            flush=True,
        )
    times = grid.tz_localize("Asia/Seoul").asi8 // 1000000
    counts = dict(query("select name,count(*) from ET_USAGE group by name"))
    with (data / "usage.csv").open("w") as f:
        for mid, values in curves.items():
            name = f"BDG2.M{mid}"
            rows = [
                f"{name},{t},{v}\n" for t, v in zip(times, values) if np.isfinite(v)
            ]
            if not rows:
                continue
            body = "".join(rows)
            f.write(body)
            if name in counts:
                assert counts[name] == len(rows)
            else:
                write("ET_USAGE", body)
    finish_batch("ET_USAGE", sum(np.isfinite(v).sum() for v in curves.values()))


if __name__ == "__main__":
    load()
