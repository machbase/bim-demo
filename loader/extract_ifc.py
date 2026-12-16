"""Clinic IFC2x3 → canonical graph. Keep HVAC placement distinct from air supply."""

from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import csv

import ifcopenshell as ifc
import ifcopenshell.geom as geom
from ifcopenshell.util import element, placement, unit
import numpy as np
from shapely import MultiPoint, Point, Polygon, union_all

SRC = Path(".cache/input")
OUT = Path(".cache/data")
OUT.mkdir(parents=True, exist_ok=True)
nodes, edges, layout = {}, set(), {}
settings = geom.settings()
settings.set("use-world-coords", True)


def node(i, cls, code, label, guid=None, origin="IFC", **kw):
    assert i not in nodes
    nodes[i] = dict(
        id=i,
        cls=cls,
        code=code,
        label=label,
        guid=guid,
        origin=origin,
        iri=f'urn:clinic:{cls.split(":")[1]}:{guid or code}',
        **kw,
    )


def edge(a, rel, b, origin="IFC"):
    edges.add((a, rel, b, origin))


def shape(space):
    geo = geom.create_shape(settings, space)
    v = np.array(geo.geometry.verts).reshape(-1, 3)
    f = np.array(geo.geometry.faces).reshape(-1, 3)
    triangles = [Polygon(v[idx, :2]) for idx in f]
    poly = union_all([p for p in triangles if p.area > 1e-7]).simplify(0.005)
    if poly.geom_type != "Polygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    return poly, float(v[:, 2].min()), float(np.ptp(v[:, 2]))


def normalize(name):
    return re.sub("[^A-Z0-9]", "", name.upper())


