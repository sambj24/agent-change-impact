# Executive brief: agent change impact

AI agents change constantly. Models get swapped, prompts get edited, tools get added. Each change can quietly void the approval and audit evidence the agent was cleared on. The risk is not the change itself. The risk is shipping it with stale evidence and finding out during a HITRUST assessment, a SOC 2 audit, or a customer security review.

## What this does

Agent Change Impact compares an agent before and after a change. It scores the change, names the controls it invalidates, and lists the evidence to recollect. It returns a go or no-go decision that can gate a delivery pipeline, so a high risk agent change stops for human review the same way a failing test does.

A framework mapper translates the same controls into 12 frameworks: NIST AI RMF, NIST CSF 2.0, ISO/IEC 42001, ISO/IEC 27001, HIPAA, HITRUST CSF, SOC 2, EU AI Act, OWASP LLM Top 10, MITRE ATLAS, CSA AI Controls Matrix, and NIST SP 800-53. One piece of evidence, submitted to every assessor who asks.

## Why it matters to the business

- Audit findings drop. Evidence is refreshed when the change happens, not reconstructed under deadline.
- Enterprise deals move faster. Questionnaire answers stay true because the control record stays current.
- Accountability is clear. Every high severity change names an owner, an approver, and a rollback note.
- Cost stays low. The tool is a single Python file with no dependencies. It runs in existing CI.

## The honest limits

Mappings are indicative and carry confidence levels. They speed up assessor conversations, they do not replace them. The tool reads manifests, so teams must keep the manifest next to the agent code and treat it as part of the change. That habit is the control.

## First 30 days

1. List production agents and write a manifest for each.
2. Add the change check to CI in report-only mode.
3. Turn the gate on at high severity.
4. Recollect evidence for the first flagged changes and close the loop with your assessor.
