#!/usr/bin/env python3
import copy
import json
import pathlib
import shutil
import tempfile
import unittest
from unittest import mock

import sys

TOOLS = pathlib.Path(__file__).resolve().parents[1]
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import build_invariant_tests  # noqa: E402
import run_invariant_tests  # noqa: E402


class InvariantSpecTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.invariants = build_invariant_tests.invariant_nodes(ROOT)
        cls.spec_doc = json.loads(
            (TOOLS / "invariant_test_specs.json").read_text()
        )

    def validate(self, spec_doc):
        return build_invariant_tests.validate_specs(ROOT, spec_doc, self.invariants)

    def test_repository_spec_is_valid_and_complete(self):
        self.assertEqual(self.validate(self.spec_doc), [])

    def test_changed_formal_predicate_invalidates_mapping(self):
        invariants = copy.deepcopy(self.invariants)
        invariants["INV-2"]["predicate"]["formal"] += " AND changed_obligation"
        errors = build_invariant_tests.validate_specs(ROOT, self.spec_doc, invariants)
        self.assertTrue(any("predicate mapping is out of date" in error for error in errors))

    def test_missing_invariant_spec_fails(self):
        spec_doc = copy.deepcopy(self.spec_doc)
        spec_doc["specs"].pop()
        self.assertTrue(any("missing invariant specs" in error
                            for error in self.validate(spec_doc)))

    def test_unknown_invariant_spec_fails(self):
        spec_doc = copy.deepcopy(self.spec_doc)
        spec_doc["specs"].append({
            "invariant_id": "INV-99",
            "strategy": "harness_specification",
            "coverage": "harness_required",
            "handler": None,
            "sources": [],
        })
        self.assertTrue(any("unknown invariant specs" in error
                            for error in self.validate(spec_doc)))

    def test_non_fully_expressible_cannot_claim_full_coverage(self):
        spec_doc = copy.deepcopy(self.spec_doc)
        inv1 = next(spec for spec in spec_doc["specs"]
                    if spec["invariant_id"] == "INV-1")
        inv1.update({"coverage": "full_executable_predicate", "handler": "unsupported"})
        self.assertTrue(any("cannot claim full coverage" in error
                            for error in self.validate(spec_doc)))

    def test_fully_expressible_requires_executable_coverage(self):
        spec_doc = copy.deepcopy(self.spec_doc)
        inv2 = next(spec for spec in spec_doc["specs"]
                    if spec["invariant_id"] == "INV-2")
        inv2.update({"coverage": "harness_required", "handler": None})
        self.assertTrue(any("must have executable coverage" in error
                            for error in self.validate(spec_doc)))

    def test_unsupported_handler_fails(self):
        spec_doc = copy.deepcopy(self.spec_doc)
        inv2 = next(spec for spec in spec_doc["specs"]
                    if spec["invariant_id"] == "INV-2")
        inv2["handler"] = "invented_semantics"
        self.assertTrue(any("unsupported handler" in error
                            for error in self.validate(spec_doc)))


class InvariantGenerationTests(unittest.TestCase):
    def test_generation_is_byte_deterministic(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            first_path, second_path = pathlib.Path(first), pathlib.Path(second)
            build_invariant_tests.generate(ROOT, first_path)
            build_invariant_tests.generate(ROOT, second_path)
            first_files = {
                path.relative_to(first_path).as_posix(): path.read_bytes()
                for path in first_path.rglob("*") if path.is_file()
            }
            second_files = {
                path.relative_to(second_path).as_posix(): path.read_bytes()
                for path in second_path.rglob("*") if path.is_file()
            }
        self.assertEqual(first_files, second_files)

    def test_all_fully_expressible_invariants_have_executable_tests(self):
        with tempfile.TemporaryDirectory() as tmp:
            index = build_invariant_tests.generate(ROOT, pathlib.Path(tmp))
        full = [entry for entry in index["invariants"]
                if entry["expressibility"] == "fully_expressible"]
        self.assertEqual(len(full), 8)
        self.assertTrue(all(entry["test_program"] for entry in full))
        self.assertTrue(all(entry["positive_cases"] and entry["negative_cases"]
                            for entry in full))

    def test_generation_rejects_missing_negative_cases(self):
        positive_only = [{"name": "only", "kind": "positive",
                          "expected": True, "payload": {}}]
        with tempfile.TemporaryDirectory() as tmp, \
             mock.patch.object(build_invariant_tests, "fixtures_for",
                               return_value=(positive_only, {})):
            with self.assertRaisesRegex(ValueError, "no negative case"):
                build_invariant_tests.generate(ROOT, pathlib.Path(tmp))

    def test_every_generated_negative_fixture_is_rejected(self):
        namespace = {}
        exec(build_invariant_tests.RUNTIME, namespace)
        evaluate = namespace["evaluate"]
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp)
            index = build_invariant_tests.generate(ROOT, out)
            for entry in index["invariants"]:
                if entry["test_program"] is None:
                    continue
                fixtures = json.loads((out / entry["invariant"] / "fixtures.json").read_text())
                context = fixtures.get("context", {})
                for item in fixtures["cases"]:
                    if item["kind"] != "negative":
                        continue
                    payload = dict(item["payload"])
                    if fixtures["handler"] == "coupled_metrics":
                        payload["required"] = context["required_companion_measures"]
                    if fixtures["handler"] == "audit_before_result":
                        payload["event_schema"] = context["audit_event_schema"]
                    self.assertFalse(
                        evaluate(fixtures["handler"], payload),
                        f"{entry['invariant']} negative mutation passed: {item['name']}",
                    )


class InvariantRunnerTests(unittest.TestCase):
    def make_root(self, destination):
        root = pathlib.Path(destination)
        (root / "model").mkdir()
        (root / "generated" / "tests").mkdir(parents=True)
        shutil.copytree(ROOT / "model" / "invariants", root / "model" / "invariants")
        shutil.copytree(ROOT / "generated" / "tests" / "invariants",
                        root / "generated" / "tests" / "invariants")
        return root

    def test_unexpected_test_directory_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_root(tmp)
            (root / "generated" / "tests" / "invariants" / "INV-99").mkdir()
            _, errors = run_invariant_tests.validate_index(root)
        self.assertTrue(any("directories mismatch" in error for error in errors))

    def test_failed_generated_predicate_propagates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_root(tmp)
            fixtures_path = root / "generated" / "tests" / "invariants" / "INV-2" / "fixtures.json"
            fixtures = json.loads(fixtures_path.read_text())
            fixtures["cases"][0]["expected"] = False
            fixtures_path.write_text(json.dumps(fixtures))
            _, errors = run_invariant_tests.run(root)
        self.assertTrue(any("generated test failed" in error for error in errors))

    def test_harness_entries_are_not_reported_as_passes(self):
        output, errors = run_invariant_tests.run(ROOT)
        self.assertEqual(errors, [])
        harness_ids = {
            line.split()[2]
            for line in output
            if line.startswith("[HARNESS REQUIRED]")
        }
        self.assertEqual(harness_ids, {
            "INV-1", "INV-3", "INV-5", "INV-8", "INV-9", "INV-13", "INV-14", "INV-16"
        })


if __name__ == "__main__":
    unittest.main()
