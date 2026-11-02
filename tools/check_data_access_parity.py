#!/usr/bin/env python3
"""Explicit cross-repository fixture check; never used as live policy admission.

Requires the product's existing Python dependencies and an explicit product root.
Loads the unchanged AccessService predicate, not a service, credential or data store.
The model gate remains self-contained; this optional campaign records translation
parity at exact product/model file hashes, not implementation/environment safety.
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import pathlib
import sys
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import build_data_access_policy as policy


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--product-root", required=True, type=pathlib.Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.product_root.resolve() / "src"))
    from care_link.p4.authorization import (
        AccessRequest,
        AccessService,
        JitGrant,
        Principal,
        Resource,
        Role,
    )
    from care_link.p4.boundary import SessionRef

    node = json.loads((policy.ROOT / "model/policies/PL-DATA-ACCESS.json").read_text())
    program = policy.compile_policy(node)
    now = datetime(2026, 11, 2, tzinfo=timezone.utc)
    key = SessionRef(
        deployment="synthetic-demo", session="synthetic-session", population="synthetic"
    )
    case = SimpleNamespace(
        actor=SimpleNamespace(id="synthetic-subject"), key=key, now=now
    )
    resource = Resource(
        key=key,
        owner="synthetic-person",
        fields=frozenset({"synthetic-field"}),
        youth=False,
    )
    valid = JitGrant(
        subject="synthetic-subject",
        requester_person="synthetic-person",
        approver_person="synthetic-other-person",
        key=key,
        fields=resource.fields,
        starts_at=now - timedelta(minutes=1),
        expires_at=now + timedelta(minutes=1),
        revoked=False,
    )
    grants = [
        None,
        valid,
        valid.model_copy(update={"revoked": True}),
        valid.model_copy(update={"expires_at": now}),
        valid.model_copy(update={"starts_at": now + timedelta(seconds=1)}),
        valid.model_copy(update={"approver_person": "synthetic-person"}),
        valid.model_copy(update={"requester_person": "wrong-person"}),
        valid.model_copy(update={"subject": "wrong-subject"}),
        valid.model_copy(update={"fields": frozenset()}),
        valid.model_copy(
            update={"key": key.model_copy(update={"session": "wrong-session"})}
        ),
    ]

    count = 0

    def compare(principal, request, grant):
        nonlocal count
        facts = {
            "actor_matches": case.actor.id == principal.subject,
            "binding_matches": principal.deployment == case.key.deployment
            and request.resource.key == case.key,
            "fields_scoped": bool(request.fields)
            and request.fields <= request.resource.fields,
            "youth_to_contacting_adult": request.resource.youth
            and principal.contacting_adult,
            "roles": sorted(str(role) for role in principal.roles),
            "operation": request.operation,
            "granularity": request.granularity,
            "own_resource": principal.person == request.resource.owner,
            "assurance": request.assurance,
            "assigned": request.resource.key.session in principal.assigned,
            "jit_valid": bool(
                grant is not None
                and grant.subject == principal.subject
                and grant.key == request.resource.key
                and grant.requester_person == principal.person
                and grant.approver_person != principal.person
                and not grant.revoked
                and grant.starts_at <= case.now < grant.expires_at
                and request.fields <= grant.fields
            ),
        }
        expected = AccessService._deny_code(case, principal, request, grant)
        actual = policy.evaluate(program, facts)
        wanted = ("DENY", expected) if expected else ("PERMIT", "access.permitted")
        if actual != wanted:
            raise AssertionError(
                f"translation mismatch: {facts!r}: {actual!r} != {wanted!r}"
            )
        count += 1

    # Every role union, operation, assurance and granularity, including precedence.
    for flags in itertools.product((False, True), repeat=len(policy.ROLES)):
        roles = frozenset(Role(role) for role, flag in zip(policy.ROLES, flags) if flag)
        principal = Principal(
            subject="synthetic-subject",
            person="synthetic-person",
            deployment=key.deployment,
            roles=roles,
            assigned=frozenset({key.session}),
        )
        for operation, level, granularity in itertools.product(
            policy.OPERATIONS, range(4), ("aggregate", "individual")
        ):
            request = AccessRequest(
                operation=operation,
                resource=resource,
                fields=resource.fields,
                assurance=f"AL{level}",
                granularity=granularity,
            )
            compare(principal, request, valid)
        # Separately isolate grant bounds, assignment, owner, binding and field failures.
        for operation in policy.OPERATIONS:
            request = AccessRequest(
                operation=operation,
                resource=resource,
                fields=resource.fields,
                assurance="AL3",
            )
            for grant in grants:
                compare(principal, request, grant)
            for change in (
                {"assigned": frozenset()},
                {"person": "other-person"},
                {"subject": "other-subject"},
                {"deployment": "other-deployment"},
            ):
                compare(principal.model_copy(update=change), request, valid)
            for change in (
                {"fields": frozenset()},
                {"fields": frozenset({"out-of-scope"})},
                {
                    "resource": resource.model_copy(
                        update={
                            "key": key.model_copy(update={"session": "other-session"})
                        }
                    )
                },
            ):
                compare(principal, request.model_copy(update=change), valid)
            compare(
                principal.model_copy(update={"contacting_adult": True}),
                request.model_copy(
                    update={"resource": resource.model_copy(update={"youth": True})}
                ),
                valid,
            )
    paths = {
        "policy": policy.ROOT / "model/policies/PL-DATA-ACCESS.json",
        "compiler": pathlib.Path(policy.__file__),
        "campaign": pathlib.Path(__file__),
        "reference_predicate": args.product_root / "src/care_link/p4/authorization.py",
    }
    print(
        json.dumps(
            {
                "status": "predicate_translation_parity_passed",
                "cases": count,
                "content_class": "stub",
                "environment": "demo",
                "population": "synthetic",
                "runtime_activation_authorized": False,
                "signed_artifact_admission": "not_assessed",
                "input_hashes": {
                    name: hashlib.sha256(path.read_bytes()).hexdigest()
                    for name, path in paths.items()
                },
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
