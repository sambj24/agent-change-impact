# Worked example: one tool addition, five stale controls

Northbridge Health is fictional. Its claims intake assistant reads claim documents and drafts claim records for a human to approve. It was approved under record APR-2026-114 with two tools: `read_claim_document` and `draft_claim_record`.

A developer adds a third tool, `send_member_letter`, so the agent can mail members directly. It looks small. It is a write tool with high impact, it reaches members, and it was never in the approved scope.

Run the check:

```bash
python3 change_impact.py --before examples/before.json --after examples/after.json
```

Actual output:

```text
Agent: claims-intake-assistant
Decision: NO-GO (fail on high or above)
Total score: 5

Changes:
  [HIGH] Write or high-impact tool added: send_member_letter (scope letters:send) (score 5, invalidates AG-02, AG-04, AG-05, AG-12, AG-13)

Invalidated controls: AG-02, AG-04, AG-05, AG-12, AG-13

Evidence to recollect before production:
  AG-02: Dated approval record with approver, scope approved, and conditions
  AG-04: Tool and scope list per agent, tied to the approval record
  AG-05: Gate configuration plus approval logs showing who approved what and when
  AG-12: Dated recertification record per agent with changes made
  AG-13: Change log with reviewer, test result, and rollback note
```

Exit code is 1, so a CI pipeline stops here.

What has to happen before this ships:

1. AG-02: a new approval record that names member letters in scope, or the tool comes out.
2. AG-04: the tool and scope list updated and tied to that approval.
3. AG-05: a human gate on sending, with approval logs, unless the review board accepts ungated sends in writing.
4. AG-12: recertification that confirms the agent still needs every tool it now holds.
5. AG-13: a change log entry with reviewer, test result, and rollback note.

Then read the same change through the mapper. `python3 mapper.py control AG-05` shows the human gate control across all 12 frameworks, including EU AI Act Article 14 on human oversight and OWASP LLM06 on excessive agency. One change, one evidence list, every assessor answered in their own language.