def convert():
    arch, hvac, duplex = [
        ifc.open(str(SRC / (n + ".ifc")))
        for n in ("Clinic_Architectural", "Clinic_HVAC", "Duplex")
    ]
    report = {
        "duplex": len(duplex.by_type("IfcSpace")),
        "hvac": len(hvac.by_type("IfcSpace")),
        "arch": len(arch.by_type("IfcSpace")),
        "area_scale": unit.calculate_unit_scale(arch, "AREAUNIT"),
        "length_scale": unit.calculate_unit_scale(arch),
    }
    print(report, flush=True)
    building = arch.by_type("IfcBuilding")[0]
    node(1, "bot:Building", "CLINIC", "Clinic", building.GlobalId)
    floors = {
        s.Name: i + 10
        for i, s in enumerate(
            sorted(arch.by_type("IfcBuildingStorey"), key=lambda x: x.Elevation)
        )
    }
    polys, by_code, by_guid = {}, defaultdict(list), {}
    for sp in arch.by_type("IfcSpace"):
        storey = element.get_aggregate(sp)
        floor = floors[storey.Name]
        code = {"First Floor": "F1", "Second Floor": "F2"}.get(storey.Name, "RF")
        if floor not in nodes:
            node(floor, "bot:Storey", code, storey.Name, storey.GlobalId)
            edge(1, "bot:hasStorey", floor)
        i = 1000 + len(layout)
        poly, z, height = shape(sp)
        area = (
            element.get_psets(sp, qtos_only=True)["GSA Space Areas"]["GSA BIM Area"]
            * report["area_scale"]
        )
        node(
            i,
            "bot:Space",
            sp.Name,
            sp.LongName or sp.Name,
            sp.GlobalId,
            area=area,
            floor=code,
        )
        edge(floor, "bot:hasSpace", i)
        by_code[code, normalize(sp.Name)].append(i)
        by_guid[sp.GlobalId] = i
        polys[i] = poly
        layout[i] = dict(
            id=i,
            ifc_guid=sp.GlobalId,
            storey=code,
            area=area,
            elevation=z,
            height=height,
            centroid=list(poly.centroid.coords)[0],
            outline=list(poly.exterior.coords),
            holes=[list(r.coords) for r in poly.interiors],
        )
    print("floors", floors, "rooms", len(polys), flush=True)

    def locate(pt, floor):
        found = sorted(
            (p.distance(pt), i) for i, p in polys.items() if nodes[i]["floor"] == floor
        )
        if (
            found
            and found[0][0] < 0.3
            and (len(found) == 1 or found[1][0] > found[0][0] + 1e-6)
        ):
            return found[0][1]

    matches, match_log = {}, []
    for sp in hvac.by_type("IfcSpace"):
        f = element.get_aggregate(sp)
        floor = {"First Floor": "F1", "Second Floor": "F2"}.get(f.Name, "RF")
        candidates = by_code[floor, normalize(sp.Name)]
        if sp.GlobalId in by_guid:
            key, method = by_guid[sp.GlobalId], "guid"
        elif len(candidates) == 1:
            key, method = candidates[0], "floor+code"
        else:
            key, method = locate(shape(sp)[0].representative_point(), floor), "geometry"
        matches[sp.id()] = key
        match_log.append(
            [sp.GlobalId, sp.Name, key, nodes[key]["code"] if key else "", method]
        )
    with (OUT / "space_match.csv").open("w") as dst:
        w = csv.writer(dst)
        w.writerow(["hvac_guid", "name", "node", "code", "method"])
        w.writerows(match_log)
    report["unmatched"] = [x[1] for x in match_log if not x[2]]
    report["match"] = dict(Counter(x[-1] for x in match_log if x[2]))
    equipment, locations = {}, {}
    for typ, cls in [
        ("IfcUnitaryEquipmentType", "AHU"),
        ("IfcAirTerminalBoxType", "VAV"),
        ("IfcAirTerminalType", "Terminal_Unit"),
    ]:
        for t in hvac.by_type(typ):
            for x in element.get_types(t):
                mark = (
                    element.get_psets(x).get("Identity Data", {}).get("Mark") or x.Tag
                )
                loc = element.get_container(x)
                room = matches.get(loc.id()) if loc else None
                if not room and loc:
                    floor = "F2" if loc.Name == "Second Floor" else "F1"
                    xy = placement.get_local_placement(x.ObjectPlacement)[
                        :2, 3
                    ] * unit.calculate_unit_scale(hvac)
                    room = locate(Point(xy), floor)
                i = 2000 + len(equipment)
                equipment[x.id()] = i
                node(
                    i,
                    "brick:" + cls,
                    mark if cls != "Terminal_Unit" else "T-" + x.Tag,
                    x.Name,
                    x.GlobalId,
                )
                if room:
                    edge(i, "brick:hasLocation", room, "DERIVED")
                    locations[i] = room
    ports = {
        r.RelatingPort.id(): r.RelatedElement.id()
        for r in hvac.by_type("IfcRelConnectsPortToElement")
    }
    graph = defaultdict(set)
    for r in hvac.by_type("IfcRelConnectsPorts"):
        a, b = r.RelatingPort, r.RelatedPort
        if a.FlowDirection == "SINK":
            a, b = b, a
        if a.FlowDirection == "SOURCE" and b.FlowDirection == "SINK":
            graph[ports[a.id()]].add(ports[b.id()])
    report["ports"] = len(ports)
    feeds = defaultdict(set)
    for start, i in equipment.items():
        cls = nodes[i]["cls"]
        if cls == "brick:Terminal_Unit":
            continue
        visited, todo = {start}, list(graph[start])
        while todo:
            v = todo.pop()
            if v in visited:
                continue
            visited.add(v)
            if v in equipment:
                j = equipment[v]
                if (cls, nodes[j]["cls"]) in [
                    ("brick:AHU", "brick:VAV"),
                    ("brick:VAV", "brick:Terminal_Unit"),
                ]:
                    edge(i, "brick:feeds", j, "DERIVED")
                    feeds[i].add(j)
            else:
                todo.extend(graph[v])
    supplied = defaultdict(set)
    for v in equipment.values():
        if nodes[v]["cls"] != "brick:VAV":
            continue
        z = v + 1000
        node(
            z,
            "brick:HVAC_Zone",
            "Z-" + nodes[v]["code"],
            "Zone " + nodes[v]["code"],
            origin="DERIVED",
        )
        edge(v, "brick:feeds", z, "DERIVED")
        for terminal in feeds[v]:
            if terminal in locations:
                supplied[v].add(locations[terminal])
                edge(z, "brick:hasPart", locations[terminal], "DERIVED")
    report["ahu"] = {}
    coverage = {}
    for a in equipment.values():
        if nodes[a]["cls"] != "brick:AHU":
            continue
        rooms = set()
        for v in feeds[a]:
            rooms.update(supplied[v])
            for r in supplied[v]:
                coverage.setdefault(nodes[r]["code"], []).append(
                    [nodes[a]["code"], nodes[v]["code"]]
                )
        report["ahu"][nodes[a]["code"]] = {"vav": len(feeds[a]), "rooms": len(rooms)}
    report["routes"] = {
        k: coverage.get(k, []) for k in ["1A03", "2C22", "2D18", "2D19", "2D20", "2D21"]
    }
    report["unplaced"] = [
        nodes[i]["code"] for i in equipment.values() if i not in locations
    ]
    report["empty_zones"] = [
        nodes[i]["code"]
        for i in equipment.values()
        if nodes[i]["cls"] == "brick:VAV" and not supplied[i]
    ]
    report["counts"] = dict(Counter(n["cls"] for n in nodes.values()))
    print(report)
    for name, obj in [
        ("ifc", dict(nodes=list(nodes.values()), edges=sorted(edges))),
        ("coverage", coverage),
        ("report", report),
        ("space_layout", list(layout.values())),
    ]:
        (OUT / (name + ".json")).write_text(
            json.dumps(obj, ensure_ascii=False, indent=1)
        )


if __name__ == "__main__":
    convert()
