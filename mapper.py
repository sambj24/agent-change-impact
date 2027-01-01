#!/usr/bin/env python3
"""Query the framework crosswalk for the 14 agent controls.

Commands:
  mapper.py control AG-07
  mapper.py framework HIPAA
  mapper.py evidence
Add --format json for machine-readable output. Stdlib only.
"""
import argparse
import json
import os
import sys

DEFAULT_CROSSWALK = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "mappings", "framework-crosswalk.json")


def load_crosswalk(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def control_view(crosswalk, control_id):
    control = crosswalk["controls"].get(control_id.upper())
    if control is None:
        return None
    mapped = {m["framework"] for m in control["mappings"]}
    return {
        "control": control_id.upper(),
        "title": control["title"],
        "mappings": control["mappings"],
        "frameworks_without_mapping": [f for f in crosswalk["frameworks"] if f not in mapped],
    }


def framework_view(crosswalk, framework):
    match = next((f for f in crosswalk["frameworks"]
                  if f.lower() == framework.lower()), None)
    if match is None:
        return None
    covered, gaps = [], []
    for control_id in sorted(crosswalk["controls"]):
        control = crosswalk["controls"][control_id]
        hits = [m for m in control["mappings"] if m["framework"] == match]
        if hits:
            covered.append({"control": control_id, "title": control["title"],
                            "requirements": hits})
        else:
            gaps.append({"control": control_id, "title": control["title"]})
    return {"framework": match, "covered": covered, "gaps": gaps,
            "coverage": f"{len(covered)}/{len(crosswalk['controls'])}"}


def evidence_view(crosswalk):
    rows = []
    for control_id in sorted(crosswalk["controls"]):
        control = crosswalk["controls"][control_id]
        rows.append({
            "control": control_id,
            "title": control["title"],
            "framework_count": len(control["mappings"]),
            "frameworks": sorted(m["framework"] for m in control["mappings"]),
        })
    rows.sort(key=lambda r: (-r["framework_count"], r["control"]))
    return {"evidence_reuse": rows}


def format_text(command, view):
    lines = []
    if command == "control":
        lines.append(f"{view['control']}: {view['title']}")
        for m in view["mappings"]:
            note = f" ({m['note']})" if m["note"] else ""
            lines.append(f"  {m['framework']}: {m['requirement']} "
                         f"[confidence {m['confidence']}]{note}")
        if view["frameworks_without_mapping"]:
            lines.append("  No mapping: " + ", ".join(view["frameworks_without_mapping"]))
    elif command == "framework":
        lines.append(f"{view['framework']}: covers {view['coverage']} controls")
        for row in view["covered"]:
            reqs = "; ".join(r["requirement"] for r in row["requirements"])
            lines.append(f"  {row['control']} {row['title']}: {reqs}")
        if view["gaps"]:
            lines.append("Gaps (no mapping):")
            for row in view["gaps"]:
                lines.append(f"  {row['control']} {row['title']}")
    else:
        lines.append("Evidence reuse: one control, every framework it can support")
        for row in view["evidence_reuse"]:
            lines.append(f"  {row['control']} {row['title']}: "
                         f"{row['framework_count']} frameworks")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Query the framework crosswalk.")
    parser.add_argument("command", choices=("control", "framework", "evidence"))
    parser.add_argument("value", nargs="?", help="Control ID or framework name")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--crosswalk", default=DEFAULT_CROSSWALK)
    args = parser.parse_args(argv)
    try:
        crosswalk = load_crosswalk(args.crosswalk)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.command == "evidence":
        view = evidence_view(crosswalk)
    elif not args.value:
        print(f"error: {args.command} needs a value", file=sys.stderr)
        return 2
    elif args.command == "control":
        view = control_view(crosswalk, args.value)
        if view is None:
            print(f"error: unknown control {args.value}", file=sys.stderr)
            return 2
    else:
        view = framework_view(crosswalk, args.value)
        if view is None:
            print(f"error: unknown framework {args.value}. Known: "
                  + ", ".join(crosswalk["frameworks"]), file=sys.stderr)
            return 2
    if args.format == "json":
        print(json.dumps(view, indent=2, sort_keys=True))
    else:
        print(format_text(args.command, view))
    return 0


if __name__ == "__main__":
    sys.exit(main())
