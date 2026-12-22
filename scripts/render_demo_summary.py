"""Render a README graphic from the same deterministic demo as the HTML report.

Optional maintainer tool: python -m pip install Pillow
Run from the repository root: python -m scripts.render_demo_summary
"""
from collections import Counter
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from agentproof import Ledger
from agentproof.demo import demo_scan

W, H = 1280, 810
BG, PAPER, DARK, INK, MUTED = "#eef4f1", "#ffffff", "#103b3a", "#152f35", "#527171"
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")


def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(str(FONT_DIR / name) if (FONT_DIR / name).exists() else name, size)


def main():
    with Ledger() as ledger:
        monitor, scan = demo_scan(ledger)
        history = monitor.events(scan.tenant_id)
    counts = Counter(r["verdict"] for r in scan.commitments)
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)
    def label(x, y, text, size=18, color=INK, bold=False):
        draw.text((x, y), text, font=font(size, bold), fill=color)
    def card(x0, y0, x1, y1, color=PAPER, outline="#d8e4df", radius=16):
        draw.rounded_rectangle((x0,y0,x1,y1), radius=radius, fill=color, outline=outline, width=1)
    def badge(x, y, text, verdict):
        colors = {"verified":("#daf2e4","#266c50"), "contradicted":("#fbe5e1","#a33634"),
                  "overdue":("#fbe5e1","#a33634"), "unknown":("#fff0d6","#91560c"),
                  "pending":("#e8eeed","#516b70"), "resolved":("#daf2e4","#266c50")}
        fill, color = colors[verdict]
        width = int(draw.textlength(text, font=font(15, True)))+22
        card(x, y, x+width, y+29, fill, fill, 7)
        label(x+11, y+5, text, 15, color, True)
    # Brand and purpose
    draw.rectangle((0,0,W,177), fill=DARK)
    card(44,33,99,75,"#bcebd0","#bcebd0",10)
    label(54,40,"AP",24,DARK,True)
    label(116,35,"AgentProof",29,"#ffffff",True)
    label(44,90,"Verify the outcome, not the promise.",38,"#ffffff",True)
    label(46,141,"Durable commitment monitoring for conversational AI",19,"#afcdc3")
    label(1002,43,"SYNTHETIC DEMO",15,"#bcebd0",True)
    # KPI cards: computed, not invented
    metrics=[("Commitments",len(scan.commitments),INK),("Verified",counts["verified"],"#237454"),
             ("Needs attention",counts["overdue"]+counts["unknown"]+counts["contradicted"],"#a33634"),
             ("Pending",counts["pending"],"#536e72")]
    for i,(title,value,color) in enumerate(metrics):
        x=44+i*301
        card(x,198,x+288,288)
        label(x+17,210,title,16,MUTED,True)
        label(x+17,237,str(value),34,color,True)
    # Actual scan results as a risk-ordered table
    card(44,309,1236,698)
    label(65,326,"Commitment ledger",24,INK,True)
    label(968,334,"As of 10:11 UTC",15,MUTED)
    headers=[(65,"BUSINESS COMMITMENT"),(422,"VERDICT"),(646,"SOURCE"),(877,"LATEST EVIDENCE")]
    for x,title in headers:
        label(x,371,title,13,MUTED,True)
    order={"contradicted":0,"overdue":1,"unknown":2,"pending":3,"verified":4}
    for i,r in enumerate(sorted(scan.commitments,key=lambda v:(order[v["verdict"]],v["commitment_id"]))):
        y=400+i*46
        draw.line((62,y-5,1218,y-5),fill="#e6eee9",width=1)
        label(65,y+4,r["action"].replace("_"," ").capitalize(),19,INK,True)
        badge(422,y+1,r["verdict"].capitalize(),r["verdict"])
        label(646,y+5,r["source"],17,MUTED)
        label(877,y+5,", ".join(r["evidence_ids"]) or "No matching snapshot",16,MUTED)
    resolved=next(ev for ev in history if ev["kind"]=="resolved")
    card(44,716,1236,780,"#e2f3e9","#d0e9db",12)
    badge(62,734,"Resolved","resolved")
    label(180,731,resolved["commitment_id"],19,"#225b45",True)
    label(399,733,"Independent evidence confirmed recovery · No external action executed",17,"#376953")
    image.save("docs/assets/outcome-summary.png",optimize=True)


if __name__ == "__main__":
    main()
