"""Render layout.py's elements as one self-contained HTML page (the HTML board)."""
import html as H
import json
import re

PX = {"small": 14, "body": 16, "large": 28, "title": 48}      # as the Whiteboard page sets them; a card without a size is 15


def md(t):
    t = H.escape(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\*(.+?)\*", r"<i>\1</i>", t)
    return t.replace("\n", "<br>")


def box(e):
    return e["x"], e["y"], e.get("w", 0), e.get("h", 0)


def side(e, s):
    x, y, w, h = box(e)
    return {"top": (x + w / 2, y), "bottom": (x + w / 2, y + h), "left": (x, y + h / 2), "right": (x + w, y + h / 2)}[s]


def route(e, els):
    if isinstance(e["from"], list):
        return [tuple(e["from"]), tuple(e["to"]) if isinstance(e["to"], list) else side(els[e["to"]], e["toSide"])]
    a, b = els[e["from"]], els[e["to"]]
    p, q = side(a, e["fromSide"]), side(b, e["toSide"])
    if p[0] == q[0] or p[1] == q[1]:
        return [p, q]
    if e["fromSide"] in ("top", "bottom") and e["toSide"] in ("top", "bottom"):
        my = p[1] + (22 if e["fromSide"] == "bottom" else -22)
        return [p, (p[0], my), (q[0], my), q]
    return [p, (p[0], q[1]), q]


def render_html(els, title, model, placeholder_color):
    xs = [e["x"] for e in els.values() if "x" in e]
    ys = [e["y"] for e in els.values() if "y" in e]
    x0, y0 = min(xs) - 60, min(ys) - 60
    x1 = max(e["x"] + e.get("w", 700) for e in els.values() if "x" in e) + 60
    y1 = max(e["y"] + e.get("h", 80) for e in els.values() if "y" in e) + 60
    out = []
    for e in els.values():
        if e["type"] == "container":
            x, y, w, h = box(e)
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" class="band"/>'
                       f'<text x="{x + 2}" y="{y - 9}" class="bandt">{H.escape(e.get("text", ""))}</text>')
    for e in els.values():
        if e["type"] == "stroke":
            x, y, (_, _, dx, dy) = e["x"], e["y"], e["points"]
            look = "" if e.get("color", "ink") == "ink" else f' style="stroke:{e["color"]};stroke-width:{e.get("width", 2)}"'
            out.append(f'<line class="arrow" x1="{x}" y1="{y}" x2="{x + dx}" y2="{y + dy}"{look}/>')
    for e in els.values():
        if e["type"] == "arrow":
            pts = route(e, els)
            out.append('<polyline class="arrow" marker-end="url(#head)" points="' + " ".join(f"{x:.0f},{y:.0f}" for x, y in pts) + '"/>')
            if e.get("label"):
                out.append(f'<text x="{pts[-1][0] - 50}" y="{pts[-1][1] - 8}" class="bandt">{H.escape(e["label"])}</text>')
    for e in els.values():
        if e["type"] == "shape":
            x, y, w, h = box(e)
            hollow = e.get("hollow")
            stroke = "#222" if e.get("stroke", "ink") == "ink" else e["stroke"]
            rx = h / 2 if e.get("kind") == "pill" else (10 if e.get("kind") == "rounded" else 3)
            dash = ' stroke-dasharray="6 4" stroke="#555"' if e.get("color") == placeholder_color else ""
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{"#fafaf7" if hollow else e.get("color", "#fff")}" '
                       f'stroke="{stroke if hollow else "#0003"}" stroke-width="{2 if hollow else 1}"{dash}/>'
                       f'<foreignObject x="{x}" y="{y}" width="{w}" height="{h}"><div xmlns="http://www.w3.org/1999/xhtml" class="card" '
                       f'style="font-size:{PX.get(e.get("size"), 15)}px;text-align:{e.get("textAlign", "center")}"><div>{md(e.get("text", ""))}</div></div></foreignObject>')
        elif e["type"] == "image":
            x, y, w, h = box(e)
            if e["src"].startswith("data:"):
                out.append(f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="{H.escape(e["src"])}" preserveAspectRatio="xMidYMin slice"/>')
            else:                                                    # an upload of the Whiteboard's: this page can't reach it
                out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" class="band"/><text x="{x + 8}" y="{y + 20}" class="bandt">{H.escape(e.get("alt", ""))}</text>')
        elif e["type"] == "text":
            size = PX.get(e.get("size", "body"), 15)
            lines = e["text"].count("\n") + 1 + len(e["text"]) * size // (2 * e.get("wrap", 1400))
            out.append(f'<foreignObject x="{e["x"]}" y="{e["y"]}" width="{e.get("wrap", 1400)}" height="{size * 1.35 * (lines + 1)}">'
                       f'<div xmlns="http://www.w3.org/1999/xhtml" class="txt" style="font-size:{size}px">{md(e["text"])}</div></foreignObject>')
    W, Ht = x1 - x0, y1 - y0
    data = json.dumps(model, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{H.escape(title)}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{{margin:0;font-family:system-ui,sans-serif;background:#fafaf7;color:#222}}
header{{position:sticky;top:0;background:#fffe;padding:8px 14px;display:flex;gap:10px;align-items:center;border-bottom:1px solid #ddd}}
header h1{{font-size:16px;margin:0 auto 0 0}} button{{font:inherit;padding:4px 10px}}
#wrap{{overflow:auto;height:calc(100vh - 47px)}}
.band{{fill:none;stroke:#bbb}} .bandt{{font-size:13px;fill:#666}}
.arrow{{fill:none;stroke:#333;stroke-width:1.4}}
.card{{box-sizing:border-box;height:100%;padding:3px 14px;display:flex;flex-direction:column;justify-content:center;line-height:1.35;overflow:hidden;color:#111}}
.txt{{line-height:1.35;color:#222}}
</style></head><body>
<header><h1>{H.escape(title)}</h1><button id="fit">Fit width</button><button id="full">100%</button><button id="copy">Copy as prompt</button></header>
<div id="wrap"><svg id="board" xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {y0} {W} {Ht}" width="{W}" height="{Ht}">
<defs><marker id="head" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#333"/></marker></defs>
{chr(10).join(out)}
</svg></div>
<script type="application/json" id="model">{data}</script>
<script>
const svg=document.getElementById('board'),W={W},Ht={Ht};
document.getElementById('fit').onclick=()=>{{const w=document.getElementById('wrap').clientWidth-8;svg.setAttribute('width',w);svg.setAttribute('height',w*Ht/W)}};
document.getElementById('full').onclick=()=>{{svg.setAttribute('width',W);svg.setAttribute('height',Ht)}};
document.getElementById('copy').onclick=async()=>{{const b=document.getElementById('copy');const t='Here is the current event model of this region, as reference/layout.py reads it. Continue from it:\\n\\n'+document.getElementById('model').textContent;try{{await navigator.clipboard.writeText(t);b.textContent='Copied'}}catch(e){{b.textContent='Copy failed'}}}};
</script></body></html>"""
