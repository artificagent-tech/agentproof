"""Read-only adapter for LiveKit Agents' conversation_item_added event.

A host-supplied extractor maps assistant messages to structured, validated
commitments. The adapter never treats messages or tool output as evidence,
never makes external requests, and never changes the agent's conversation.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from typing import Any, Callable, Iterable, Protocol
import logging

from ..core import Commitment, Ledger, _json

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class CommitmentCandidate:
    action: str
    source: str
    reference: str
    expected: dict[str, Any]
    due_at: str


class Extractor(Protocol):
    def __call__(self, text: str, *, observed_at: str) -> Iterable[CommitmentCandidate]: ...


class LiveKitObserver:
    """Host-bound observer. Supply a bounded, local extractor in event callbacks.

    For expensive model extraction, enqueue the event in the host instead of
    blocking the LiveKit callback. The extractor must bind sources/references
    to authorized business operations; free-form model output is untrusted.
    """
    def __init__(self, ledger: Ledger, *, tenant_id: str, conversation_id: str,
                 allowed_sources: Iterable[str], extractor: Extractor):
        if not tenant_id or not conversation_id:
            raise ValueError("tenant and conversation are required")
        self.ledger = ledger
        self.tenant_id = tenant_id
        self.conversation_id = conversation_id
        self.allowed_sources = frozenset(allowed_sources)
        self.extractor = extractor

    def ingest(self, event: Any) -> list[str]:
        item = getattr(event, "item", None)
        if (item is None or getattr(item, "role", None) != "assistant"
                or getattr(item, "interrupted", False)):
            return []
        text = getattr(item, "text_content", None)
        item_id = getattr(item, "id", None)
        if not isinstance(text, str) or not text.strip() or not isinstance(item_id, str) or not item_id:
            return []
        # Use provider event creation time as the observed message time. Reject
        # missing/invalid timestamps rather than inventing a message timestamp.
        ts = getattr(event, "created_at", None)
        if type(ts) not in (int, float):
            raise ValueError("LiveKit event must have a numeric created_at")
        observed = datetime.fromtimestamp(ts, timezone.utc).isoformat()
        candidates = list(self.extractor(text, observed_at=observed))
        if len(candidates) > 32:
            raise ValueError("Too many extracted commitments")
        commitments = []
        for candidate in candidates:
            if candidate.source not in self.allowed_sources:
                raise ValueError("Candidate source is outside host allowlist")
            # Hash the semantic claim, not raw conversation content.
            fingerprint = _json([self.tenant_id, self.conversation_id, item_id,
                                 candidate.action, candidate.source, candidate.reference,
                                 candidate.expected, candidate.due_at])
            cid = sha256(fingerprint.encode()).hexdigest()
            commitments.append(Commitment(
                self.tenant_id, cid, self.conversation_id, candidate.action,
                candidate.source, candidate.reference, candidate.expected,
                observed, candidate.due_at,
            ))
        for c in commitments:
            self.ledger.add(c)
        return [c.commitment_id for c in commitments]


def attach_livekit(session: Any, observer: LiveKitObserver,
                   *, on_error: Callable[[Exception], None] | None = None) -> Callable:
    """Attach a session listener through the documented LiveKit Python API.

    Return the callback so hosts can unregister it using the session's off()
    mechanism. Error messages are not logged with potentially sensitive input.
    """
    @session.on("conversation_item_added")
    def on_item(event):
        try:
            observer.ingest(event)
        except Exception as exc:
            if on_error is not None:
                on_error(exc)
            else:
                log.warning("AgentProof rejected a conversation event (%s)", type(exc).__name__)
    return on_item
