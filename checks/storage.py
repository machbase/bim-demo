"""Read-only cross-check of each minute and every tag at the fixed cutoff."""

import json
from loader.neo import query, data
import numpy as np

ref = np.load(data / "series.npz")
tags = query("SELECT tag_name FROM ONT_NODE WHERE tag_name IS NOT NULL")
assert set(ref.files) == {x[0] for x in tags} and len(tags) == len(ref.files)
assert not query(
    "SELECT node_id FROM ONT_NODE WHERE node_class LIKE '%Sensor' AND tag_name IS NULL"
)
total = 0
for i, key in enumerate(ref.files):
    count, distinct, lo, hi, v = query(
        "SELECT count(*),count(distinct time),min(time),max(time),sum(value) FROM BEMS_DATA WHERE name=? AND time<TO_DATE('2026-12-16 12:00:00')",
        [key],
    )[0]
    assert count == distinct == 43200 and (lo, hi) == (
        1794798000000000000,
        1797389940000000000,
    ), key
    assert np.isclose(v, np.sum(ref[key]), rtol=1e-6, atol=1e-6), (key, v)
    total += count
print("checked", len(tags), "tags", total, "rows, no missing tags or duplicate minutes")
