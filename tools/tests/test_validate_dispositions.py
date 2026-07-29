#!/usr/bin/env python3
import copy
import json
import pathlib
import tempfile
import unittest

import sys

TOOLS = pathlib.Path(__file__).resolve().parents[1]
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import validate_dispositions  # noqa: E402


class DispositionValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name)
        for folder in (
            "decisions",
            "model/requirements",
            "model/elements",
            "model/invariants",
            "model/questions",
        ):
            (self.root / folder).mkdir(parents=True, exist_ok=True)
        schema = json.loads(
            (ROOT / "decisions" / "coverage-dispositions.schema.json").read_text()
        )
        self.write("decisions/coverage-dispositions.schema.json", schema)
        (self.root / "decisions" / "ADR-9-test.md").write_text("---\nid: ADR-9\n---\n")
        self.write("model/requirements/FR-A1.json", {"id": "FR-A1"})
        self.registry = {
            "schema_version": "1.0.0",
            "decision_ref": "ADR-9",
            "reviewed_at": "2026-07-29",
            "review_scope": "test review scope",
            "dispositions": [self.record()],
        }

    def tearDown(self):
        self.temp.cleanup()

    def record(self, **updates):
        record = {
            "requirement_id": "FR-A1",
            "disposition": "deferred",
            "rationale": "This requirement is intentionally deferred for a documented later-phase review.",
            "evidence": ["FRS §6.1", "ADR-9 test"],
            "owner": "Test Owner",
            "needed_by": "M9",
            "follow_up": "Complete the later-phase architecture review.",
            "question_refs": [],
        }
        record.update(updates)
        return record

    def write(self, relative, value):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))

    def validate(self):
        self.write("decisions/coverage-dispositions.json", self.registry)
        return validate_dispositions.validate(self.root)[0]

    def test_valid_unrealized_disposition(self):
        self.assertEqual(self.validate(), [])

    def test_duplicate_disposition_fails(self):
        self.registry["dispositions"].append(copy.deepcopy(self.registry["dispositions"][0]))
        self.assertTrue(any("[duplicate]" in error for error in self.validate()))

    def test_unknown_requirement_fails(self):
        self.registry["dispositions"][0]["requirement_id"] = "FR-A2"
        self.assertTrue(any("unknown requirement" in error for error in self.validate()))

    def test_missing_required_review_evidence_fails_schema(self):
        del self.registry["dispositions"][0]["owner"]
        self.assertTrue(any("[schema]" in error for error in self.validate()))

    def test_blocked_disposition_requires_valid_affecting_open_question(self):
        self.registry["dispositions"][0].update({
            "disposition": "blocked_by_open_question",
            "question_refs": ["AQ-1"],
        })
        self.write("model/questions/AQ-1.json", {
            "id": "AQ-1",
            "status": "closed",
            "affects": ["FR-A1"],
        })
        self.assertTrue(any("is not open" in error for error in self.validate()))

    def test_realized_missing_trace_requires_trace(self):
        self.registry["dispositions"][0]["disposition"] = "realized_missing_trace"
        self.assertTrue(any("no model trace exists" in error for error in self.validate()))

    def test_unrealized_disposition_rejects_existing_trace(self):
        self.write("model/elements/EL-ONE.json", {
            "id": "EL-ONE",
            "traces_to": ["FR-A1"],
        })
        self.assertTrue(any("but the requirement is now realized" in error
                            for error in self.validate()))

    def test_new_unrealized_requirement_is_unexplained(self):
        self.write("model/requirements/FR-A2.json", {"id": "FR-A2"})
        self.assertTrue(any("unexplained unrealized requirements" in error
                            for error in self.validate()))


if __name__ == "__main__":
    unittest.main()
