#!/usr/bin/env python3
"""Rough PNG preview of layout.py's output (dev aid; the Whiteboard draws the real thing).
    python3 scripts/preview-layout.py live.json out.png
"""
import json, sys
from PIL import Image, ImageDraw
els = json.load(open(sys.argv[1]))
box = lambda e: (e["x"], e["y"], e["x"] + e.get("w", 8 * len(e.get("text", ""))), e["y"] + e.get("h", 20))
bs = [box(e) for e in els.values() if "x" in e]
x0, y0 = min(b[0] for b in bs) - 40, min(b[1] for b in bs) - 60
W, H = max(b[2] for b in bs) - x0 + 40, max(b[3] for b in bs) - y0 + 40
s = min(1.0, 3000 / W)
im = Image.new("RGB", (int(W * s), int(H * s)), "#1e1e1e"); d = ImageDraw.Draw(im)
P = lambda x, y: ((x - x0) * s, (y - y0) * s)
for e in els.values():
    if e["type"] == "container":
        b = box(e); d.rectangle([P(b[0], b[1]), P(b[2], b[3])], outline="#555"); d.text(P(b[0], b[1] - 26), e.get("text", ""), fill="#ccc")
for e in els.values():
    if e["type"] == "shape":
        b = box(e); fill = e.get("color") if not e.get("hollow") else None
        d.rounded_rectangle([P(b[0], b[1]), P(b[2], b[3])], 6, fill=fill, outline="#eee")
        d.multiline_text(P(b[0] + 6, b[1] + 4), e.get("text", "").replace("**", "")[:160], fill="#111" if fill else "#eee")
    elif e["type"] == "text":
        d.multiline_text(P(e["x"], e["y"]), e["text"].replace("**", "").replace("*", ""), fill="#fff")
def side(e, sd):
    b = box(e); cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    return {"top": (cx, b[1]), "bottom": (cx, b[3]), "left": (b[0], cy), "right": (b[2], cy)}[sd]
for e in els.values():
    if e["type"] != "arrow": continue
    if isinstance(e["from"], list): pts = [tuple(e["from"]), tuple(e["to"])]
    elif "bends" in e:
        a, b = els[e["from"]], els[e["to"]]; ax, ay = side(a, "right"); bx, by = side(b, "bottom")
        ba = box(a); bb = box(b); acx = (ba[0] + ba[2]) / 2; bcy = (bb[1] + bb[3]) / 2
        gx, busy = acx + e["bends"][1], bcy + e["bends"][2]
        pts = [(ax, ay), (gx, ay), (gx, busy), (bx, busy), (bx, by)]
    else:
        a = side(els[e["from"]], e["fromSide"]); b = side(els[e["to"]], e["toSide"])
        pts = [a, (a[0], b[1]), b] if e["fromSide"] in ("top", "bottom") and e["toSide"] in ("left", "right") else [a, b]
    d.line([P(*p) for p in pts], fill="#fff", width=1)
    px, py = P(*pts[-1]); d.ellipse([px - 3, py - 3, px + 3, py + 3], fill="#fff")
im.save(sys.argv[2])
