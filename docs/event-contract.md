# Event contract (v0.1 Python API)

The current interface uses Python dataclasses. The shapes below illustrate their JSON equivalents; they are not yet a versioned network API.

## Commitment

```json
{
  "tenant_id": "synthetic-tenant",
  "commitment_id": "c-1",
  "conversation_id": "conversation-1",
  "action": "create_booking",
  "source": "booking_system",
  "reference": "demo-42",
  "expected": {"status": "confirmed"},
  "created_at": "2026-12-22T12:00:00Z",
  "due_at": "2026-12-22T12:05:00Z"
}
```

## Evidence

```json
{
  "tenant_id": "synthetic-tenant",
  "event_id": "e-1",
  "source": "booking_system",
  "reference": "demo-42",
  "observed_at": "2026-12-22T12:02:00Z",
  "state": {"status": "failed"},
  "authoritative": true
}
```

The host must authenticate a source and derive the authoritative property at a trusted boundary. This library accepts the supplied flag and cannot verify that boundary.

## Reconciliation rules

1. Find the exact tenant, commitment identifier, source and reference.
2. Exclude non-authoritative and out-of-window observations (before the commitment or after the verification time).
3. Select observations tied at the latest timestamp.
4. Compare all expected fields, including JSON value types. Missing fields remain unknown; conflicting snapshots remain unknown.
5. Report pending before, or overdue at/after, the deadline when no eligible evidence exists. Return evidence identifiers with the verdict.

Commitment identities and evidence identifiers are unique per tenant in their respective tables. Exact duplicate payloads are accepted idempotently; conflicting reuse raises an error. This is ledger deduplication, **not** a guarantee of idempotency of any external business transaction.

A timestamp records when the adapter observed a snapshot, not necessarily when the underlying business event occurred. Accurate callback deadline fulfillment will require authoritative occurrence timestamps and an explicit deadline policy in a later version. The current over_deadline flag indicates evaluation time, not necessarily that a verified commitment was completed late.
