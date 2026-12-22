"""Durable, tenant-scoped local incident monitoring.

No delivery or business-side effects. The event log is a local outbox that
a trusted host can poll using its per-tenant cursor.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Any

from .core import Commitment, Ledger, Verdict, _instant, _json, _now, _required

_RISK = {
    Verdict.CONTRADICTED.value: "high",
    Verdict.OVERDUE.value: "high",
    Verdict.UNKNOWN.value: "medium",
}


@dataclass(frozen=True)
class ScanResult:
    tenant_id: str
    checked_at: str
    commitments: tuple[dict[str, Any], ...]
    events: tuple[dict[str, Any], ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class Monitor:
    """Scan a ledger and atomically persist incident transitions.

    Use an authorized, tenant-scoped local host. This is not an HTTP API,
    notification service or independently tamper-proof audit log.
    """

    def __init__(self, ledger: Ledger):
        self.ledger = ledger
        self.db = ledger.db
        if self.db.in_transaction:
            raise RuntimeError("Monitor requires an idle ledger connection")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS monitor_clock (
          tenant TEXT PRIMARY KEY, checked_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS incident_state (
          tenant TEXT NOT NULL, commitment TEXT NOT NULL,
          sequence INTEGER NOT NULL, verdict TEXT NOT NULL,
          evidence_ids TEXT NOT NULL,
          PRIMARY KEY (tenant, commitment)
        );
        CREATE TABLE IF NOT EXISTS incident_events (
          cursor INTEGER PRIMARY KEY AUTOINCREMENT,
          tenant TEXT NOT NULL, event_id TEXT NOT NULL UNIQUE,
          payload TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS incident_event_tenant
          ON incident_events(tenant, cursor);
        """)

    def scan(self, tenant_id: str, *, now: str | None = None) -> ScanResult:
        _required(tenant_id)
        time = _instant(now or _now())
        stamp = time.isoformat()
        if self.db.in_transaction:
            raise RuntimeError("Monitor requires an idle ledger connection")
        rows, events = [], []
        # Serialize scans with concurrent writers. The incident state and
        # outbox are committed together, or both rolled back.
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            clock = self.db.execute(
                "SELECT checked_at FROM monitor_clock WHERE tenant=?", (tenant_id,)
            ).fetchone()
            if clock and time < _instant(clock[0]):
                raise ValueError("Scan time precedes the latest tenant scan")
            for (payload,) in self.db.execute(
                "SELECT payload FROM commitments WHERE tenant=? ORDER BY id", (tenant_id,)
            ).fetchall():
                c = Commitment(**json.loads(payload))
                if _instant(c.created_at) > time:
                    continue
                result = self.ledger.verify(tenant_id, c.commitment_id, now=stamp)
                recovery = asdict(self.ledger.recovery_plan(tenant_id, c.commitment_id, now=stamp))
                row = dict(result, conversation_id=c.conversation_id,
                           source=c.source, reference=c.reference, due_at=c.due_at,
                           severity=_RISK.get(result["verdict"]), recovery=recovery)
                rows.append(row)
                old = self.db.execute(
                    "SELECT sequence, verdict, evidence_ids FROM incident_state "
                    "WHERE tenant=? AND commitment=?", (tenant_id, c.commitment_id)
                ).fetchone()
                previous = old[1] if old else None
                verdict = result["verdict"]
                proof = _json(result["evidence_ids"])
                if verdict in _RISK:
                    if previous not in _RISK:
                        kind = "opened"
                    elif previous != verdict or old[2] != proof:
                        kind = "updated"
                    else:
                        continue
                elif previous in _RISK and verdict == Verdict.VERIFIED.value:
                    kind = "resolved"
                else:
                    continue
                seq = (old[0] if old else 0) + 1
                event_id = "inc_" + hashlib.sha256(
                    _json([tenant_id, c.commitment_id, seq]).encode()
                ).hexdigest()
                event = {
                    "version": "agentproof.incident.v1",
                    "event_id": event_id, "tenant_id": tenant_id,
                    "commitment_id": c.commitment_id, "sequence": seq,
                    "kind": kind, "previous_verdict": previous, "verdict": verdict,
                    "severity": _RISK.get(verdict), "evidence_ids": result["evidence_ids"],
                    "checked_at": stamp, "recommendation": recovery["recommendation"],
                    "requires_approval": recovery["requires_approval"],
                }
                cursor = self.db.execute(
                    "INSERT INTO incident_events(tenant,event_id,payload) VALUES (?,?,?)",
                    (tenant_id, event_id, _json(event))
                ).lastrowid
                self.db.execute("""
                    INSERT INTO incident_state(tenant,commitment,sequence,verdict,evidence_ids)
                    VALUES (?,?,?,?,?) ON CONFLICT(tenant,commitment) DO UPDATE SET
                    sequence=excluded.sequence, verdict=excluded.verdict,
                    evidence_ids=excluded.evidence_ids
                """, (tenant_id, c.commitment_id, seq, verdict, proof))
                events.append(dict(event, cursor=cursor))
            self.db.execute("""
                INSERT INTO monitor_clock(tenant,checked_at) VALUES (?,?)
                ON CONFLICT(tenant) DO UPDATE SET checked_at=excluded.checked_at
            """, (tenant_id, stamp))
        return ScanResult(tenant_id, stamp, tuple(rows), tuple(events))

    def events(self, tenant_id: str, *, after: int = 0, limit: int = 100) -> list[dict]:
        """Read the durable outbox. Persist the last processed cursor externally."""
        _required(tenant_id)
        if type(after) is not int or after < 0 or type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("Invalid event cursor or limit")
        rows = self.db.execute(
            "SELECT cursor,payload FROM incident_events WHERE tenant=? AND cursor>? "
            "ORDER BY cursor LIMIT ?", (tenant_id, after, limit)
        )
        return [dict(json.loads(payload), cursor=cursor) for cursor, payload in rows]

    def recent_events(self, tenant_id: str, *, limit: int = 6) -> list[dict]:
        """Return the most recent tenant events in chronological order."""
        _required(tenant_id)
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("Invalid event limit")
        rows = self.db.execute(
            "SELECT cursor,payload FROM incident_events WHERE tenant=? "
            "ORDER BY cursor DESC LIMIT ?", (tenant_id, limit)
        ).fetchall()
        return [dict(json.loads(payload), cursor=cursor) for cursor, payload in reversed(rows)]
