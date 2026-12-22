# Use cases

These are synthetic examples of behaviors the system is designed to support rather than statements about deployed customers.

## Booking reconciliation

**Claim:** a reservation was created. **Source:** booking system. **Evidence:** matching booking reference; status and details. A failed snapshot contradicts the claim; a newer matching snapshot verifies its current state. Run `python -m examples.booking_reconciliation` for the local reproducible example.

## Order integrity

**Claim:** a specific order reached the restaurant POS. **Source:** POS system. **Evidence:** matching reference, quantity and acceptance state. If a field is missing, the policy returns unknown; if a complete authoritative snapshot differs, it returns contradicted.

## Callback tracking

**Claim:** a customer will receive a return call. **Source:** authorized call log. **Evidence:** completed callback record and a deadline. The prototype reports overdue when queried after the deadline without evidence. Continuous scheduling and authoritative timing semantics are future milestones.

## Adoption path

A host application can first run the engine read-only and compare its outcomes against manual review on synthetic and authorized records. Measure correct contradictions, false alarms, unknown rates and latency. Enable any real recovery only after authentication, agreement of business owners, idempotency and post-action verification have been validated.
