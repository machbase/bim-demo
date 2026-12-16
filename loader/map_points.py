"""Build an auditable BOT/Brick graph and a common simulator point list."""

import csv
import json
from rdflib import Graph, Namespace, URIRef, RDF, Literal, BNode
from pyshacl import validate
from neo import root, data

classes = {
    "OCC": ("Occupancy", "occ"),
    "ELEC": ("Electric_Energy", "kWh"),
    "TEMP": ("Zone_Air_Temperature", "degC"),
    "WATER": ("Water_Flow", "m3"),
}
water_rooms = {"2C22", "1B10", "1E11", "2C08", "2C07", "1E04"}
demo = {"2C22", "2D18", "2D19", "2D20", "2D21", "1A03"}
ns = {
    "brick": Namespace("https://brickschema.org/schema/Brick#"),
    "bot": Namespace("https://w3id.org/bot#"),
    "ref": Namespace("https://brickschema.org/schema/Brick/ref#"),
}


def uri(curie):
    k, name = curie.split(":")
    return ns[k][name]


def graph():
    d = json.loads((data / "ifc.json").read_text())
    aliases = {
        r["code"]: r for r in csv.DictReader((root / "mapping/aliases.csv").open())
    }
    nodes = {n["id"]: n for n in d["nodes"]}
    links = d["edges"]
    selected = sorted(
        [
            n["code"]
            for n in nodes.values()
            if n["cls"] == "bot:Space" and "OFFICE" in n["label"] and n["floor"] != "RF"
        ]
    )[:23]

    def point(owner, metric):
        i = owner["id"]
        code = owner["code"]
        floor = owner.get("floor", code if code in ["F1", "F2"] else "F2")
        tag = f"CLINIC.{floor}.{code}.{metric}"
        if metric in ("WATER", "ELEC") and owner["cls"] != "brick:AHU":
            meter = 5000 + len(nodes)
            cls = "Electrical" if metric == "ELEC" else "Water"
            nodes[meter] = dict(
                id=meter,
                cls="brick:" + cls + "_Meter",
                code=code + "-" + metric,
                label=code + " " + cls + " meter",
                origin="SYNTH",
                iri="urn:clinic:meter:" + tag,
            )
            links.append([meter, "brick:meters", i, "SYNTH"])
            i = meter
        j = 10000 + len(nodes)
        kind, unit = classes[metric]
        nodes[j] = dict(
            id=j,
            cls="brick:" + kind + "_Sensor",
            code=code + "." + metric,
            label=code + " " + metric,
            tag=tag,
            unit=unit,
            origin="SYNTH",
            metric=metric,
            iri="urn:clinic:point:" + tag,
            owner=code,
            parent=nodes[i]["iri"],
            floor=floor,
        )
        links.append([i, "brick:hasPoint", j, "SYNTH"])

    for n in list(nodes.values()):
        a = aliases.get(n["code"], {})
        n["ko"] = a.get("label", n["code"])
        n["aliases"] = a.get("aliases", "").split("|") if a else []
        if n["cls"] == "brick:HVAC_Zone":
            rooms = [
                nodes[t]
                for s, p, t, _ in links
                if s == n["id"] and p == "brick:hasPart"
            ]
            n["floor"] = rooms[0]["floor"]
            point(n, "TEMP")
        elif (
            n["cls"] == "bot:Space" and n["code"] in set(selected) | water_rooms | demo
        ):
            point(n, "ELEC")
            point(n, "OCC")
            if n["code"] in water_rooms:
                point(n, "WATER")
        elif n["cls"] == "brick:AHU" or n["code"] in ["F1", "F2"]:
            if n["cls"] == "brick:AHU":
                n["floor"] = "F" + n["code"].split("-")[-1]
            point(n, "ELEC")
    assert len({n["iri"] for n in nodes.values()}) == len(nodes)
    assert len({tuple(e[:3]) for e in links}) == len(links)
    g = Graph()
    for k, v in ns.items():
        g.bind(k, v)
    for n in nodes.values():
        who = URIRef(n["iri"])
        g.add((who, RDF.type, uri(n["cls"])))
        if n.get("tag"):
            ref = BNode()
            g.add((who, ns["ref"].hasExternalReference, ref))
            g.add((ref, RDF.type, ns["ref"].TimeseriesReference))
            g.add((ref, ns["ref"].hasTimeseriesId, Literal(n["tag"])))
    for s, p, t, _ in links:
        g.add((URIRef(nodes[s]["iri"]), uri(p), URIRef(nodes[t]["iri"])))
    g.serialize(data / "clinic.ttl", format="turtle")
    ok, _, reason = validate(g, shacl_graph=str(root / "mapping/clinic.shacl.ttl"))
    if not ok:
        raise ValueError(reason[:1000])
    print("SHACL OK", len(nodes), len(links))
    with (data / "ontology_edges.csv").open("w") as f:
        csv.writer(f).writerows(
            [["source_id", "predicate", "target_id", "origin"]] + links
        )
    (data / "graph.json").write_text(
        json.dumps(dict(nodes=list(nodes.values()), edges=links), ensure_ascii=False)
    )


if __name__ == "__main__":
    graph()
