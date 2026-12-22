# Changelog

## 0.3.0 — Durable incident monitoring

- Added atomic, tenant-scoped incident transitions and durable cursor-based event outbox.
- Added periodic watch CLI, single scan, outbox inspection and standalone HTML report generation.
- Added a six-scenario synthetic demo with all five verdicts and a resolved incident.
- Added README graphic generated from the actual demo data.
- Added tests for restart persistence, tenant isolation, risk transitions, rollback, deduplication, report escaping and CLI usage.
- This remains a local prototype; no automatic notification delivery or business transaction execution.

## 0.2.0 — Signed evidence and LiveKit adapter

- Added scope-bound HMAC evidence envelopes, time-window validation and versioned schema.
- Added read-only LiveKit conversation listener, synthetic booking reconciliation and optional LiveKit SDK contract test.
- Added integration and pilot-validation documentation.

## 0.1.0 — Local reconciliation foundation

- Added SQLite commitment and evidence ledger, five deterministic verdicts and conservative recovery recommendations.
- Added synthetic examples, unit tests, Apache-2.0 license and contribution instructions.
