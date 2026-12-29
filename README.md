# Policy Compliance Checker

A dependency-free Python policy-review prototype that reviews a vendor intake against a fictional company policy. It selects applicable controls, evaluates the evidence, and produces a structured report with follow-up actions for a human reviewer.

The implementation demonstrates deterministic agent-style planning, evaluation, structured reporting and human oversight; it does not invoke an LLM or make final compliance decisions.

## Architecture

```mermaid
flowchart LR
    A[Fictional vendor intake JSON] --> B[Validate input]
    B --> C[Select applicable controls]
    C --> D[Evaluate evidence]
    D --> E[Structured findings]
    E --> F[Human reviewer]
```

## Run the demo

Clone this repository and run the commands from its root. Requires Python 3.10 or newer. The demo runs locally with the standard library and uses a deterministic rules engine. It needs no API key or network connection.

```bash
python compliance_assistant.py
```

The included example returns `follow_up_required`. Its security review is complete, the data processing agreement is unsigned, and the retention schedule is missing.

To review a different case, copy `sample_vendor.json`, edit it, and pass the path to the program.

```bash
python compliance_assistant.py my_vendor.json
```

## How the review works

1. **Plan.** Select the security review for every vendor. Add the agreement and retention controls when the vendor processes personal data.
2. **Evaluate.** Treat `true` as met, `false` as unmet, and omitted or `null` evidence as missing. Existing boolean inputs remain supported. A sourced evidence object uses `value`, `source`, and `excerpt`; the source is limited to 200 characters and the excerpt to 1,000. Unknown control names, malformed evidence objects, and invalid values are rejected, including for controls that do not apply to the case. The CLI also rejects duplicate JSON keys at any depth and nonstandard numeric constants such as `NaN`, preventing ambiguous evidence from being silently overwritten. Invalid inputs produce an error and exit code 2.
3. **Report.** Return the evidence value, optional source and excerpt, result, and follow-up for each applicable control. A case with all controls met is marked `ready_for_human_review`. A human makes the final decision.

The rule definitions live in `compliance_assistant.py`. Source names and excerpts are supplied by the intake and are not verified by this prototype. A human reviewer must open the cited source and confirm that it supports the value. Any future document-reading step should propose sourced evidence while leaving control checks deterministic and human-reviewed.

## Verify

```bash
python -m unittest discover -v
python compliance_assistant.py
```

The tests cover conditional controls, complete and missing evidence, invalid input, and both successful and malformed CLI input. The Python validation workflow runs the tests and the sample on Python 3.10 and 3.12.

## Boundaries and roadmap

- This is a fictional demonstration, not legal advice, a certification, or a production compliance system.
- Sourced evidence objects preserve user-supplied source names and excerpts; the program does not verify authenticity, open documents, or perform document extraction.
- No secrets, vendor documents, network calls or customer records are required.
- Future work: source-referenced evidence extraction, a versioned policy, auditable decision history and human sign-off.

## Design decisions

Keep control evaluation deterministic so reviewers can inspect why each finding was produced. Supplied source excerpts are retained for human review and are not independently verified.

An LLM could propose evidence from documents, but it would need an annotated evaluation set, citation verification and privacy controls. Keep final control decisions in the rules engine and with the reviewer.
