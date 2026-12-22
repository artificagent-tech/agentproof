# AgentProof

**Verify the outcome, not the promise.**

[![Tests](https://github.com/artificagent-tech/agentproof/actions/workflows/ci.yml/badge.svg)](https://github.com/artificagent-tech/agentproof/actions/workflows/ci.yml)
![Version](https://img.shields.io/badge/version-0.3.0-146d58)
![Python](https://img.shields.io/badge/python-3.10%2B-3776ab)
![License](https://img.shields.io/badge/license-Apache--2.0-blue)

AgentProof is an open-source **business outcome verification and incident monitoring engine** for conversational AI. It checks what voice and chat agents promise against independent business-system evidence, detects mismatches and missed deadlines, and proposes safe recovery steps.

Initiated by [ArtificAgent](https://artificagent.com) · Early functional prototype · Provider-independent core

[Quickstart](#quickstart) · [LiveKit](docs/livekit-integration.md) · [Monitoring](docs/monitoring.md) · [Architecture](docs/architecture.md) · [Security](SECURITY.md) · [Contribute](CONTRIBUTING.md)

![AgentProof's generated synthetic outcome summary showing six commitments, two verified, three needing attention, one pending, and a resolved appointment](docs/assets/outcome-summary.png)

*This graphic is generated from the reproducible synthetic demo, not a production screenshot or usage metric. The local HTML report uses the same data.*

## The problem

An agent says a reservation is confirmed, but the booking system reports failure. A callback is promised, but no call record appears. An API returns success, but the promised business outcome has not occurred.

A transcript or tool invocation alone cannot establish that a downstream business transaction committed.

| Agent commitment | Independent evidence | AgentProof verdict |
| --- | --- | --- |
| "Your reservation is confirmed." | Booking source reports failure | **Contradicted** |
| "We will call you back." | Deadline passes without matching evidence | **Overdue** |
| "Your refund is complete." | Payment source returns incomplete data | **Unknown** |
| "Your order has been accepted." | POS reports matching order details | **Verified** |

AgentProof turns these mismatches into durable incidents. An incident resolves only when applicable authoritative evidence satisfies the expected state.

## Quickstart

Python 3.10+. Core has no external runtime dependencies or API key.

```bash
git clone https://github.com/artificagent-tech/agentproof.git
cd agentproof
python -m agentproof.cli demo-report --html agentproof-demo.html
```

Open `agentproof-demo.html` in your browser. The report is a self-contained local HTML file; no server, network calls or external customer data required.

```bash
python -m agentproof.cli demo
python -m examples.livekit_reconciliation
python -m unittest discover -s tests -v
```

For an existing, authorized SQLite ledger:

```bash
python -m agentproof.cli scan --db ledger.sqlite --tenant demo --html report.html
python -m agentproof.cli watch --db ledger.sqlite --tenant demo --interval 15
python -m agentproof.cli events --db ledger.sqlite --tenant demo --after 0
```

The watch process performs periodic scans, including for commitments whose deadlines pass without new conversation events. Incident transitions persist across restarts in a local outbox; no network notification is sent automatically. See the [monitoring guide](docs/monitoring.md).

## Architecture

```mermaid
flowchart LR
    A["Voice / chat agent"] --> B["Host commitment extractor"]
    B --> L[("SQLite ledger")]
    C["Independent business system"] --> D["Scoped evidence gate"]
    D --> L
    L --> E["Deterministic reconciliation"]
    E --> F["Periodic incident monitor"]
    F --> O[("Durable incident outbox")]
    F --> R["Read-only HTML report"]
    O -. "Host integration" .-> H["Authorized operator"]
    H -. "Future approved action" .-> C
```

| Layer | Implemented |
| --- | --- |
| **Capture** | Structured commitment SDK and LiveKit session event adapter (host supplies extraction) |
| **Evidence** | Independent source matching, HMAC-authenticated scoped envelopes |
| **Reconciliation** | Five deterministic verdicts, deadlines, conflict handling, evidence references |
| **Monitoring** | Periodic tenant-local scans, atomic incident events, durable cursors |
| **Operations** | CLI, read-only local report, recommendation-only recovery |

## Python SDK

```python
from agentproof import Commitment, Evidence, Ledger, Monitor

with Ledger("local.sqlite") as ledger:
    ledger.add(Commitment(
        "demo", "claim-1", "conversation-1",
        "create_booking", "booking_system", "booking-42",
        {"status": "confirmed"},
        "2026-12-22T12:00:00Z", "2026-12-22T12:05:00Z",
    ))
    ledger.observe(Evidence(
        "demo", "event-1", "booking_system", "booking-42",
        "2026-12-22T12:02:00Z", {"status": "failed"}, True,
    ))

    monitor = Monitor(ledger)
    scan = monitor.scan("demo", now="2026-12-22T12:03:00Z")
    print(scan.commitments[0]["verdict"])  # contradicted
    print(monitor.events("demo")[0]["kind"])  # opened
```

Direct evidence ingestion assumes a trusted host. Use the [signed evidence gate](docs/signed-evidence.md) for authenticated envelopes.

## Integration guides

| Guide | What it covers |
| --- | --- |
| [LiveKit adapter](docs/livekit-integration.md) | Listening to session conversation events; synthetic fixtures and optional SDK contract tests |
| [Incident monitor](docs/monitoring.md) | Watch loop, incident lifecycle, cursor-based consumption and report generation |
| [Signed evidence protocol](docs/signed-evidence.md) | Source/tenant-scoped keys and versioned HMAC envelopes |
| [Event contract](docs/event-contract.md) | Exact matching, evidence freshness and deterministic verdicts |
| [Read-only pilot](docs/pilot-validation.md) | Evaluate utility with scoped, consent-aware integration |
| [Use cases](docs/use-cases.md) | Booking, commerce, support and missed commitments |

## Verification semantics

| Verdict | Meaning |
| --- | --- |
| `pending` | No matching authoritative evidence before deadline |
| `overdue` | Deadline reached without matching authoritative evidence |
| `unknown` | Latest matching evidence is incomplete or conflicts |
| `verified` | Latest matching authoritative snapshots satisfy all expected fields |
| `contradicted` | Latest complete matching authoritative snapshots contradict expected fields |

A verified verdict is an observation about evidence at a point in time, not a cryptographic guarantee of the transaction or its future state. The incident monitor recommends recovery; it deliberately does not retry, refund, cancel, modify or execute external operations.

## Project status

v0.3.0 is a local functional prototype. Implemented code and synthetic workflows are tested. The LiveKit adapter has optional real SDK contract validation, but real voice sessions, live downstream systems, production operations and independent adoption have not yet been verified. Conversation extraction remains host-supplied. The next priority is a read-only pilot, broader adapters and robust production ingress/notification controls.

See [changelog](CHANGELOG.md) and [roadmap](ROADMAP.md) for version history and planned work.

## Contributing

We welcome independent evidence adapters, reproducible failure cases, policy improvements and integration feedback. Start with [CONTRIBUTING.md](CONTRIBUTING.md). Do not post customer information, credentials or raw conversation recordings in public issues.

Apache-2.0 · [Security policy](SECURITY.md) · [Trust model](docs/trust-model.md)
