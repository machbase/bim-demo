"""Initial load into a dedicated empty Neo. Stop on a partial dataset."""

import csv
import json
import sys
import numpy as np
from neo import data, embed, finish_batch, query, script, write
from prepare_b59 import CLOCK


def ontology(graph):
    nodes, edges = graph["nodes"], graph["edges"]
    terms = [
        n
        for n in nodes
        if n.get("aliases")
        or n["cls"] in ("bot:Space", "bot:Storey", "brick:AHU", "brick:VAV")
    ]
    for n in nodes:
        n["search"] = " ".join(
            [n["code"], n.get("ko", ""), *n.get("aliases", []), n["label"]]
        )
    with (data / "ontology_nodes.csv").open("w") as f:
        writer = csv.DictWriter(
            f, fieldnames=sorted(set().union(*(n.keys() for n in nodes)))
        )
        writer.writeheader()
        writer.writerows(nodes)
    cache = data / "embeddings.json"
    vectors = json.loads(cache.read_text()) if cache.exists() else {}
    pending = [n["search"] for n in terms if n["search"] not in vectors]
    for i in range(0, len(pending), 16):
        texts = pending[i : i + 16]
        vectors.update(zip(texts, embed(texts)))
        cache.write_text(json.dumps(vectors))
    ids = {r[0] for r in query("select node_id from ONT_NODE")}
    for n in nodes:
        if n["id"] in ids:
            continue
        params = [
            n.get(k)
            for k in (
                "id",
                "iri",
                "cls",
                "code",
                "label",
                "ko",
                "origin",
                "guid",
                "area",
                "tag",
                "unit",
                "source",
                "search",
            )
        ]
        expr = "NULL"
        if n["search"] in vectors:
            expr = "TO_VECTOR(?,1024)"
            params.append(vectors[n["search"]])
        query(
            "INSERT INTO ONT_NODE VALUES ("
            + ",".join("NULL" if v is None else "?" for v in params[:13])
            + ","
            + expr
            + ")",
            [v for v in params if v is not None],
        )
    existing = {r[0] for r in query("select edge_id from ONT_EDGE")}
    for i, edge in enumerate(edges, 1):
        if i not in existing:
            query("INSERT INTO ONT_EDGE VALUES (?,?,?,?,?)", [i] + edge)
    if not query("select * from m$sys_indexes where name='ONT_NODE_BM25'"):
        script("sql/03_search.sql")
    print("ontology", len(nodes), len(edges), len(terms))


def usage(graph):
    raw = np.load(data / "series.npz")
    clock = int(CLOCK.timestamp() * 1000)
    counts = dict(
        query(
            "select name,count(*) from BEMS_DATA where time<TO_DATE('2026-12-16 12:00:00') group by name"
        )
    )
    for i, p in enumerate(n for n in graph["nodes"] if n.get("tag")):
        key = p["tag"]
        series = raw[key]
        if key in counts:
            if counts[key] != len(series):
                raise ValueError("partial tag " + key)
            continue
        if i % 10 == 0:
            print("tag", i, key, flush=True)
        meta = ",".join(
            [p["cls"], p["owner"] if p["metric"] != "TEMP" else "", p["unit"]]
        )
        body = "".join(
            f"{key},{clock+j*60000},{v:.12g},{meta}\n" for j, v in enumerate(series)
        )
        write("BEMS_DATA", body)
    finish_batch("BEMS_DATA", sum(len(raw[key]) for key in raw.files))


if __name__ == "__main__":
    d = json.loads((data / "graph.json").read_text())
    if not query("select name from m$sys_tables where name='ONT_NODE'"):
        script("sql/01_ontology.sql")
    if not query("select name from m$sys_tables where name='BEMS_DATA'"):
        script("sql/02_tag.sql")
    if "usage" not in sys.argv:
        ontology(d)
    if "ontology" not in sys.argv:
        usage(d)
