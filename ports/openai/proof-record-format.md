# Proof record format and limits

The original deterministic proof engine, hash-chain records, artifact fingerprint, control tests and HTML summary are retained. Use the actual installed skill directory. Set PROJECTS_HOME to an explicitly chosen authorized project store if needed; otherwise the working directory's .essentials/projects is used.

An example plan, sent as JSON to proof.py plan:

```json
{"title":"menu-tests","kind":"app","level":"normal","why":"Users rely on the ordering flow",
 "asked":"Make mobile orders work without changing prices",
 "work":["app/"],
 "checks":[
   {"id":"order","asked":"Mobile order","check":"Mobile ordering test passes","run":"[\"python\",\"-m\",\"unittest\",\"tests.test_order\"]"},
   {"id":"prices","asked":"Keep prices","check":"Existing price regression passes","run":"[\"python\",\"-m\",\"unittest\",\"tests.test_prices\"]"},
   {"id":"feel","asked":"Visual preference","check":"User accepts the new look","how":"you"}
 ]}
```

Run the relevant tests before editing and again after; a known-bad control must fail for the intended reason, not because its command is absent. Call `proof.py --in menu-tests run order`, `proof.py --in menu-tests control order "known-bad-test-command"`, then `proof.py --in menu-tests finish`. Inspect the produced proof.md, proof.html, and record.jsonl. For Windows or sandboxed shells, the plan above uses a string containing a JSON argument array. The helper executes it directly, preserving exit status without a shell. Legacy commands can still use Bash where available. If neither path is supported, use native checks and report their evidence separately.

The adapted helper has no transcript-backed user approval or independent reviewer verifier. `said` refuses to certify a user decision without host provenance, and `second` refuses to certify an independent review. Use real external review artifacts or direct user feedback and report the approval separately, without altering the proof record to make it pass. A visual check is a labeled manual observation with an evidence file; it is not independently authenticated. A big proof remains incomplete where its independent-review requirement is unresolved.

The record's hash chain detects accidental/unsophisticated modifications, not a malicious actor who can recompute the chain. Never hand-edit it. If a checker cannot run here, use the actual native host checks available and report the resulting distinction.
