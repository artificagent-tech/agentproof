# Trust model and safety boundary

AgentProof v0.3 is a library prototype, not a network service or authorization boundary. Its host supplies the tenant identity, structured commitment and source evidence.

| Threat or failure | Current behavior | Required production control |
| --- | --- | --- |
| Agent falsely reports success | A non-authoritative event cannot verify an outcome | Separate credentials and evidence source |
| Out-of-order or stale observations | Observations outside the verification window are excluded | Trusted clock, source versions and occurrence timestamps |
| Two contradictory latest snapshots | UNKNOWN; no retry | Reconcile source state before further action |
| Replayed evidence ID | Exact replay deduplicated; collision rejected | Signed events and persistent idempotency policy |
| Cross-tenant observations | Exact tenant filtering in the ledger | Authenticated tenant context and storage access controls |
| Uncertain execution | Recommendation only; never executes | Source transaction reconciliation and idempotent action binding |
| Private conversation data | Example uses synthetic data only | Consent, retention, redaction, encryption and access policy |

The optional signed evidence helper verifies scoped HMAC envelopes before storage; direct SDK calls still rely on trusted hosts. Known limitations: this local SQLite database does not implement row-level access control, encrypted storage, a distributed worker or audit integrity controls. The incident log is durable but not tamper-proof; exported reports and process logs may include sensitive identifiers. Do not expose the SDK to untrusted callers without a suitable authorization layer. Do not treat a calculated verdict as sufficient authority to charge, cancel, refund or disclose information.

See SECURITY.md for vulnerability reporting.
