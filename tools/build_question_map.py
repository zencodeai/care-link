"""Generate document-qualified question aliases without changing stable model ids."""
import json
import pathlib


def generate(root: pathlib.Path, out: pathlib.Path) -> dict:
    nodes = [json.loads(path.read_text())
             for path in (root / "model" / "questions").glob("AQ-*.json")]
    nodes.sort(key=lambda node: int(node["id"].split("-")[1]))
    mapping = {
        f"{node['source']['doc']}:{node['source']['source_ref']}": node["id"]
        for node in nodes
    }
    if len(mapping) != len(nodes):
        raise ValueError("duplicate document-qualified source question")
    result = {"schema_version": "1.0.0", "source_to_model": mapping,
              "model_to_source": {node["id"]: f"{node['source']['doc']}:{node['source']['source_ref']}"
                                  for node in nodes},
              "unassigned_parameters": [{"id": node["id"], "owner": node["owner"],
                                         "needed_by": node["needed_by"]}
                                        for node in nodes
                                        if node["owner"] == "TBD" or node["needed_by"] == "TBD"]}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    root = pathlib.Path(__file__).resolve().parent.parent
    generate(root, root / "generated" / "traceability" / "question-references.json")
