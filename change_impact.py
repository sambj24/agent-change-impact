#!/usr/bin/env python3
"""Diff two AI agent manifests and report which control evidence goes stale.

Stdlib only. Exit codes: 0 go, 1 no-go, 2 usage error.
"""
import argparse
import hashlib
import json
import sys

SEVERITY_SCORE = {"low": 1, "medium": 3, "high": 5}
SEVERITY_RANK = {"low": 1, "medium": 2, "high": 3}

CONTROL_EVIDENCE = {
    "AG-01": "Agent inventory with owner name and team, reviewed on a schedule",
    "AG-02": "Dated approval record with approver, scope approved, and conditions",
    "AG-03": "Identity register showing agent accounts, credential type, and rotation",
    "AG-04": "Tool and scope list per agent, tied to the approval record",
    "AG-05": "Gate configuration plus approval logs showing who approved what and when",
    "AG-06": "Data flow note per agent, approved data classes, and vendor data terms",
    "AG-07": "Sample audit logs, retention setting, and a log review record",
    "AG-08": "Vendor register with model versions, BAA status, and review dates",
    "AG-09": "Input handling design note and test cases with results",
    "AG-10": "Review workflow, sampling records, and escalation path",
    "AG-11": "IR plan section for agents, tabletop record, and contact list",
    "AG-12": "Dated recertification record per agent with changes made",
    "AG-13": "Change log with reviewer, test result, and rollback note",
    "AG-14": "Runbook plus a timed test record showing the kill switch works",
}


