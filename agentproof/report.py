"""Generate a self-contained, read-only HTML incident report."""
from __future__ import annotations

from collections import Counter
from html import escape
from typing import Iterable

from .monitor import ScanResult

STYLE = """
:root{color-scheme:light;font-family:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:#172d36;background:#f4f7f6}
*{box-sizing:border-box}body{margin:0}main{max-width:1250px;margin:auto;padding:34px 38px 48px}.brand{font-size:19px;font-weight:750;letter-spacing:-.6px}.brand b{background:#123b3b;color:#b7f2cf;padding:4px 8px;border-radius:7px;margin-right:9px}
header{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #d8e2df;padding-bottom:22px}
.tag{font-size:12px;font-weight:700;padding:6px 10px;border-radius:7px;background:#e4ece9;color:#42665b}
.hero{display:flex;justify-content:space-between;align-items:flex-end;margin:32px 0 23px;gap:20px}h1{font-size:32px;letter-spacing:-1.25px;margin:0 0 8px}p{margin:0;color:#566e72;font-size:14px;line-height:1.5}.metadata{text-align:right;font-size:12px;overflow-wrap:anywhere}
.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-bottom:24px}.stat,.panel{background:#fff;border:1px solid #dbe5e2;border-radius:12px;box-shadow:0 2px 8px #15382b05}.stat{padding:18px}.stat span{color:#536b6e;font-size:12px;font-weight:650}.stat strong{display:block;font-size:31px;margin-top:8px;letter-spacing:-1px}.green{color:#237454}.red{color:#a13a37}.amber{color:#94540e}.panel{overflow:hidden}.sectionhead{padding:20px 22px;display:flex;align-items:center;justify-content:space-between;gap:8px;border-bottom:1px solid #e2e9e6}h2{font-size:17px;margin:0;letter-spacing:-.35px}.sectionhead small{color:#647a7d;font-size:12px}
.tablewrap{overflow-x:auto}table{width:100%;border-collapse:collapse;text-align:left;font-size:13px;min-width:760px}th{background:#f8faf9;color:#61767a;font-weight:650;font-size:11px;text-transform:uppercase;letter-spacing:.45px}th,td{padding:14px 18px;border-bottom:1px solid #e5ece9;vertical-align:top}tr:last-child td{border-bottom:0}.primary{font-weight:700;overflow-wrap:anywhere}.secondary{font-size:11px;color:#647a7d;margin-top:5px;overflow-wrap:anywhere}.badge{display:inline-block;font-size:11px;font-weight:700;border-radius:5px;padding:5px 8px;white-space:nowrap;background:#eaf0ef;color:#4e6469}.verified,.resolved{background:#e2f3e8;color:#237454}.overdue,.contradicted,.opened{background:#fde9e5;color:#a13a37}.unknown,.updated{background:#fff0d7;color:#94540e}.bottom{display:grid;grid-template-columns:1.1fr .9fr;gap:14px;margin-top:16px}.events{list-style:none;padding:0;margin:0}.events li{display:grid;grid-template-columns:86px 1fr auto;gap:10px;align-items:center;padding:12px 20px;border-bottom:1px solid #e5ece9;font-size:12px}.events li:last-child{border-bottom:0}.events time{color:#657c7c;font-size:11px}.safety{padding:20px 22px}.safety h2{margin-bottom:10px}.safety p+p{margin-top:10px}.empty{padding:22px;color:#647a7d}.foot{margin-top:18px;font-size:12px;color:#647a7d;line-height:1.5}
@media(max-width:800px){main{padding:22px 16px}.hero{align-items:flex-start;flex-direction:column}.metadata{text-align:left}.stats{grid-template-columns:repeat(2,1fr)}.bottom{grid-template-columns:1fr}h1{font-size:27px}.events li{grid-template-columns:74px 1fr}.events time{grid-column:2}}
"""


def _e(value: object) -> str:
    return escape(str(value), quote=True)


def _badge(value: str) -> str:
    # CSS classification only for known internal values.
    allowed = {"verified", "contradicted", "overdue", "pending", "unknown",
               "opened", "updated", "resolved"}
    cls = value if value in allowed else ""
    return f'<span class="badge {cls}">{_e(value.capitalize())}</span>'


def render_html(scan: ScanResult, events: Iterable[dict] = (), *, synthetic: bool = False) -> str:
    """Render only escaped, structured metadata; no raw transcripts or state values."""
    counts = Counter(row["verdict"] for row in scan.commitments)
    risk = counts["contradicted"] + counts["overdue"] + counts["unknown"]
    metrics = (
        ("Commitments", len(scan.commitments), ""),
        ("Verified", counts["verified"], "green"),
        ("Needs attention", risk, "red"),
        ("Pending", counts["pending"], "amber"),
    )
    cards = "".join(f'<div class="stat"><span>{label}</span><strong class="{cls}">{value}</strong></div>'
                    for label, value, cls in metrics)
    order = {"contradicted": 0, "overdue": 1, "unknown": 2, "pending": 3, "verified": 4}
    rows = []
    for row in sorted(scan.commitments, key=lambda r: (order.get(r["verdict"], 9), r["commitment_id"])):
        proof = ", ".join(row["evidence_ids"]) or "No matching snapshot"
        rows.append(
            '<tr><td><div class="primary">' + _e(row["action"].replace("_", " ").capitalize()) +
            '</div><div class="secondary">' + _e(row["commitment_id"]) +
            '</div></td><td>' + _badge(row["verdict"]) +
            '</td><td><div class="primary">' + _e(row["source"]) +
            '</div><div class="secondary">' + _e(proof) +
            '</div></td><td>' + _e(row["recovery"]["recommendation"]) + '</td></tr>')
    recent = list(events)[-6:][::-1]
    items = "".join(
        f'<li>{_badge(ev["kind"])}<span><strong>{_e(ev["commitment_id"])}</strong>'
        f'<div class="secondary">{_e(ev["verdict"])}</div></span>'
        f'<time>{_e(ev["checked_at"][11:19])} UTC</time></li>'
        for ev in recent
    ) or '<li class="empty">No incident changes recorded.</li>'
    mode = "Synthetic demonstration" if synthetic else "Local ledger snapshot"
    if not rows:
        rows.append('<tr><td colspan="4" class="empty">No commitments as of this scan.</td></tr>')
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AgentProof | Outcome monitor</title><style>{STYLE}</style></head>
<body><main><header><div class="brand"><b>AP</b>AgentProof</div><span class="tag">{mode}</span></header>
<section class="hero"><div><h1>Outcome monitor</h1><p>Independent evidence for the promises your agents make.</p></div>
<p class="metadata">Tenant: <strong>{_e(scan.tenant_id)}</strong><br>As of {_e(scan.checked_at)}</p></section>
<div class="stats">{cards}</div>
<section class="panel"><div class="sectionhead"><h2>Commitment ledger</h2><small>Risk-first · read-only</small></div>
<div class="tablewrap"><table><thead><tr><th>Business commitment</th><th>Verdict</th><th>Source / evidence</th><th>Recommended next step</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div></section>
<div class="bottom"><section class="panel"><div class="sectionhead"><h2>Recent incident transitions</h2><small>Durable local outbox</small></div>
<ul class="events">{items}</ul></section>
<section class="panel safety"><h2>Recovery boundary</h2><p>Recommendations only. AgentProof never retries, cancels, refunds or changes a business record.</p>
<p>Verified means the latest applicable authoritative evidence matched the expected state at scan time. Confirm source state before acting.</p></section></div>
<p class="foot">Read-only report · No live recording or transaction execution · Keep report files within your authorized environment.</p></main></body></html>'''
