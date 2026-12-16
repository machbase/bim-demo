"""Run isolated, disposable fixtures against the designated embedded engine."""

import re, time, uuid, math
from contextlib import contextmanager
from loader.neo import query, root, data, sync_rollups
from checks.clinic import call, close

prefix = "QA" + uuid.uuid4().hex[:7].upper()


def reject(q):
    try:
        query(q)
    except ValueError as e:
        return str(e).splitlines()[0]
    raise AssertionError(q[:100])


@contextmanager
def table(name, ddl):
    query(ddl.replace("@", name))
    try:
        yield
    finally:
        query(
            "drop table " + name + (" cascade" if "with rollup" in ddl.lower() else "")
        )


def template(key):
    return (
        re.sub("--.*", "", (root / f"sql/templates/{key}.sql").read_text())
        .strip()
        .rstrip(";")
    )


def paths():
    N = prefix + "N"
    E = prefix + "E"
    with table(
        N,
        "create transaction table @ (node_id long primary key,node_class varchar(80),tag_name varchar(80))",
    ), table(
        E,
        "create transaction table @ (edge_id long primary key,source_id long not null,predicate varchar(64) not null,target_id long not null)",
    ):
        query(f"create unique index {prefix}U on {E}(source_id,predicate,target_id)")

        def node(i, c, t=None):
            query(f"insert into {N} values(?,?,?)", [i, c, t or "-"])

        ids = iter(range(1, 100))

        def edge(a, p, b):
            query(f"insert into {E} values(?,?,?,?)", [next(ids), a, p, b])

        node(1, "bot:Building")
        node(2, "bot:Storey")
        edge(1, "bot:hasStorey", 2)
        node(20, "brick:Electrical_Meter")
        node(21, "brick:Electric_Energy_Sensor", "shared")
        edge(20, "brick:hasPoint", 21)
        node(22, "brick:HVAC_Zone")
        node(23, "brick:Zone_Air_Temperature_Sensor", "Z")
        edge(22, "brick:hasPoint", 23)
        for i in [1, 2]:
            r = 100 + i
            m = 200 + i
            p = 300 + i
            o = 400 + i
            node(r, "bot:Space")
            edge(2, "bot:hasSpace", r)
            node(m, "brick:Electrical_Meter")
            edge(m, "brick:meters", r)
            node(p, "brick:Electric_Energy_Sensor", "E" + str(i))
            edge(m, "brick:hasPoint", p)
            node(o, "brick:Occupancy_Sensor", "O" + str(i))
            edge(r, "brick:hasPoint", o)
            edge(20, "brick:meters", r)
            edge(22, "brick:hasPart", r)
        node(10, "brick:AHU")
        node(11, "brick:VAV")
        node(12, "brick:VAV")
        for a, b in [(10, 11), (10, 12), (11, 22), (12, 22), (11, 10)]:
            edge(a, "brick:feeds", b)
        node(25, "brick:Electrical_Meter")
        edge(25, "brick:meters", 101)
        edge(25, "brick:hasPoint", 301)
        reject(f"insert into {E} values(201,11,'brick:feeds',22)")
        reject(f"insert into {E} values(202,NULL,'brick:feeds',22)")
        assert query(
            f"select count(*) from {E} where source_id=11 and target_id=22"
        ) == [[1]]

        def run(key, p):
            return query(template(key).replace("ONT_NODE", N).replace("ONT_EDGE", E), p)

        for anchor, ids in [
            (1, [1, 2]),
            (2, [1, 2]),
            (101, [1]),
            (102, [2]),
            (20, []),
            (22, []),
            (999, []),
        ]:
            got = run("space_points", {"root_id": anchor})
            assert got == [
                [100 + i, t] for i in ids for t in ("E" + str(i), "O" + str(i), "Z")
            ], got
        assert run("impact", {"ahu_id": 10}) == [[22, "Z"]]
    print("P02 P06 P07 pass")


