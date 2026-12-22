# Durable incident monitoring

AgentProof v0.3 extends the reconciliation engine with an explicitly tenant-scoped local monitor. It can run as a periodic process even after an agent conversation ends.

## Incident state machine

```mermaid
stateDiagram-v2
    [*] --> Pending: Commitment registered
    Pending --> Open: Overdue / contradicted / unknown
    Pending --> Verified: Authoritative match
    Open --> Open: New risk verdict or latest evidence
    Open --> Resolved: Authoritative match
    Resolved --> Open: Later discrepancy
```

- **Opened:** a commitment first enters an actionable risk verdict, or becomes risky again following resolution.
- **Updated:** an open incident's verdict or latest evidence identifiers change.
- **Resolved:** a previously open incident becomes verified. A new authoritative observation is required by the reconciliation contract; absence of evidence is not resolution.
- High severity: contradicted or overdue. Medium severity: unknown. This is a fixed local triage policy, not a calibrated probability of harm.

Repeated scans with unchanged incident evidence do not emit duplicates. Sequence numbers increase per commitment and event IDs are deterministic from tenant, commitment and sequence. Incident state and the corresponding event are committed in one SQLite transaction. A failed scan rolls back both. Scans may be repeated at the same as-of time if delayed evidence arrives, but they must not move backward per tenant.

## Run the monitor

```bash
python -m agentproof.cli scan --db ledger.sqlite --tenant tenant-a
python -m agentproof.cli watch --db ledger.sqlite --tenant tenant-a --interval 15
```

The watch process runs until interrupted. Choose an interval appropriate to the local workload. It is not a background daemon, distributed scheduler, notification delivery service, or production availability guarantee. Use a process supervisor for restarts if needed. The SDK host must provision a ledger and continually ingest independent evidence. The worker does not contact CRM, POS, LiveKit or payment APIs by itself.

## Consume durable incident events

```python
from agentproof import Ledger, Monitor

with Ledger("ledger.sqlite") as ledger:
    monitor = Monitor(ledger)
    # Example only. The real consumer must durably store its own checkpoint.
    checkpoint = 0
    for event in monitor.events("tenant-a", after=checkpoint, limit=100):
        print(event["kind"], event["commitment_id"], event["event_id"])
        # Store/deliver idempotently before persisting checkpoint.
        checkpoint = event["cursor"]
```

The cursor is a local monotonically increasing database position. Always filter on the authorized tenant and use the event ID as a deduplication key in any downstream sink. Cursor gaps are normal. Polling does not acknowledge or delete events. Delivery and checkpoint storage are the responsibility of the host, so consumers may see repeated events after an interruption. No authenticated webhook transport is implemented in this version.

## Reproducible report

```bash
python -m agentproof.cli demo-report --html demo.html
```

Open the local file in a browser. Six synthetic cases exercise all five verdicts and a resolved incident. The HTML is self-contained and has no scripts, third-party assets or raw transcripts. To generate a snapshot from a real authorized local ledger, pass `--html report.html` to `scan` or `watch`. The report contains business references and IDs; treat even these as potentially sensitive. Do not publish a customer report. Restrict local file access and stdout logs.

For maintainers, the README image is a separate data-driven graphic generated using the same demo:

```bash
python -m pip install Pillow
python -m scripts.render_demo_summary
```

This optional maintainer tool uses DejaVu Sans and is not part of the core runtime. The visual is not a production screenshot.

## Limits and operational safety

- The scan takes a consistent local transaction and currently visits all applicable tenant commitments. It is designed for early development; large ledgers require incremental scheduling/indexes and workload testing.
- SQLite access and tenant arguments are trusted host boundaries, not network authentication. Do not offer raw ledger access to tenants.
- The DB and report are local files and are not encrypted by AgentProof. Implement appropriate encryption, retention, access restrictions and independent audit controls before using real data.
- An unresolved incident is not permission to execute a correction. Operators must separately authorize and reconcile business state before an external action.
- The local clock controls due-date classification; use a reliable UTC clock and design clock recovery before production.
