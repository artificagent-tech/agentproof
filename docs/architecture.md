# Architecture

AgentProof separates a conversational assertion from independently sourced business evidence. The v0.3 core is a local Python library with SQLite storage and no external runtime requirements.

```mermaid
sequenceDiagram
    participant App as Host application
    participant Ledger as AgentProof ledger
    participant Monitor as Incident monitor
    participant Source as Trusted system of record adapter
    participant Operator as Authorized operator
    App->>Ledger: Register structured commitment
    App->>Source: Query business reference (outside AgentProof)
    Source->>Ledger: Submit validated evidence
    Monitor->>Ledger: Periodic verification as of time
    Ledger-->>Monitor: Verdict and evidence identifiers
    Monitor->>Ledger: Persist incident transition
    Monitor->>Ledger: Request recovery recommendation
    Monitor-->>Operator: Recommendation via report or host consumer
    Note over Operator,Source: External remediation is outside the current scope
```

## Current modules

| Module | Responsibility |
|---|---|
| agentproof.core.Commitment | Validate required identity and expected state, check deadline ordering |
| agentproof.core.Evidence | Represent a timestamped snapshot supplied by the host |
| agentproof.core.Ledger | Store deduplicated commitments and evidence in SQLite |
| agentproof.core.Ledger.verify | Deterministic comparison as of a supplied time |
| agentproof.core.Ledger.recovery_plan | Recommend next steps without executing an action |
| agentproof.protocol | Scoped HMAC-authenticated evidence envelope validation |
| agentproof.adapters.livekit | Read-only session event capture via host-provided extractor |
| agentproof.monitor | Atomic incident transitions and cursor-based local outbox |
| agentproof.report | Escaped, self-contained HTML reporting |
| agentproof.cli | Demo, inspection, scan, watch and report commands |

## Planned control loop

The intended production architecture adds (1) consent-aware conversation event ingestion; (2) candidate commitment extraction and source binding; (3) authenticated evidence adapters; (4) durable deadline scanning; (5) controlled recovery plans; and (6) independent post-action verification. The local foundations for (2)–(4) exist, but real-world consent-aware capture, production authentication, external notification delivery and (5)–(6) are not yet deployed or implemented as production services.

Each provider adapter should convert events to a common representation; no provider-specific SDK should enter the policy engine. A production service will require authenticated tenant context, durable scheduling, data retention controls, and audit history.

The primary invariant: an agent's assertion is not authoritative evidence of its own outcome.
