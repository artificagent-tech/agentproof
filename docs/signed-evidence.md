# Versioned signed evidence envelope

The v0.2 proof ingress helper authenticates HMAC-SHA256 evidence using an out-of-band key scoped to a specific tenant and business source. This is a local library trust boundary, not a full HTTP authentication service.

See [JSON schema](../schemas/evidence-v1.schema.json). The envelope is serialized as UTF-8 JSON with sorted keys, compact separators, ASCII escaping (Python default) and no NaN values. The lowercase hex HMAC-SHA256 signature is passed separately.

```python
from agentproof.protocol import EvidenceGate, SourceKey, sign_envelope
# Configure these values in the trusted booking adapter, not the LLM:
key = SourceKey(key_id, tenant_id, "booking", secret_bytes)
gate = EvidenceGate([key])
signature = sign_envelope(envelope, key.secret)
gate.ingest(ledger, envelope, signature, now=trusted_utc_timestamp)
```

The gate checks schema shape, version, source and tenant scope, signature, issuance window, and observation time. The ledger deduplicates exact verified evidence replays and rejects conflicting ID reuse. Key storage, rotation, secure transport and authorization to call Ledger directly are host responsibilities. HMAC proves possession of a scoped secret, not intrinsic correctness of the source's assertion. An independently trusted business integration is still required.

No automatic business action is executed. A signed observation may contain a failure; that is valuable evidence. It is not a command.
