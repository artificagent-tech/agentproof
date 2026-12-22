# Architecture

AgentProof separates a conversational assertion from independently sourced business evidence. The v0.1 core is a local Python library with SQLite storage and no external runtime requirements.

```mermaid
sequenceDiagram
    participant App as Host application
    participant Ledger as AgentProof ledger
    participant Source as Trusted system of record adapter
    participant Operator as Authorized operator
    App->>Ledger: Register structured commitment
    App->>Source: Query business reference (outside AgentProof)
    Source->>Ledger: Submit validated evidence
    App->>Ledger: Verify as of time
    Ledger-->>App: Verdict and evidence identifiers
    App->>Ledger: Request recovery recommendation
    Ledger-->>Operator: Recommendation via host application
    Note over Operator,Source: External remediation is outside v0.1
```

## Current modules

| Module | Responsibility |
|---|---|
| agentproof.core.Commitment | Validate required identity and expected state, check deadline ordering |
| agentproof.core.Evidence | Represent a timestamped snapshot supplied by the host |
| agentproof.core.Ledger | Store deduplicated commitments and evidence in SQLite |
| agentproof.core.Ledger.verify | Deterministic comparison as of a supplied time |
| agentproof.core.Ledger.recovery_plan | Recommend next steps without executing an action |
| agentproof.cli | Local synthetic demo and stored-ledger inspection |

## Planned control loop

The intended production architecture adds (1) consent-aware conversation event ingestion; (2) candidate commitment extraction and source binding; (3) authenticated evidence adapters; (4) durable deadline scanning; (5) controlled recovery plans; and (6) independent post-action verification. These components are **not implemented in v0.1**.

Each provider adapter should convert events to a common representation; no provider-specific SDK should enter the policy engine. A production service will require authenticated tenant context, durable scheduling, data retention controls, and audit history.

The primary invariant: an agent's assertion is not authoritative evidence of its own outcome.