def sample():
    T = prefix + "T"
    with table(
        T,
        "create tag table @ (name varchar(50) primary key,time datetime basetime,value double summarized) with rollup",
    ):
        for tag, items in [
            ("A", [(0, 10), (3, 16), (7, 24), (8, 9)]),
            ("OTHER", [(0, 1)]),
            ("B", [(1, 0), (2, 3), (3, 3)]),
        ]:
            for h, v in items:
                query(
                    f"insert into {T} values('{tag}',to_date('2017-01-01 0{h}:00:00'),{v})"
                )
        for i in range(15):
            query(
                f"insert into {T} values('P',to_date('2017-01-01 00:{i:02}:00'),4.0/60.0)"
            )
        close(query(f"select sum(value) from {T} where name='P'")[0][0], 1)
        sync_rollups(T)
        hourly = query(
            f"select rollup('hour',1,time) as tm,count(value),sum(value) from {T} where name='P' group by tm"
        )
        assert len(hourly) == 1 and hourly[0][1] == 15, hourly
        close(hourly[0][2], 1)
        for policy in ["NULL", "0", "LINEAR MAX GAP 3h"]:
            t0 = "to_date('2017-01-01 00:00:00')"
            t1 = "to_date('2017-01-01 08:00:00')"
            q = f"""select name,time as bucket,max(value) as v from {T}
        where name in ('A','EMPTY') and time>={t0} and time<{t1}
        sample by 1h from {t0} to {t1} fill({policy}) expect keys('A','EMPTY') order by name,bucket"""
            r = query(q)
            v = [row[2] for row in r]
            assert len(v) == 16 and set(x[0] for x in r) == {"A", "EMPTY"}
            gap = 0 if policy == "0" else None
            assert v[:8] == [
                10,
                *([12, 14] if policy.startswith("LINEAR") else [gap, gap]),
                16,
                gap,
                gap,
                gap,
                24,
            ], v
            assert v[8:] == [gap] * 8, v
        assert query(
            f"select arg_max(tm,v),arg_min(tm,v),first_not_null(v),ksum(v) from (select time as tm,value as v from {T} where name='B' order by time) s"
        ) == [[1483203600000000000, 1483200000000000000, 0, 6]]
        for i, value in enumerate([1e16, 1, 1, -1e16]):
            query(
                f"insert into {T} values('SUM',to_date('2017-01-01 0{i}:00:00'),{value})"
            )
        close(
            query(f"select ksum(value) from {T} where name='SUM'")[0][0],
            math.fsum([1e16, 1, 1, -1e16]),
        )
    print("ET03 ET04 ET05 · 4 kW × 15 min pass")


def bounds():
    T = prefix + "A"
    path = data / (prefix + ".jsonl")
    with table(T, "create transaction table @ (curve double[8784])"):
        for n in [1024, 1025, 8760, 8784, 8785]:
            path.write_text('{"curve":[' + ",".join(["1"] * n) + "]}")
            q = f"insert into {T} select curve from read('{path}','format=jsonl','project.curve=curve','type.curve=DOUBLE[8784]')"
            if n > 8784:
                print(reject(q))
            else:
                query(q)
        path.unlink()
        assert query(f"select array_length(curve) as n from {T} order by n") == [
            [1024],
            [1025],
            [8760],
            [8784],
        ]
    assert query("select array_valid_mask([10,NULL,30])") == [["0x05"]]
    reject("select array_at([1,2,3],3)")
    for stride in [1, 24, 1]:
        q = "select array_length(array_slice(curve,cast(? as long),cast(? as long),cast(? as long))) from et_annual where curve_id=52016"
        assert query(q, [0, 7, stride]) == [[7]]
    print("ET06 ET07 bounds pass")


def live():
    tag = "CLINIC.F2.2C22.ELEC"
    latest = query(
        "select name,time from bems_data where name in (?,?) and time<to_date('2026-12-16 12:00:00') latest on time partition by name",
        [tag, "MISSING"],
    )
    assert latest == [[tag, 1797389940000000000]]
    r = query(
        "select name,count(*),count(distinct time),min(time),max(time) from bems_data where time>=to_date('2026-12-16 12:00:00') group by name"
    )
    assert len(r) == 187 and all(
        n == m
        and n >= 2
        and t == 1797390000000000000
        and u == t + 60000000000 * (n - 1)
        for k, n, m, t, u in r
    )
    d = call("live?tag=" + tag)
    points = d["points"]
    current = [x for x in d["ruleInput"]["inputs"] if x[0] == tag][0]
    assert current[1] == len([p for p in points if p[0][:13] == points[-1][0][:13]])
    close(current[2], sum(p[1] for p in points if p[0][:13] == points[-1][0][:13]))
    print("P04 P05 MQTT", len(r), len(points))


if __name__ == "__main__":
    paths()
    live()
    sample()
    bounds()
