# AgentProof

**AI agents should not just make promises. They should prove outcomes.**

[![Tests](https://github.com/artificagent-tech/agentproof/actions/workflows/ci.yml/badge.svg)](https://github.com/artificagent-tech/agentproof/actions/workflows/ci.yml)
![License](https://img.shields.io/badge/license-Apache--2.0-blue)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Status](https://img.shields.io/badge/status-early%20prototype-orange)

An open-source, provider-independent **commitment reconciliation engine** for conversational AI, initiated by [ArtificAgent](https://artificagent.com). AgentProof compares the business outcomes an AI agent claims with independent observations from the appropriate system of record. Its goal is to make unfulfilled commitments discoverable and safely recoverable beyond the lifetime of a conversation.

[Quick start](#quick-start) · [Architecture](docs/architecture.md) · [Use cases](docs/use-cases.md) · [Security model](docs/trust-model.md) · [Roadmap](ROADMAP.md) · [Contributing](CONTRIBUTING.md)

## Why AgentProof?

A conversational agent can sound convincing even when a booking, order, cancellation or promised callback never happens. A successful model response or tool invocation is not necessarily evidence that the downstream system committed the transaction.

| Agent says | Business system reports | AgentProof's response |
| --- | --- | --- |
| Your hotel reservation is confirmed. | Booking query returns failed. | Contradicted; request reconciliation. |
| We received your order. | POS reports matching order details. | Verified against independent evidence. |
| We will call you back tomorrow. | Deadline passes without a matching call record. | Overdue; escalate for follow-up. |
| Your request is complete. | Conflicting or incomplete system snapshots. | Unknown; do not retry blindly. |

**Current scope:** Python SDK and deterministic reconciliation policy, a fixture-tested LiveKit conversation adapter, and authenticated evidence envelopes. No live voice calls, production integration, autonomous correction or independent adoption have been verified.

## Quick start

Python 3.10+; no API key or external runtime dependencies.

```bash
git clone https://github.com/artificagent-tech/agentproof.git
cd agentproof
python -m agentproof.cli demo
python -m examples.booking_reconciliation
python -m examples.livekit_reconciliation
python -m unittest discover -s tests -v
```

The booking example produces the following synthetic sequence:

```text
01  pending       Commitment registered
02  contradicted  Booking source reports failure
03  verified      Later authoritative observation confirms recovery
```

The example simulates a downstream correction by providing a later observation. AgentProof does not execute the correction.

## LiveKit and evidence integrations

- [LiveKit event adapter](docs/livekit-integration.md) — read-only registration via the documented session listener. Synthetic fixture tested; optional CI checks real SDK event models.
- [Signed evidence v1](docs/signed-evidence.md) — HMAC-authenticated source/tenant-scoped ingress helper.
- [Read-only pilot protocol](docs/pilot-validation.md) — concrete plan for measuring verified utility without exposing customer data.

## Architecture

```mermaid
flowchart LR
    A["Application<br/>structured commitment"] --> L[("SQLite ledger")]
    B["Business source<br/>adapter-supplied evidence"] --> L
    L --> V["Deterministic<br/>reconciliation"]
    V --> R["Verdict + evidence IDs"]
    R --> P["Recovery recommendation"]
    P -. future integration .-> W["Authorized recovery workflow"]
```

- **Commitment:** expected business state, conversation ID, tenant, source, reference and deadline.
- **Evidence:** separately supplied observation with source, reference, timestamp and state.
- **Reconciliation:** tenant-scoped matching, deduplication and deterministic latest-snapshot decisions.
- **Recovery:** conservative recommendations, explicit approval requirements and no external side effects.

The source adapter must independently authenticate, validate and bind the evidence to its tenant. The local SDK is not a production authentication or authorization boundary.

## SDK example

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
    result = ledger.verify("demo-tenant", "claim-1",
                           now="2026-12-22T12:03:00Z")
    assert result["verdict"] == "contradicted"
    print(ledger.recovery_plan("demo-tenant", "claim-1",
                               now="2026-12-22T12:03:00Z"))
```

## Verification contract

| Verdict | Meaning |
| --- | --- |
| `pending` | No matching authoritative evidence before deadline |
| `overdue` | Deadline reached without matching authoritative evidence |
| `unknown` | Latest matching evidence is incomplete or conflicts |
| `verified` | Latest matching authoritative snapshots satisfy expected fields |
| `contradicted` | Latest complete matching authoritative snapshots contradict expected fields |

A verified verdict is an observation about evidence at a point in time, not a cryptographic proof or guarantee of future state. See the [event contract](docs/event-contract.md) for the exact rules.

## Capabilities

| Implemented in v0.2 | Planned |
| --- | --- |
| Durable SQLite ledger + signed evidence ingress helper | Production transport, key rotation and authorization |
| Tenant-scoped matching, deduplication and LiveKit-shaped event adapter | Real session pilot, Pipecat and ElevenLabs adapters |
| Deadline-aware verification when explicitly queried | Continuous deadline worker and incident webhooks |
| Recovery recommendations | Controlled, authorized recovery orchestration |
| Local CLI and test suite | Voice/text commitment extraction and evaluation |

## Project status

AgentProof is an early-stage functional local prototype. There are no claims of independent adoption, production deployments, vendor partnerships or autonomous transaction execution. Our next priority is SDK contract validation and a carefully scoped real-world read-only pilot. The versioned signed evidence envelope and adapter have reproducible synthetic fixtures.

## Contribute

We welcome feedback from conversational AI developers and maintainers of booking, commerce and CRM systems. Useful contributions include independent evidence adapters, synthetic failure fixtures, stronger reconciliation policies and reproducible tests. Start with [CONTRIBUTING.md](CONTRIBUTING.md) and our [roadmap](ROADMAP.md). Never include customer data or access credentials in an issue.

## License

Apache-2.0. Contributions should retain appropriate provenance and notices.
