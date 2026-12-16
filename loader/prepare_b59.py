"""Convert the complete winter window. Persist a deterministic per-minute reference for tests."""

import hashlib
import csv
import json
import zipfile
import numpy as np
import pandas as pd
from neo import data, src

START = pd.Timestamp("2019-01-14 12:00")
CLOCK = pd.Timestamp("2026-11-16 12:00", tz="Asia/Seoul")
N = 43200
ASOF = CLOCK + pd.Timedelta(days=30)


def convert():
    series = {}
    with zipfile.ZipFile(src / "Building_59.zip") as z:
        for table, minutes in [("ele", 15), ("occ", 1), ("zone_temp_interior", 10)]:
            raw = pd.read_csv(
                z.open("Bldg59_clean data/" + table + ".csv"),
                index_col=0,
                parse_dates=True,
            )
            pad = 30 if minutes == 1 else 0
            window = pd.date_range(
                START - pd.Timedelta(minutes=pad),
                periods=N // minutes + 2 * pad,
                freq=f"{minutes}min",
            )
            part = raw.loc[window]
            if table == "zone_temp_interior":
                # Interior logger readings are already on a Celsius scale (roughly 22 degrees).
                part = part.loc[:, (part.min() > 10) & (part.max() < 35)]
            part = part.dropna(axis=1)
            assert len(part) == len(window) and len(part.columns) > 0
            series[table] = {col: np.repeat(part[col].values, minutes) for col in part}
    d = json.loads((data / "graph.json").read_text())
    pts = [n for n in d["nodes"] if n.get("tag")]
    spaces = {n["code"]: n for n in d["nodes"] if n["cls"] == "bot:Space"}
    tags = {}
    temp = series["zone_temp_interior"]
    occ = series["occ"]
    ele = series["ele"]
    for p in pts:
        k = p["owner"]
        seed = int(hashlib.sha256(("clinic-1" + k).encode()).hexdigest()[:8], 16)
        if p["metric"] == "TEMP":
            col = list(temp)[seed % len(temp)]
            offset = (seed % 41 - 20) / 100
            tags[p["tag"]] = temp[col] + offset
            p["source"] = f"{col} + {offset} degC"
        if p["metric"] == "OCC":
            col = list(occ)[seed % 2]
            offset = seed % 61
            tags[p["tag"]] = (occ[col][offset : offset + N] > 0).astype(float)
            p["source"] = f"{col} + {offset-30}min >0"
    for floor, suffix in [("F1", "S"), ("F2", "N")]:
        rooms = [
            p
            for p in pts
            if p["floor"] == floor and p["metric"] == "ELEC" and p["owner"] in spaces
        ]
        weights = np.array(
            [
                spaces[p["owner"]]["area"] * (0.85 + (i % 7) * 0.05)
                for i, p in enumerate(rooms)
            ]
        )
        for p, w in zip(rooms, weights / weights.sum()):
            tags[p["tag"]] = ele["mels_" + suffix] / 60 * w
            p["source"] = f"mels_{suffix} * {w:.10f} /60"
        machine = next(
            p for p in pts if p["floor"] == floor and p["owner"].startswith("AHU-")
        )
        tags[machine["tag"]] = ele["hvac_" + suffix] / 60
        machine["source"] = "hvac_" + suffix + " /60"
    for p in pts:
        if p["metric"] == "WATER":
            occupied = tags[p["tag"].replace(".WATER", ".OCC")]
            tags[p["tag"]] = 0.0015 * occupied * (np.arange(N) % 17 == 0)
            p["source"] = "SYNTH OCC pulses"
    # Night ending on D, and previous seven complete nights.
    night = slice(N - 840, N - 360)
    for name in ["CLINIC.F1.1A03.OCC", "CLINIC.F2.2C22.OCC"]:
        tags[name][night] = 0
    tags["CLINIC.F2.2C22.WATER"][night] = 0.0006
    office = tags["CLINIC.F1.1A03.ELEC"]
    baseline = np.mean(
        [office[N - 840 - i * 1440 : N - 360 - i * 1440].mean() for i in range(1, 8)]
    )
    office[night] = 2.5 * baseline
    period = slice(N - 1380, N - 1080)
    paths = json.loads((data / "coverage.json").read_text())
    vavs = {v for links in paths.values() for a, v in links if a == "AHU-2"}
    others = [
        tags[p["tag"]][period]
        for p in pts
        if p["metric"] == "TEMP" and p["owner"][2:] in vavs and p["owner"] != "Z-VAV-78"
    ]
    tags["CLINIC.F2.Z-VAV-78.TEMP"][period] = np.mean(others, axis=0) + 3
    for p in pts:
        if p["owner"] in ["F1", "F2"]:
            tags[p["tag"]] = np.sum(
                [
                    tags[u["tag"]]
                    for u in pts
                    if u["metric"] == "ELEC"
                    and u["owner"] in spaces
                    and u["floor"] == p["owner"]
                ],
                axis=0,
            )
            p["source"] = "sum of room submeters"
    assert len(pts) == len(tags) and all(
        len(x) == N and np.isfinite(x).all() for x in tags.values()
    )
    np.savez_compressed(data / "series.npz", **tags)
    (data / "dataset.json").write_text(
        json.dumps(
            dict(
                window=str(START),
                asOf=ASOF.isoformat(),
                seed="clinic-1",
                channels=list(temp),
                count=len(tags),
                rows=N * len(tags),
                baseline=baseline * 60,
            ),
            indent=2,
        )
    )
    with (data / "point_list.csv").open("w") as out:
        w = csv.writer(out)
        w.writerow(
            [
                "point_id",
                "parent_iri",
                "brick_class",
                "tag_name",
                "unit",
                "source_series",
            ]
        )
        for p in pts:
            w.writerow([p[k] for k in ["id", "parent", "cls", "tag", "unit", "source"]])
    (data / "graph.json").write_text(json.dumps(d, ensure_ascii=False))
    print((data / "dataset.json").read_text())


if __name__ == "__main__":
    convert()
