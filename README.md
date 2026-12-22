# AgentProof

**AI agents should not just make promises. They should prove outcomes.**

AgentProof is an early-stage open-source, provider-independent commitment reconciliation engine for voice and conversational AI agents, initiated by ArtificAgent. It addresses a specific operational gap: an agent can report that an order, reservation, cancellation or callback succeeded even when the underlying business system disagrees.

The goal is to track commitments beyond the conversation, reconcile them against authoritative evidence, and make safe remediation possible without relying on an agent's self-attestation.

## Start here

Python 3.10+; no external runtime dependencies or API keys.

```bash
python -m agentproof.cli demo
python -m unittest discover -s tests -v
```

The synthetic demo includes a failed booking, a verified order and an overdue callback. No external services are contacted.

## What works in v0.1

- Durable SQLite commitment ledger with tenant-scoped identifiers.
- Explicit expected outcomes and deadlines.
- Evidence reconciliation by source and business reference.
- Deterministic pending, overdue, unknown, verified and contradicted verdicts.
- Replayed events are idempotent; conflicting duplicate IDs are rejected.
- Stale, future, cross-tenant and non-authoritative observations are excluded.
- Conflicting or incomplete snapshots stay unknown.
- Recovery recommendations, with no production action execution.

## Architecture

```mermaid
flowchart LR
  A[Voice or text agent] --> B[Structured commitment]
  B --> L[(Commitment ledger)]
  S[Authoritative business adapter] --> E[Evidence event]
  E --> L
  L --> V[Verification policy]
  V --> R[Recovery recommendation]
  R --> H[Human or authorized workflow]
```

A conversation model extracts candidate commitments; a trusted application boundary must validate them and select the appropriate business source. Only independent, authenticated adapters should mark observations authoritative. Never accept that flag directly from untrusted model output.

| Verdict | Meaning |
| --- | --- |
| pending | No sufficient evidence before the deadline |
| overdue | Deadline reached without authoritative evidence |
| unknown | Latest evidence is incomplete or conflicting |
| verified | Latest matching authoritative snapshots agree with expected fields |
| contradicted | Latest authoritative snapshots contradict expected fields |

A verified verdict is an observation about evidence at a point in time, not a cryptographic proof, guarantee of future state or assertion of legal validity. The original commitment and each evidence event remain separate.

## Minimal SDK example

```python
from agentproof import Commitment, Evidence, Ledger

with Ledger("local.sqlite") as ledger:
    ledger.add(Commitment(
        "demo-tenant", "claim-1", "conversation-1",
        "create_booking", "booking_system", "booking-42",
        {"status": "confirmed"},
        "2026-12-22T12:00:00Z", "2026-12-22T12:05:00Z",
    ))
    ledger.observe(Evidence(
        "demo-tenant", "event-1", "booking_system", "booking-42",
        "2026-12-22T12:02:00Z", {"status": "failed"}, True,
    ))
    print(ledger.verify("demo-tenant", "claim-1",
                        now="2026-12-22T12:03:00Z"))
    print(ledger.recovery_plan("demo-tenant", "claim-1",
                               now="2026-12-22T12:03:00Z"))
```

## Roadmap (not implemented yet)

1. Publish a stable event schema and read-only LiveKit / Pipecat / ElevenLabs adapters.
2. Add consent-aware structured commitment extraction from transcripts and tool events.
3. Add authenticated source adapters, signed evidence receipts, audit history, and a deadline worker.
4. Add policy-scoped recovery orchestration with independent source reconciliation, idempotency keys, approval gates, and post-action verification.
5. Add reproducible failure-injection suites and deployment examples, including delayed callbacks and uncertain transaction outcomes.

## Project status and trust boundaries

This is a functional local prototype, not a production security product. No vendor integrations, external deployments, independent adoption or production recovery claims are made. It does not listen to conversations yet, extract intents, authenticate sources or execute corrections. Adapters must enforce tenant identity, time integrity, access control and data minimization. SQLite is suitable for a local prototype; concurrency and deployment architecture require further review.

We welcome real-world feedback, reproducible issues and contributions. Please do not share customer data in issues or examples.

## License

Apache-2.0. Contributions should preserve provenance and comply with their original licenses.
