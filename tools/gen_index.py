import json, glob, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
inv = {json.loads(p.read_text())["id"]: json.loads(p.read_text())
       for p in ROOT.glob("model/invariants/INV-*.json")}
elem = {json.loads(p.read_text())["id"]: json.loads(p.read_text())
        for p in ROOT.glob("model/elements/*.json")}
order = lambda i: int(i.split("-")[1])
index = {
  "registry": "CARE-Link Phase One safety-invariant registry",
  "traces_to_documents": ["CARE-LINK-HLD-P1-001 v0.1 (INV source, §14.1)",
                          "CARE-LINK-SAD-001 v0.1", "CARE-LINK-FRS-001 v1.1"],
  "counts": {"invariants": len(inv), "elements": len(elem)},
  "invariants": []
}
for iid in sorted(inv, key=order):
    i = inv[iid]
    index["invariants"].append({
        "id": iid, "title": i["title"],
        "expressibility_class": i["expressibility"]["class"],
        "flagged": i["expressibility"]["flagged"],
        "participating_elements": i["participating_elements"],
        "traces_to": i["traces_to"],
        "gate_blocking": i["verification"].get("gate_blocking"),
        "open_parameters": i["verification"].get("open_parameters", []),
        "file": f"model/invariants/{iid}.json"
    })
pathlib.Path("model/invariants/index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False)+"\n")
print("index.json written")
