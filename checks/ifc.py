"""Check counts and the exact application of the IFC identity rules."""

import json
import ifcopenshell
from ifcopenshell.util.unit import calculate_unit_scale
from loader.neo import src, data, query
from collections import Counter

report = json.loads((data / "report.json").read_text())
for file, count, scale in [
    ("Duplex", 21, 1),
    ("Clinic_Architectural", 269, 1),
    ("Clinic_HVAC", 263, 0.001),
]:
    model = ifcopenshell.open(str(src / (file + ".ifc")))
    print(
        file,
        len(model.by_type("IfcSpace")),
        calculate_unit_scale(model),
        calculate_unit_scale(model, "AREAUNIT"),
    )
    assert len(model.by_type("IfcSpace")) == count
    if file != "Duplex":
        assert calculate_unit_scale(model) == scale
    if file == "Clinic_Architectural":
        guids = {sp.GlobalId for sp in model.by_type("IfcSpace")}
        layout = json.loads((data / "space_layout.json").read_text())
        assert len(layout) == 269 and guids == {s["ifc_guid"] for s in layout}
        assert guids == {
            r[0]
            for r in query("select ifc_guid from ont_node where node_class='bot:Space'")
        }
assert report["match"] == {"geometry": 7, "floor+code": 254}
assert sorted(report["unmatched"]) == ["3R05", "3R06"]
assert not report["empty_zones"] and not report["unplaced"]
assert report["routes"] == {
    k: [["AHU-" + k[0], "VAV-" + str(v)]]
    for k, v in [
        ("1A03", 11),
        ("2D18", 84),
        ("2D19", 77),
        ("2D20", 78),
        ("2D21", 78),
        ("2C22", 109),
    ]
}
print("all IFC routes checked")

# Independent cross-check: reverse upstream links from the actual terminal
# containers rather than traversing downstream from the two supply units.
from collections import defaultdict
from ifcopenshell.util import element
from checks.clinic import call

parents = defaultdict(set)
for rel in model.by_type("IfcRelConnectsPorts"):
    a, b = rel.RelatingPort, rel.RelatedPort
    if a.FlowDirection == "SINK":
        a, b = b, a
    if a.FlowDirection == "SOURCE" and b.FlowDirection == "SINK":
        parents[b.ContainedIn[0].RelatedElement].add(a.ContainedIn[0].RelatedElement)


def marks(cls):
    return {
        obj: element.get_pset(obj, "Identity Data", "Mark")
        for t in model.by_type(cls)
        for obj in element.get_types(t)
    }


vavs = marks("IfcAirTerminalBoxType")
units = marks("IfcUnitaryEquipmentType")


def upstream(obj, targets):
    found = set()
    todo = [obj]
    visited = set()
    while todo:
        nxt = todo.pop()
        if nxt in visited:
            continue
        visited.add(nxt)
        if nxt in targets:
            found.add(nxt)
        else:
            todo.extend(parents[nxt])
    return found


mapping = {
    "SCC3": "2CC3",
    "SC01": "2C01",
    "SC05": "2C05",
    "1ES2": "1BS2",
    "1E15gs": "1E15-A",
    "S100": "1F01",
    "E1R": "E1",
}
zones = defaultdict(set)
for t in model.by_type("IfcAirTerminalType"):
    for air in element.get_types(t):
        room = element.get_container(air)
        code = room.Name
        if air.Tag in ["583846", "583855", "583864"]:
            code = "1AC1"
        for v in upstream(air, vavs):
            for a in upstream(v, units):
                zones[units[a], vavs[v]].add(mapping.get(code, code))
for name in ["AHU-1", "AHU-2"]:
    response = call("equip/" + name + "/impact")
    actual = {s["id"]: s["code"] for s in response["rooms"]}
    assert len(response["zones"]) == sum(k[0] == name for k in zones)
    for z in response["zones"]:
        expected = zones[name, z["tag"].split(".")[2][2:]]
        assert {actual[n] for n in z["rooms"]} == expected, (
            z["tag"],
            expected,
            {actual[n] for n in z["rooms"]},
        )
print("reverse IFC reachability pass", len(zones))
