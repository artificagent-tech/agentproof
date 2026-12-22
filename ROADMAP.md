# Roadmap

The project is intentionally scoped to evidence-based business outcome reconciliation, not a replacement for voice transport or a general-purpose LLM monitoring platform.

## v0.1 — Local prototype (implemented)

- [x] Tenant-scoped commitment and evidence records
- [x] Deterministic verification with evidence IDs
- [x] Deadline-sensitive missing-evidence classification
- [x] Data persistence and replay handling
- [x] Recommendation-only recovery plans
- [x] Synthetic examples and automated tests

## v0.2 — Read-only integration (prototype implemented; pilot pending)

- [x] Signed evidence v1 schema and validation helper
- [x] LiveKit event listener and host-supplied commitment extractor (fixture-tested)
- [x] Mock booking/source integration with reproducible fixtures
- [x] Source/tenant-scoped HMAC evidence ingress helper
- [ ] Authenticated network ingress and production key management
- [ ] Real LiveKit session and downstream business-source pilot
- [ ] Explicit occurrence-time vs observation-time semantics

Acceptance: a developer can reproduce a contradictory commitment from a provider event and an independent business-system response without a live customer account.

## v0.3 — Durable follow-up (local prototype implemented)

- [x] Periodic local deadline worker and idempotent incident transitions
- [x] Atomic local outbox with cursor-based consumption
- [x] Read-only HTML report and reproducible outcome visual
- [ ] Webhook notifications with deterministic IDs
- [ ] Retention controls and documented operational constraints
- [ ] More providers and authoritative system adapters

Acceptance: a missed callback or delayed order can be identified without a human polling the ledger.

## v0.4 — Controlled recovery (planned)

- [ ] Policy-scoped action plans with approval gates
- [ ] Idempotency and uncertain-transaction reconciliation
- [ ] Independent post-action verification
- [ ] Failure injection and rollback tests

Acceptance: synthetic correction workflows can be validated without unintended duplicate transactions; production execution requires separately verified permissions.

## Evidence of success

Track reproducible test coverage, independently reported integration issues, real downstream outcomes and meaningful contributions. Do not claim usage or performance metrics without supporting evidence.
