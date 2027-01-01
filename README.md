# Agent Change Impact

An AI agent gets approved in January. In March someone swaps the model, edits the system prompt, adds one tool, or widens a data scope. Every approval, risk acceptance, and piece of audit evidence tied to the old version is now stale. Nobody notices until the assessor does.

This repo is a small tool for that moment. It diffs two agent manifests, scores each change, names the controls the change invalidates, and lists the evidence to recollect before the change reaches production. A framework mapper sits next to it, so one control change can be read in the language of every framework you answer to.

It extends the [AI Agent Governance Control Pack for Regulated Healthcare](https://github.com/sambj24/ai-agent-governance-healthcare), which defines the 14 controls AG-01 to AG-14 used here.

## What it does

- Diffs model, provider, system prompt, tools, data scopes, human approval gates, logging, owner, and environment
- Scores each change low, medium, or high, with a total score
- Maps each change to the AG controls it invalidates and the evidence to recollect
- Returns a go or no-go decision with exit codes, so it can gate a CI pipeline
- Maps all 14 controls to 12 frameworks, with a confidence level on every mapping

## Quickstart

You need Python 3. Nothing to install.

Run the change check on the example manifests:

```bash
python3 change_impact.py --before examples/before.json --after examples/after.json
```

The after manifest adds one tool, `send_member_letter`. The result is NO-GO, exit code 1, with five controls invalidated: AG-02, AG-04, AG-05, AG-12, and AG-13. Full output is in `examples/worked-example.md`.

Useful flags:

```bash
python3 change_impact.py --before before.json --after after.json --format json
python3 change_impact.py --before before.json --after after.json --fail-on medium
```

Exit codes: 0 go, 1 no-go, 2 usage error. The default gate fails on high severity changes. `--fail-on medium` or `--fail-on low` makes the gate stricter.

Query the framework mapper:

```bash
python3 mapper.py control AG-07
python3 mapper.py framework HIPAA
python3 mapper.py evidence
```

`control` shows every framework one control maps to. `framework` shows coverage and gaps for one framework. `evidence` ranks controls by how many frameworks one piece of evidence can support.

Run the tests:

```bash
python3 -m unittest discover -s tests
```

## Manifest schema

One JSON object per agent. Fields mirror the inventory format in the control pack, plus prompt and environment:

| Field | Meaning |
| --- | --- |
| `name` | Agent name, required |
| `owner` | Named accountable person |
| `purpose` | What the agent is for |
| `environment` | For example `staging` or `production` |
| `risk_tier` | `low`, `medium`, `high`, or `critical` |
| `model` | Object with `provider`, `name`, `version`, `vendor_baa_signed` |
| `system_prompt` | Prompt text, hashed for comparison. Or supply `system_prompt_hash` instead |
| `tools` | List of objects with `name`, `scope`, `access` (`read` or `write`), `high_impact` |
| `data_access` | Object with `phi` and `pii` booleans |
| `data_scopes` | List of data scope names |
| `human_gate_for_write` | Boolean |
| `human_approval_gates` | List of gated action names |
| `logging_enabled` | Boolean |
| `audit_log_retention_days` | Number |
| `approval` | Object with `record_id`, `approved_by`, `date` |

Keep the before manifest in version control next to the agent code. In CI, diff the manifest in the pull request against the one on the main branch. A high severity change fails the build until a person reviews it and the evidence list is handled.

## Frameworks in the mapper

NIST AI RMF, NIST CSF 2.0, ISO/IEC 42001, ISO/IEC 27001, HIPAA, HITRUST CSF, SOC 2, EU AI Act, OWASP Top 10 for LLM Applications, MITRE ATLAS, CSA AI Controls Matrix, and NIST SP 800-53.

## Honesty note on mappings

Mappings are indicative. They point to where a control lines up in each framework, at category level where a precise clause would be a guess. Every mapping carries a confidence level and, where needed, a note. This is a starting point for your own mapping, not a claim of certification or compliance. Confirm each mapping with your assessor before you rely on it in an audit.

## Sample data note

Every company, agent, person, and record in this repo is fictional. Northbridge Health does not exist. No real patient data, employer data, or client data is used anywhere in this pack.

## Author

Joseph Sambuco, fractional CISO and AI governance advisor for regulated healthcare. HITRUST, HIPAA, SOC 2, and the controls and evidence behind them. Twenty-five years across healthcare security, cloud architecture, and platform engineering.

## License

MIT. Use it, adapt it, and share it.