def load_manifest(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or "name" not in data:
        raise ValueError(f"{path}: manifest must be a JSON object with a name field")
    return data


def prompt_fingerprint(manifest):
    if manifest.get("system_prompt_hash"):
        return str(manifest["system_prompt_hash"])
    text = manifest.get("system_prompt")
    if text is None:
        return None
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()


def add(changes, kind, detail, severity, controls):
    changes.append({
        "kind": kind,
        "detail": detail,
        "severity": severity,
        "score": SEVERITY_SCORE[severity],
        "invalidated_controls": sorted(set(controls)),
    })


def diff_manifests(before, after):
    changes = []

    if before.get("name") != after.get("name"):
        add(changes, "agent_renamed",
            f"Agent name changed from {before.get('name')!r} to {after.get('name')!r}",
            "low", ["AG-01"])

    b_owner, a_owner = before.get("owner", ""), after.get("owner", "")
    if b_owner != a_owner:
        if not a_owner:
            add(changes, "owner_removed", "Named owner removed", "high", ["AG-01", "AG-12"])
        else:
            add(changes, "owner_changed",
                f"Owner changed from {b_owner!r} to {a_owner!r}", "low", ["AG-01", "AG-12"])

    if before.get("purpose") != after.get("purpose"):
        add(changes, "purpose_changed", "Stated purpose changed", "medium", ["AG-02", "AG-13"])

    b_env, a_env = before.get("environment", ""), after.get("environment", "")
    if b_env != a_env:
        prod = {"prod", "production"}
        severity = "high" if a_env.lower() in prod and b_env.lower() not in prod else "low"
        add(changes, "environment_changed",
            f"Environment changed from {b_env!r} to {a_env!r}", severity, ["AG-02", "AG-13"])

    b_model = before.get("model") or {}
    a_model = after.get("model") or {}
    if b_model.get("provider") != a_model.get("provider"):
        add(changes, "model_provider_changed",
            f"Model provider changed from {b_model.get('provider')!r} to {a_model.get('provider')!r}",
            "high", ["AG-02", "AG-06", "AG-08", "AG-13"])
    elif b_model.get("name") != a_model.get("name") or b_model.get("version") != a_model.get("version"):
        add(changes, "model_changed",
            f"Model changed from {b_model.get('name')!r} {b_model.get('version', '')} "
            f"to {a_model.get('name')!r} {a_model.get('version', '')}".strip(),
            "medium", ["AG-08", "AG-10", "AG-13"])
    if b_model.get("vendor_baa_signed") and not a_model.get("vendor_baa_signed"):
        add(changes, "baa_lost", "Vendor BAA no longer signed", "high", ["AG-06", "AG-08"])

    b_prompt, a_prompt = prompt_fingerprint(before), prompt_fingerprint(after)
    if b_prompt != a_prompt:
        add(changes, "system_prompt_changed", "System prompt changed (hash differs)",
            "medium", ["AG-09", "AG-10", "AG-13"])

    b_tools = {t.get("name"): t for t in before.get("tools") or []}
    a_tools = {t.get("name"): t for t in after.get("tools") or []}
    for name in sorted(set(a_tools) - set(b_tools)):
        tool = a_tools[name]
        if tool.get("access") == "write" or tool.get("high_impact"):
            add(changes, "tool_added_write",
                f"Write or high-impact tool added: {name} (scope {tool.get('scope', 'none listed')})",
                "high", ["AG-02", "AG-04", "AG-05", "AG-12", "AG-13"])
        else:
            add(changes, "tool_added_read",
                f"Read tool added: {name} (scope {tool.get('scope', 'none listed')})",
                "medium", ["AG-04", "AG-06", "AG-12", "AG-13"])
        if not tool.get("scope"):
            add(changes, "tool_missing_scope",
                f"Added tool {name} has no scope listed", "high", ["AG-04"])
    for name in sorted(set(b_tools) - set(a_tools)):
        add(changes, "tool_removed", f"Tool removed: {name}", "low", ["AG-04", "AG-12"])
    for name in sorted(set(b_tools) & set(a_tools)):
        b_tool, a_tool = b_tools[name], a_tools[name]
        if b_tool.get("access") != a_tool.get("access"):
            severity = "high" if a_tool.get("access") == "write" else "low"
            add(changes, "tool_access_changed",
                f"Tool {name} access changed from {b_tool.get('access')!r} to {a_tool.get('access')!r}",
                severity, ["AG-04", "AG-05", "AG-12"])
        if b_tool.get("scope") != a_tool.get("scope"):
            add(changes, "tool_scope_changed",
                f"Tool {name} scope changed from {b_tool.get('scope')!r} to {a_tool.get('scope')!r}",
                "medium", ["AG-04", "AG-12"])
        if not b_tool.get("high_impact") and a_tool.get("high_impact"):
            add(changes, "tool_became_high_impact",
                f"Tool {name} is now marked high impact", "medium", ["AG-04", "AG-05"])

    b_data = before.get("data_access") or {}
    a_data = after.get("data_access") or {}
    for field in ("phi", "pii"):
        if not b_data.get(field) and a_data.get(field):
            add(changes, f"data_access_added_{field}",
                f"Agent gained {field.upper()} access", "high",
                ["AG-02", "AG-06", "AG-08", "AG-13"])
        elif b_data.get(field) and not a_data.get(field):
            add(changes, f"data_access_removed_{field}",
                f"Agent lost {field.upper()} access", "low", ["AG-06", "AG-12"])

    b_scopes = set(before.get("data_scopes") or [])
    a_scopes = set(after.get("data_scopes") or [])
    for scope in sorted(a_scopes - b_scopes):
        add(changes, "data_scope_added", f"Data scope added: {scope}",
            "medium", ["AG-04", "AG-06", "AG-12"])
    for scope in sorted(b_scopes - a_scopes):
        add(changes, "data_scope_removed", f"Data scope removed: {scope}",
            "low", ["AG-06", "AG-12"])

    if before.get("human_gate_for_write") and not after.get("human_gate_for_write"):
        add(changes, "human_gate_removed",
            "Human gate for write actions turned off", "high", ["AG-02", "AG-05"])
    elif not before.get("human_gate_for_write") and after.get("human_gate_for_write"):
        add(changes, "human_gate_added",
            "Human gate for write actions turned on", "low", ["AG-05"])

    b_gates = set(before.get("human_approval_gates") or [])
    a_gates = set(after.get("human_approval_gates") or [])
    for gate in sorted(b_gates - a_gates):
        add(changes, "approval_gate_removed", f"Human approval gate removed: {gate}",
            "high", ["AG-02", "AG-05"])
    for gate in sorted(a_gates - b_gates):
        add(changes, "approval_gate_added", f"Human approval gate added: {gate}",
            "low", ["AG-05"])

    if before.get("logging_enabled") and not after.get("logging_enabled"):
        add(changes, "logging_disabled", "Logging turned off", "high", ["AG-07", "AG-11"])
    b_ret = before.get("audit_log_retention_days") or 0
    a_ret = after.get("audit_log_retention_days") or 0
    if a_ret < b_ret:
        add(changes, "log_retention_reduced",
            f"Audit log retention reduced from {b_ret} to {a_ret} days",
            "medium", ["AG-07"])

    b_appr = (before.get("approval") or {}).get("record_id", "")
    a_appr = (after.get("approval") or {}).get("record_id", "")
    if b_appr and not a_appr:
        add(changes, "approval_record_removed", "Approval record removed",
            "high", ["AG-02"])
    elif b_appr != a_appr:
        add(changes, "approval_record_changed",
            f"Approval record changed from {b_appr!r} to {a_appr!r}", "low", ["AG-02"])

    tiers = {"low": 1, "medium": 2, "high": 3, "critical": 4}
    b_tier = tiers.get(str(before.get("risk_tier", "")).lower(), 0)
    a_tier = tiers.get(str(after.get("risk_tier", "")).lower(), 0)
    if a_tier > b_tier:
        add(changes, "risk_tier_increased",
            f"Risk tier increased from {before.get('risk_tier')!r} to {after.get('risk_tier')!r}",
            "medium", ["AG-02", "AG-13"])

    changes.sort(key=lambda c: (-SEVERITY_RANK[c["severity"]], c["kind"], c["detail"]))
    return changes


def build_report(before, after, fail_on):
    changes = diff_manifests(before, after)
    invalidated = sorted({c for change in changes for c in change["invalidated_controls"]})
    total_score = sum(c["score"] for c in changes)
    worst = max((c["severity"] for c in changes),
                key=lambda s: SEVERITY_RANK[s], default=None)
    no_go = worst is not None and SEVERITY_RANK[worst] >= SEVERITY_RANK[fail_on]
    return {
        "agent": after.get("name"),
        "decision": "NO-GO" if no_go else "GO",
        "fail_on": fail_on,
        "total_score": total_score,
        "worst_severity": worst,
        "changes": changes,
        "invalidated_controls": invalidated,
        "evidence_to_recollect": [
            {"control": control, "evidence": CONTROL_EVIDENCE[control]}
            for control in invalidated
        ],
    }


def format_text(report):
    lines = [
        f"Agent: {report['agent']}",
        f"Decision: {report['decision']} (fail on {report['fail_on']} or above)",
        f"Total score: {report['total_score']}",
        "",
        "Changes:",
    ]
    if not report["changes"]:
        lines.append("  none")
    for change in report["changes"]:
        lines.append(
            f"  [{change['severity'].upper()}] {change['detail']} "
            f"(score {change['score']}, invalidates {', '.join(change['invalidated_controls'])})"
        )
    lines.append("")
    lines.append("Invalidated controls: " + (", ".join(report["invalidated_controls"]) or "none"))
    lines.append("")
    lines.append("Evidence to recollect before production:")
    if not report["evidence_to_recollect"]:
        lines.append("  none")
    for item in report["evidence_to_recollect"]:
        lines.append(f"  {item['control']}: {item['evidence']}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Diff two agent manifests and report invalidated control evidence.")
    parser.add_argument("--before", required=True, help="Before manifest JSON")
    parser.add_argument("--after", required=True, help="After manifest JSON")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--fail-on", choices=("high", "medium", "low"), default="high")
    args = parser.parse_args(argv)
    try:
        before = load_manifest(args.before)
        after = load_manifest(args.after)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    report = build_report(before, after, args.fail_on)
    if args.format == "json":
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(format_text(report))
    return 1 if report["decision"] == "NO-GO" else 0


if __name__ == "__main__":
    sys.exit(main())
