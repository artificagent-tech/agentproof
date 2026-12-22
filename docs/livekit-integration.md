# LiveKit read-only adapter (v0.2)

AgentProof uses LiveKit's documented Python `conversation_item_added` listener. The adapter consumes assistant chat messages, ignores interrupted messages, binds the conversation to a host-supplied tenant, and registers structured commitments only after the host's candidate extractor processes the text. It never treats a message or a tool result as authoritative evidence.

## Local reproducible example

```bash
python -m examples.livekit_reconciliation
python -m unittest discover -s tests -v
```

This example uses a minimal synthetic event fixture and independently signed mock booking observations, no network calls, no customer data and no actual booking. It first verifies a contradicted claim and then verifies the later corrected state. It does not perform the correction.

## Existing AgentSession

Attach before the session begins. The application supplies the session, its trusted tenant and conversation identifiers, and a bounded extractor which validates candidate business references and expected outcomes against the application's policy.

```python
from agentproof import Ledger
from agentproof.adapters.livekit import LiveKitObserver, attach_livekit

ledger = Ledger("agentproof.sqlite")
observer = LiveKitObserver(
    ledger, tenant_id=tenant_id, conversation_id=session_id,
    allowed_sources={"booking"}, extractor=approved_candidate_extractor,
)
callback = attach_livekit(session, observer, on_error=report_error)
```

The identifiers and extractor are host-supplied placeholders. Do not pass raw model output as an authorized business reference. Expensive model extraction belongs in an asynchronous host queue; the supplied adapter is synchronous and designed for bounded processing. Raw transcript text is passed to the host extractor, but not persisted by the adapter. Consent and retention must be configured in the host. Unregister the callback and close the ledger at the corresponding lifecycle boundary.

Input contract source: [LiveKit Agents events](https://docs.livekit.io/reference/agents/events/) and [LiveKit Python reference](https://docs.livekit.io/reference/python/livekit/agents/index.html). The optional CI job installs the SDK and constructs actual LiveKit event models to validate the adapter's input contract without API keys. This is not a live voice integration test or a provider endorsement.

## Independent evidence

Provision isolated source-specific keys. Use the versioned envelope and EvidenceGate. Do not expose these credentials to the conversation agent. See [signed evidence](signed-evidence.md).
