"""Rebuild the virtual month and replay it into an isolated temporary TAG table."""

import json, sys, time
import numpy as np
from loader.neo import data, root, query, write
from checks.sql import table, prefix
from checks.clinic import close, call

sys.path.insert(0, str(root / "loader"))
from prepare_b59 import convert


def run():
    before = dict(np.load(data / "series.npz"))
    convert()
    after = dict(np.load(data / "series.npz"))
    assert before.keys() == after.keys()
    for k in before:
        np.testing.assert_array_equal(after[k], before[k])
    tmp = prefix + "REPLAY"
    with table(
        tmp,
        "create tag table @ (name varchar(80) primary key,time datetime basetime,value double summarized)",
    ):
        for key, values in after.items():
            write(
                tmp,
                "".join(
                    f"{key},{1794798000000+i*60000},{v:.12g}\n"
                    for i, v in enumerate(values)
                ),
            )
        for _ in range(30):
            if query("select count(*) from " + tmp) == [[8078400]]:
                break
            time.sleep(1)
        else:
            raise ValueError("append incomplete")
        summary = "select name,count(*),min(time),max(time),sum(value) from "
        orig = query(
            summary
            + "BEMS_DATA where time<to_date('2026-12-16 12:00:00') group by name order by name"
        )
        check = query(summary + tmp + " group by name order by name")
        assert len(check) == len(orig) == 187
        for x, y in zip(orig, check):
            assert x[:-1] == y[:-1]
            close(x[-1], y[-1])
    print("same seed · all arrays identical · 8078400 replayed")


if __name__ == "__main__":
    run()
