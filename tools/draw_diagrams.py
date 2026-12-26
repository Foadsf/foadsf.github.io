"""Draw the few collaboration figures that have no usable original.

Writes SVG files to assets/collab in the site's own palette. The force curve is
traced from the published plot in _masters/, so the data stay as measured.

    python tools/draw_diagrams.py
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "collab"
PAPER, INK, MUTED, RULE = "#f6f3ed", "#143656", "#556170", "#d8d0c2"
TEAL, COPPER, TISSUE = "#1b6b63", "#b5651d", "#ead9c8"
FONT = 'font-family="Inter, Segoe UI, Arial, sans-serif"'


def page(body, title):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 900" width="1200" height="900" role="img" {FONT}>'
        f"<title>{title}</title>"
        '<defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">'
        f'<path d="M0 0L10 5L0 10z" fill="{MUTED}"/></marker>'
        '<marker id="c" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">'
        f'<path d="M0 0L10 5L0 10z" fill="{COPPER}"/></marker></defs>'
        f'<rect width="1200" height="900" fill="{PAPER}"/>{body}</svg>\n'
    )


def text(x, y, s, size=30, fill=INK, anchor="middle", weight=500):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'


def box(x, y, w, h, lines, accent):
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="#fff" stroke="{RULE}" stroke-width="2"/>'
    out += f'<rect x="{x}" y="{y + 22}" width="6" height="{h - 44}" rx="3" fill="{accent}"/>'
    top = y + h / 2 + 11 - (len(lines) - 1) * 19
    return out + "".join(text(x + w / 2, top + i * 38, s) for i, s in enumerate(lines))


def arrow(d, marker="a", colour=MUTED, dash=""):
    return f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="3" marker-end="url(#{marker})"{dash}/>'


def decision_model():
    """Main stages of the model, in the order of the thesis (sections 4.2.1-4.2.12)."""
    w, h, xs, ys = 300, 130, (70, 450, 830), (110, 385, 660)
    cells = [
        (0, 0, ["Design idea", "and need"], TEAL), (1, 0, ["Stakeholders"], TEAL), (2, 0, ["Technology", "readiness"], TEAL),
        (2, 1, ["Funding"], COPPER), (1, 1, ["Business fit"], COPPER), (0, 1, ["Partners and", "competition"], COPPER),
        (0, 2, ["Cost", "effectiveness"], INK), (1, 2, ["Fit with", "the buyer"], INK), (2, 2, ["Continue", "or stop"], INK),
    ]
    b = "".join(box(xs[i], ys[j], w, h, t, c) for i, j, t, c in cells)
    for j, step in ((0, 1), (1, -1), (2, 1)):
        y = ys[j] + h / 2
        for i in (0, 1):
            left, right = xs[i] + w + 10, xs[i + 1] - 10
            b += arrow(f"M{left} {y}H{right}" if step == 1 else f"M{right} {y}H{left}")
    b += arrow(f"M{xs[2] + w / 2} {ys[0] + h + 10}V{ys[1] - 10}") + arrow(f"M{xs[0] + w / 2} {ys[1] + h + 10}V{ys[2] - 10}")
    return page(b, "Main stages of the decision model")


def rotating_needle():
    b = f'<path d="M0 560H1200V900H0z" fill="{TISSUE}"/><path d="M0 560C300 560 500 560 560 590C585 603 615 603 640 590C700 560 900 560 1200 560" fill="{PAPER}" stroke="{COPPER}" stroke-width="3"/>'
    b += f'<path d="M582 130H618V738L582 786z" fill="#fff" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
    b += f'<rect x="545" y="90" width="110" height="70" rx="12" fill="{INK}"/>'
    b += arrow("M690 262C740 300 460 330 508 262", "c", COPPER)
    b = b.replace("stroke-width=\"3\" marker-end=\"url(#c)\"", "stroke-width=\"6\" marker-end=\"url(#c)\"")
    b += f'<path d="M780 380V540" stroke="{COPPER}" stroke-width="6" marker-end="url(#c)"/>'
    b += text(730, 290, "rotation", 32, INK, "start") + text(810, 470, "insertion", 32, INK, "start")
    b += text(90, 640, "soft tissue", 32, MUTED, "start")
    return page(b, "A needle that rotates while it is pushed into soft tissue")


def shielded_injection():
    b = f'<path d="M560 170V730" stroke="{INK}" stroke-width="34" stroke-linecap="round"/>'
    b += text(560, 800, "shielding", 32, MUTED)
    # syringe on a powered slide
    b += f'<rect x="640" y="520" width="470" height="26" rx="13" fill="{RULE}"/>'
    b += f'<rect x="760" y="385" width="220" height="90" rx="10" fill="#fff" stroke="{INK}" stroke-width="4"/>'
    b += f'<rect x="845" y="389" width="131" height="82" rx="6" fill="{TEAL}" opacity="0.28"/>'
    b += f'<path d="M845 389V471M845 430H700M700 390V470" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>'
    b += f'<path d="M980 418H1002V442H980zM1002 430H1110" fill="{INK}" stroke="{INK}" stroke-width="4"/>'
    b += f'<rect x="660" y="475" width="60" height="58" rx="8" fill="{COPPER}"/><rect x="800" y="475" width="140" height="58" rx="8" fill="{INK}" opacity="0.85"/>'
    b += f'<path d="M690 340H820" stroke="{COPPER}" stroke-width="6" marker-end="url(#c)"/>'
    b += text(870, 640, "powered syringe", 32, MUTED)
    # operator panel
    b += f'<rect x="120" y="360" width="270" height="180" rx="18" fill="#fff" stroke="{INK}" stroke-width="4"/>'
    b += f'<path d="M160 420H290M160 460H250" stroke="{RULE}" stroke-width="12" stroke-linecap="round"/><circle cx="335" cy="482" r="24" fill="{COPPER}"/>'
    b += text(255, 640, "operator", 32, MUTED)
    b += f'<path d="M400 450H532M588 450H645" stroke="{MUTED}" stroke-width="4" stroke-dasharray="4 14" stroke-linecap="round"/>'
    return page(b, "Remote injection from behind shielding")


def force_curve():
    source = next((ROOT / "_masters").glob("yousefi-curve.*"))
    a = np.asarray(Image.open(source).convert("RGB")).astype(int)
    blue = (a[:, :, 2] - a[:, :, 0] > 50) & (a[:, :, 2] > 120)
    # axis positions measured on the original plot: 0..35 mm and 0..2 N
    x0, x35, y0, y2 = 229, 1811, 1124, 18
    pts = []
    for x in range(x0 + 1, 1640):
        rows = np.where(blue[:, x])[0]
        if len(rows):
            pts.append(((x - x0) / (x35 - x0) * 35, (y0 - rows.min() - 3) / (y0 - y2) * 2))
    left, right, top, bottom = 150, 1110, 110, 740

    def sx(v):
        return left + v / 30 * (right - left)

    def sy(v):
        return bottom - v / 2 * (bottom - top)

    b = ""
    for v in (0, 0.5, 1, 1.5, 2):
        b += f'<path d="M{left} {sy(v):.0f}H{right}" stroke="{RULE}" stroke-width="2"/>' + text(left - 22, sy(v) + 10, f"{v:g}", 28, MUTED, "end")
    for v in (0, 10, 20, 30):
        b += text(sx(v), bottom + 46, f"{v}", 28, MUTED)
    line = "M" + "L".join(f"{sx(x):.1f} {sy(y):.1f}" for x, y in pts[::3] if x <= 30)
    b += f'<path d="{line}" fill="none" stroke="{TEAL}" stroke-width="5" stroke-linejoin="round"/>'
    b += text(left - 60, 70, "Force (N)", 28, INK, "start") + text(right, bottom + 100, "Displacement (mm)", 28, INK, "end")
    return page(b, "Measured force while a needle is pushed into soft tissue")


FIGURES = {
    "tomas-johannink-1": decision_model,
    "hashem-yousefi-2": force_curve,
}

# sketches for illustrations, kept with the originals
SKETCHES = {
    "hosseinali-ramezanpour-chari-1-sketch": rotating_needle,
    "mohammad-hossein-salimi-1-sketch": shielded_injection,
}

if __name__ == "__main__":
    for name, draw in FIGURES.items():
        (OUT / f"{name}.svg").write_text(draw(), encoding="utf-8", newline="\n")
    for name, draw in SKETCHES.items():
        (ROOT / "_masters" / f"{name}.svg").write_text(draw(), encoding="utf-8", newline="\n")
