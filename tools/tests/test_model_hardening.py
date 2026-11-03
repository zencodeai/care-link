"""Adversarial model mutations must fail the repository validators."""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]


class ModelHardeningTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="care-link-model-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = pathlib.Path(self.temporary.name)
        for name in ("model", "tools", "docs", "decisions"):
            shutil.copytree(ROOT / name, self.root / name,
                            ignore=shutil.ignore_patterns("__pycache__"))

    def mutate(self, relative, change):
        path = self.root / relative
        node = json.loads(path.read_text())
        change(node)
        path.write_text(json.dumps(node))

    def assert_blocked(self, script, text):
        args = [sys.executable, str(self.root / "tools" / script)]
        if script in {"validate_authority.py", "coverage_report.py"}:
            args.append("--no-write")
        result = subprocess.run(args, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn(text, result.stdout + result.stderr)

    def test_disposer_cannot_delegate_to_proposer(self):
        self.mutate("model/elements/EL-PDP.json",
                    lambda n: n["consumes"].append("EL-RT"))
        self.assert_blocked("validate_authority.py", "not permitted")

    def test_observer_cannot_influence_runtime(self):
        self.mutate("model/elements/EL-AUDIT.json",
                    lambda n: n["consumes"].append("EL-PDP"))
        self.assert_blocked("validate_authority.py", "not permitted")

    def test_authority_role_cannot_be_silently_removed(self):
        self.mutate("model/elements/EL-GUARD.json",
                    lambda n: n.pop("authority_class"))
        self.assert_blocked("validate_authority.py", "unclassed")

    def test_unclassed_node_cannot_originate_authority_edges(self):
        self.mutate("model/elements/EL-LEDGER.json",
                    lambda n: n.update(consumes=["EL-BROKER"]))
        self.assert_blocked("validate_authority.py", "unclassed")

    def test_fallback_cannot_depend_even_on_observer(self):
        self.mutate("model/elements/EL-STATIC.json",
                    lambda n: n["consumes"].append("EL-AUDIT"))
        self.assert_blocked("validate_authority.py", "must depend on nothing")

    def test_person_data_cannot_be_real(self):
        self.mutate("model/data/DC-SESSION.json",
                    lambda n: n.update(population="real"))
        self.assert_blocked("validate_data.py", "synthetic")

    def test_person_data_cannot_be_exempted_as_reference_data(self):
        self.mutate("model/data/DC-PID.json",
                    lambda n: n.update(population="n/a"))
        self.assert_blocked("validate_data.py", "synthetic")

    def test_retention_question_must_exist(self):
        self.mutate("model/data/DC-SESSION.json",
                    lambda n: n["retention"].update(question_refs=["Q-999"]))
        self.assert_blocked("validate_data.py", "Q-999")

    def test_prohibited_top_level_triage_attribute_is_rejected(self):
        self.mutate("model/data/DC-TRIAGE-FEATURES.json",
                    lambda n: n["attributes"].append(
                        {"name": "criminal_history", "type": "string", "optional": True}))
        self.assert_blocked("validate_data.py", "criminal_history")

    def test_triage_placeholder_cannot_be_reopened_to_arbitrary_features(self):
        self.mutate("model/data/DC-TRIAGE-FEATURES.json",
                    lambda n: n["attributes"][0].update(type="object"))
        self.assert_blocked("validate_data.py", "open or untyped")

    def test_contract_participant_must_declare_its_exact_version(self):
        self.mutate("model/elements/EL-RT.json", lambda n: n.update(interfaces=[]))
        self.assert_blocked("validate_contracts.py", "versioned interface")

    def test_nonexistent_risk_reference_is_not_resolved_by_its_prefix(self):
        self.mutate("model/elements/EL-BROKER.json",
                    lambda n: n["traces_to"].append("R-999"))
        self.assert_blocked("coverage_report.py", "R-999")

    def test_unknown_contract_interface_is_not_silently_ignored(self):
        self.mutate("model/elements/EL-BROKER.json",
                    lambda n: n["interfaces"].append("broker_decison.v99"))
        self.assert_blocked("validate_contracts.py", "broker_decison.v99")


if __name__ == "__main__":
    unittest.main()
