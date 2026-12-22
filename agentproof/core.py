"""Durable commitment ledger and deterministic verification policy.

All identifiers are scoped by tenant. Evidence must be supplied by a trusted
adapter configured outside the conversation. This library does not itself
authenticate adapters or execute external business transactions.
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any


def _instant(value: str) -> datetime:
    d = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if d.tzinfo is None:
        raise ValueError("Timestamps must include a timezone")
    return d.astimezone(timezone.utc)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _required(*values: str) -> None:
    if any(not isinstance(x, str) or not x.strip() for x in values):
        raise ValueError("Identifiers and source must be non-empty strings")


class Verdict(str, Enum):
    PENDING = "pending"
    UNKNOWN = "unknown"
    VERIFIED = "verified"
    CONTRADICTED = "contradicted"
    OVERDUE = "overdue"


@dataclass(frozen=True)
class Commitment:
    tenant_id: str
    commitment_id: str
    conversation_id: str
    action: str
    source: str
    reference: str
    expected: dict[str, Any]
    created_at: str
    due_at: str

    def __post_init__(self):
        _required(self.tenant_id, self.commitment_id, self.conversation_id,
                  self.action, self.source, self.reference)
        if not isinstance(self.expected, dict) or not self.expected:
            raise ValueError("Expected fields cannot be empty")
        _json(self.expected)
        if _instant(self.due_at) < _instant(self.created_at):
            raise ValueError("Deadline precedes commitment")


@dataclass(frozen=True)
class Evidence:
    tenant_id: str
    event_id: str
    source: str
    reference: str
    observed_at: str
    state: dict[str, Any]
    authoritative: bool

    def __post_init__(self):
        _required(self.tenant_id, self.event_id, self.source, self.reference)
        _instant(self.observed_at)
        if type(self.authoritative) is not bool or not isinstance(self.state, dict):
            raise ValueError("Invalid evidence")
        _json(self.state)


@dataclass(frozen=True)
class RecoveryPlan:
    verdict: Verdict
    recommendation: str
    requires_approval: bool = True
    execute: bool = False


class Ledger:
    """SQLite-backed ledger; adapter authorization is the caller's duty."""

    def __init__(self, path: str | Path = ":memory:"):
        self.db = sqlite3.connect(str(path))
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS commitments (
          tenant TEXT NOT NULL, id TEXT NOT NULL, payload TEXT NOT NULL,
          PRIMARY KEY (tenant,id)
        );
        CREATE TABLE IF NOT EXISTS evidence (
          tenant TEXT NOT NULL, id TEXT NOT NULL, source TEXT NOT NULL,
          reference TEXT NOT NULL, payload TEXT NOT NULL,
          PRIMARY KEY (tenant,id)
        );
        CREATE INDEX IF NOT EXISTS evidence_lookup
          ON evidence(tenant,source,reference);
        """)

    def close(self):
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def _insert(self, table: str, keys: tuple, payload: str) -> bool:
        # Only internal constant table names can reach this method.
        sql = {
            "commitments": "INSERT OR IGNORE INTO commitments VALUES (?,?,?)",
            "evidence": "INSERT OR IGNORE INTO evidence VALUES (?,?,?,?,?)",
        }[table]
        select = {
            "commitments": "SELECT payload FROM commitments WHERE tenant=? AND id=?",
            "evidence": "SELECT payload FROM evidence WHERE tenant=? AND id=?",
        }[table]
        with self.db:
            cur = self.db.execute(sql, (*keys, payload))
            if cur.rowcount == 1:
                return True
            existing = self.db.execute(select, keys[:2]).fetchone()
            if not existing or existing[0] != payload:
                raise ValueError("Identifier reused with differing content")
            return False

    def add(self, commitment: Commitment) -> bool:
        return self._insert("commitments", (commitment.tenant_id, commitment.commitment_id),
                            _json(asdict(commitment)))

    def observe(self, evidence: Evidence) -> bool:
        return self._insert("evidence",
                            (evidence.tenant_id, evidence.event_id, evidence.source, evidence.reference),
                            _json(asdict(evidence)))

    def get(self, tenant_id: str, commitment_id: str) -> Commitment:
        row = self.db.execute("SELECT payload FROM commitments WHERE tenant=? AND id=?",
                              (tenant_id, commitment_id)).fetchone()
        if row is None:
            raise KeyError(commitment_id)
        return Commitment(**json.loads(row[0]))

    def verify(self, tenant_id: str, commitment_id: str, *, now: str | None = None) -> dict:
        c = self.get(tenant_id, commitment_id)
        t = _instant(now or _now())
        created = _instant(c.created_at)
        if t < created:
            raise ValueError("Verification precedes commitment")
        rows = self.db.execute(
            "SELECT payload FROM evidence WHERE tenant=? AND source=? AND reference=?",
            (c.tenant_id, c.source, c.reference)).fetchall()
        observations = [Evidence(**json.loads(row[0])) for row in rows]
        relevant = [e for e in observations if e.authoritative and
                    created <= _instant(e.observed_at) <= t]
        # Compare the latest authoritative snapshot(s); contradictory simultaneous
        # snapshots are not silently resolved by arrival order.
        proof_ids = []
        if relevant:
            latest = max(_instant(e.observed_at) for e in relevant)
            snapshots = [e for e in relevant if _instant(e.observed_at) == latest]
            proof_ids = sorted(e.event_id for e in snapshots)
            match = []
            for e in snapshots:
                if any(k not in e.state for k in c.expected):
                    match.append(None)
                else:
                    match.append(all(_json(e.state[k]) == _json(v) for k, v in c.expected.items()))
            if all(x is True for x in match):
                verdict = Verdict.VERIFIED
            elif all(x is False for x in match):
                verdict = Verdict.CONTRADICTED
            else:
                verdict = Verdict.UNKNOWN
        else:
            verdict = Verdict.OVERDUE if t >= _instant(c.due_at) else Verdict.PENDING
        return {"tenant_id": tenant_id, "commitment_id": commitment_id,
                "action": c.action, "verdict": verdict.value,
                "evidence_ids": proof_ids, "over_deadline": t >= _instant(c.due_at),
                "checked_at": t.isoformat()}

    def recovery_plan(self, tenant_id: str, commitment_id: str, *, now: str | None = None) -> RecoveryPlan:
        verdict = Verdict(self.verify(tenant_id, commitment_id, now=now)["verdict"])
        messages = {
            Verdict.VERIFIED: "No recovery needed. Preserve the evidence reference.",
            Verdict.PENDING: "Wait for the deadline or poll the authoritative source.",
            Verdict.UNKNOWN: "Investigate missing or conflicting evidence. Do not retry.",
            Verdict.OVERDUE: "Escalate missed deadline; reconcile source before retrying.",
            Verdict.CONTRADICTED: "Escalate discrepancy; reconcile current state and plan an authorized, idempotent correction.",
        }
        return RecoveryPlan(verdict, messages[verdict],
                            requires_approval=verdict not in (Verdict.VERIFIED, Verdict.PENDING))
