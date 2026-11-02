"""Executable model predicates, not signed-policy admission or live authorization."""

import copy
import itertools
import json
import pathlib
import sys
import unittest

TOOLS = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import build_data_access_policy as policy


def fixture(**changes):
    value = {
        "actor_matches": True,
        "binding_matches": True,
        "fields_scoped": True,
        "youth_to_contacting_adult": False,
        "roles": ["participant"],
        "operation": "session.read",
        "granularity": "aggregate",
        "own_resource": True,
        "assurance": "AL0",
        "assigned": False,
        "jit_valid": False,
    }
    return {**value, **changes}


class DataAccessPolicyTests(unittest.TestCase):
    def setUp(self):
        self.node = json.loads(
            (TOOLS.parent / "model/policies/PL-DATA-ACCESS.json").read_text()
        )
        self.program = policy.compile_policy(self.node)

    def decide(self, **changes):
        return policy.evaluate(self.program, fixture(**changes))

    def test_participant_assurance_exact_matrix(self):
        for operation, required in {
            "session.read": 0,
            "session.write": 0,
            "plan.read": 1,
            "plan.write": 2,
            "consent.grant": 2,
            "data.export": 3,
            "data.delete": 3,
        }.items():
            for assurance in range(4):
                with self.subTest(operation=operation, assurance=assurance):
                    self.assertEqual(
                        self.decide(operation=operation, assurance=f"AL{assurance}")[0],
                        "PERMIT" if assurance >= required else "DENY",
                    )

    def test_scope_denials_and_youth_default(self):
        for change, code in [
            ({"actor_matches": False}, "access.actor_mismatch"),
            ({"binding_matches": False}, "access.binding_mismatch"),
            ({"fields_scoped": False}, "access.field_scope"),
            ({"youth_to_contacting_adult": True}, "access.disclosure_basis_unbound"),
            ({"own_resource": False}, "access.not_own_resource"),
        ]:
            self.assertEqual(self.decide(**change), ("DENY", code))

    def test_every_role_union_preserves_privileged_denials(self):
        roles = policy.ROLES
        for flags in itertools.product((False, True), repeat=len(roles)):
            selected = [role for role, flag in zip(roles, flags) if flag]
            for operation in policy.OPERATIONS:
                decision = self.decide(
                    roles=selected,
                    operation=operation,
                    jit_valid=True,
                    assigned=True,
                    assurance="AL3",
                )
                if set(selected) & {"operator", "governance", "hr", "management"}:
                    self.assertEqual(decision[0], "DENY")
                if operation == "exposure.read" and "supervisor" not in selected:
                    self.assertEqual(decision[0], "DENY")
                if operation == "audit.read" and "auditor" not in selected:
                    self.assertEqual(decision[0], "DENY")
                if "auditor" in selected and operation not in {
                    "audit.read",
                    "exposure.read",
                }:
                    self.assertEqual(decision[0], "DENY")

    def test_jit_is_mandatory_for_all_nonparticipant_paths(self):
        for roles, operation in [
            (["worker"], "session.read"),
            (["supervisor"], "plan.read"),
            (["auditor"], "audit.read"),
            (["supervisor"], "exposure.read"),
        ]:
            self.assertEqual(
                self.decide(roles=roles, operation=operation, assigned=True)[1],
                "access.jit_required",
            )
            self.assertEqual(
                self.decide(
                    roles=roles, operation=operation, assigned=True, jit_valid=True
                )[0],
                "PERMIT",
            )

    def test_assignment_write_and_individual_exposure_prohibitions(self):
        for role in ("worker", "supervisor"):
            self.assertEqual(
                self.decide(roles=[role], jit_valid=True)[1],
                "access.not_assigned_or_scoped",
            )
            self.assertEqual(
                self.decide(
                    roles=[role], assigned=True, jit_valid=True, operation="plan.write"
                )[0],
                "DENY",
            )
        for roles in (
            [],
            ["supervisor"],
            ["participant", "supervisor"],
            ["auditor", "supervisor"],
        ):
            self.assertEqual(
                self.decide(
                    roles=roles,
                    operation="exposure.read",
                    granularity="individual",
                    assigned=True,
                    jit_valid=True,
                )[0],
                "DENY",
            )

    def test_missing_extra_untyped_and_unknown_inputs_fail_closed(self):
        malformed = []
        for name in fixture():
            value = fixture()
            del value[name]
            malformed.append(value)
        malformed += [
            fixture(roles=["root"]),
            fixture(operation="session.link"),
            fixture(assurance="AL4"),
            fixture(granularity="all"),
            fixture(jit_valid="true"),
            fixture(actor_matches=1),
            {**fixture(), "ip": "same-device"},
            {**fixture(), "legal_basis": True},
        ]
        for value in malformed:
            self.assertEqual(
                policy.evaluate(self.program, value), ("DENY", "access.invalid_inputs")
            )

    def test_compiler_rejects_invalid_or_unconsumed_rule_and_promotion(self):
        for change in (
            {"content_class": "approved"},
            {"fail_mode": "fail_open"},
            {"rule": "__import__('os').system('true')"},
        ):
            with self.assertRaises(ValueError):
                policy.compile_policy({**self.node, **change})
        program = json.loads(self.node["rule"])
        for expression in (
            {"eq": ["ip", "untrusted"]},
            {"eval": "True"},
            {"eq": ["jit_valid", 1]},
            {"any": []},
        ):
            changed = copy.deepcopy(program)
            changed["rules"][0]["when"] = expression
            with self.assertRaises(ValueError):
                policy.compile_policy({**self.node, "rule": json.dumps(changed)})
        with self.assertRaises(ValueError):
            policy.compile_policy(
                {**self.node, "inputs": self.node["inputs"] + [{"name": "ip"}]}
            )

    def test_generation_is_deterministic_and_never_activation(self):
        first = policy.inventory(TOOLS.parent)
        self.assertEqual(
            policy.render(first), policy.render(policy.inventory(TOOLS.parent))
        )
        self.assertFalse(first["runtime_activation_authorized"])
        self.assertEqual(first["release_ceiling"], "DEMO_MODEL_ONLY")
        self.assertEqual(first["implementation_conformance"], "not_assessed")
        self.assertEqual(
            set(first["traceability"]["invariants"]), {"INV-7", "INV-15", "INV-16"}
        )

    def test_duplicate_keys_unknown_language_and_bad_defaults_rejected(self):
        duplicate = '{"language":"ordered-predicates.v1","language":"replacement"}'
        with self.assertRaises(ValueError):
            policy.compile_policy({**self.node, "rule": duplicate})
        for field, value in (
            ("language", "arbitrary-code"),
            ("otherwise", ["PERMIT", "access.permitted"]),
            ("rules", []),
        ):
            table = json.loads(self.node["rule"])
            table[field] = value
            with self.assertRaises(ValueError):
                policy.compile_policy({**self.node, "rule": json.dumps(table)})


if __name__ == "__main__":
    unittest.main()
