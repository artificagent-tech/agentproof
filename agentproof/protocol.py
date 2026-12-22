"""Versioned evidence envelope with HMAC authentication.

The caller provisions independent, source-specific keys out of band. This is a
local ingress boundary helper, not a complete production authentication service.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import hmac
from typing import Any, Iterable, Mapping

from .core import Evidence, Ledger, _instant, _json

VERSION = "agentproof.evidence.v1"
_FIELDS = {"version", "key_id", "tenant_id", "source", "event_id", "reference",
           "observed_at", "issued_at", "state"}
MAX_ENVELOPE_BYTES = 65536


@dataclass(frozen=True)
class SourceKey:
    key_id: str
    tenant_id: str
    source: str
    secret: bytes = field(repr=False)

    def __post_init__(self):
        if not all(isinstance(v, str) and v.strip()
                   for v in (self.key_id, self.tenant_id, self.source)):
            raise ValueError("Invalid source key scope")
        if not isinstance(self.secret, bytes) or len(self.secret) < 32:
            raise ValueError("Source secret must contain at least 32 bytes")


def _canonical(envelope: Mapping[str, Any]) -> bytes:
    data = _json(dict(envelope)).encode()
    if len(data) > MAX_ENVELOPE_BYTES:
        raise ValueError("Evidence envelope exceeds size limit")
    return data


def sign_envelope(envelope: Mapping[str, Any], secret: bytes) -> str:
    return hmac.new(secret, _canonical(envelope), hashlib.sha256).hexdigest()


class EvidenceGate:
    """Authenticate exact source and tenant before marking a snapshot trusted."""

    def __init__(self, keys: Iterable[SourceKey], *, max_age_seconds: int = 300,
                 future_skew_seconds: int = 30):
        # Materialize once so duplicate detection is correct for generators.
        keys = tuple(keys)
        self.keys = {key.key_id: key for key in keys}
        if len(self.keys) != len(keys):
            raise ValueError("Duplicate key ID")
        if max_age_seconds <= 0 or future_skew_seconds < 0:
            raise ValueError("Invalid time window")
        self.max_age_seconds = max_age_seconds
        self.future_skew_seconds = future_skew_seconds

    def verify(self, envelope: Mapping[str, Any], signature: str, *, now: str) -> Evidence:
        if not isinstance(envelope, dict) or set(envelope) != _FIELDS:
            raise ValueError("Invalid evidence fields")
        if envelope["version"] != VERSION:
            raise ValueError("Unsupported evidence version")
        for name in _FIELDS - {"state"}:
            if not isinstance(envelope[name], str) or not envelope[name].strip():
                raise ValueError("Invalid envelope field")
        key = self.keys.get(envelope["key_id"])
        if key is None or key.tenant_id != envelope["tenant_id"] or key.source != envelope["source"]:
            raise PermissionError("Evidence key is outside source/tenant scope")
        expected = sign_envelope(envelope, key.secret)
        if (not isinstance(signature, str) or len(signature) != 64
                or any(c not in "0123456789abcdef" for c in signature)
                or not hmac.compare_digest(expected, signature)):
            raise PermissionError("Invalid evidence signature")
        time = _instant(now)
        issued = _instant(envelope["issued_at"])
        observed = _instant(envelope["observed_at"])
        elapsed = (time - issued).total_seconds()
        if elapsed > self.max_age_seconds or elapsed < -self.future_skew_seconds:
            raise PermissionError("Evidence issuance outside accepted window")
        if observed > issued or observed > time:
            raise ValueError("Observation cannot be in the future")
        return Evidence(envelope["tenant_id"], envelope["event_id"], envelope["source"],
                        envelope["reference"], envelope["observed_at"], envelope["state"], True)

    def ingest(self, ledger: Ledger, envelope: Mapping[str, Any], signature: str, *, now: str) -> bool:
        return ledger.observe(self.verify(envelope, signature, now=now))
