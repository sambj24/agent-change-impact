import copy
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import change_impact as ci

BASE = {
    "name": "claims-intake-assistant",
    "owner": "Maria Chen",
    "purpose": "Draft claim records.",
    "environment": "production",
    "risk_tier": "high",
    "model": {"provider": "Example", "name": "m2", "version": "1",
              "vendor_baa_signed": True},
    "system_prompt": "Draft only.",
    "tools": [{"name": "read_claim", "scope": "claims:read",
               "access": "read", "high_impact": False}],
    "data_access": {"phi": True, "pii": True},
    "data_scopes": ["claims"],
    "human_gate_for_write": True,
    "human_approval_gates": ["submit_claim"],
    "logging_enabled": True,
    "audit_log_retention_days": 365,
    "approval": {"record_id": "APR-1"},
}


def variant(**changes):
    after = copy.deepcopy(BASE)
    after.update(changes)
    return after


class TestDiff(unittest.TestCase):
    def test_no_change_is_go(self):
        report = ci.build_report(BASE, copy.deepcopy(BASE), "high")
        self.assertEqual(report["decision"], "GO")
        self.assertEqual(report["changes"], [])
        self.assertEqual(report["total_score"], 0)

    def test_write_tool_added_is_no_go(self):
        after = variant(tools=BASE["tools"] + [{
            "name": "send_letter", "scope": "letters:send",
            "access": "write", "high_impact": True}])
        report = ci.build_report(BASE, after, "high")
        self.assertEqual(report["decision"], "NO-GO")
        for control in ("AG-02", "AG-04", "AG-05", "AG-12", "AG-13"):
            self.assertIn(control, report["invalidated_controls"])

    def test_read_tool_added_medium(self):
        after = variant(tools=BASE["tools"] + [{
            "name": "read_notes", "scope": "notes:read",
            "access": "read", "high_impact": False}])
        self.assertEqual(ci.build_report(BASE, after, "high")["decision"], "GO")
        self.assertEqual(ci.build_report(BASE, after, "medium")["decision"], "NO-GO")

    def test_prompt_change_medium(self):
        report = ci.build_report(BASE, variant(system_prompt="New prompt."), "medium")
        self.assertEqual(report["decision"], "NO-GO")
        self.assertIn("AG-09", report["invalidated_controls"])

    def test_prompt_hash_field(self):
        before = variant(system_prompt_hash="aaa")
        after = variant(system_prompt_hash="bbb")
        kinds = [c["kind"] for c in ci.diff_manifests(before, after)]
        self.assertIn("system_prompt_changed", kinds)

    def test_model_provider_change_high(self):
        after = variant(model={"provider": "Other", "name": "m2", "version": "1",
                               "vendor_baa_signed": True})
        report = ci.build_report(BASE, after, "high")
        self.assertEqual(report["decision"], "NO-GO")
        self.assertIn("AG-08", report["invalidated_controls"])

    def test_human_gate_removed_high(self):
        report = ci.build_report(BASE, variant(human_gate_for_write=False), "high")
        self.assertEqual(report["decision"], "NO-GO")
        self.assertIn("AG-05", report["invalidated_controls"])

    def test_logging_disabled_high(self):
        report = ci.build_report(BASE, variant(logging_enabled=False), "high")
        self.assertIn("AG-07", report["invalidated_controls"])

    def test_phi_access_added_high(self):
        before = variant(data_access={"phi": False, "pii": True})
        report = ci.build_report(before, BASE, "high")
        self.assertEqual(report["decision"], "NO-GO")
        self.assertIn("AG-06", report["invalidated_controls"])

    def test_owner_removed_high_owner_changed_low(self):
        self.assertEqual(
            ci.build_report(BASE, variant(owner=""), "high")["decision"], "NO-GO")
        self.assertEqual(
            ci.build_report(BASE, variant(owner="New Person"), "high")["decision"], "GO")

    def test_environment_to_prod_high(self):
        before = variant(environment="staging")
        report = ci.build_report(before, BASE, "high")
        self.assertEqual(report["decision"], "NO-GO")

    def test_evidence_list_matches_controls(self):
        after = variant(logging_enabled=False)
        report = ci.build_report(BASE, after, "high")
        self.assertEqual([e["control"] for e in report["evidence_to_recollect"]],
                         report["invalidated_controls"])

    def test_deterministic_order(self):
        after = variant(logging_enabled=False, human_gate_for_write=False, owner="")
        first = ci.diff_manifests(BASE, after)
        second = ci.diff_manifests(BASE, after)
        self.assertEqual(first, second)
        self.assertEqual(first[0]["severity"], "high")

    def test_cli_exit_codes(self):
        here = os.path.dirname(__file__)
        before = os.path.join(here, "..", "examples", "before.json")
        after = os.path.join(here, "..", "examples", "after.json")
        self.assertEqual(ci.main(["--before", before, "--after", after]), 1)
        self.assertEqual(ci.main(["--before", before, "--after", before]), 0)
        self.assertEqual(ci.main(["--before", "nope.json", "--after", after]), 2)

    def test_example_files_valid_json(self):
        here = os.path.dirname(__file__)
        for name in ("before.json", "after.json"):
            with open(os.path.join(here, "..", "examples", name)) as fh:
                self.assertIn("name", json.load(fh))


if __name__ == "__main__":
    unittest.main()
