#!/usr/bin/env python3
"""Draw the line drawings used in the Research and Publications sections.

These are schematics of each topic, not measurements: no axes, no numbers.
Run from the repository root; writes images/drawings/*.svg.
"""
import math
from pathlib import Path

OUT = Path("images/drawings")
INK, DIM, LIT, BG = "#EDE8E3", "#5b5650", "#4FC3F7", "#0C0A09"


def svg(name, w, h, body, bg=False):
    back = f'<rect width="{w}" height="{h}" fill="{BG}"/>' if bg else ""
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" fill="none" '
        f'stroke-linecap="round">{back}{"".join(body)}</svg>\n')


def path(d, color=DIM, width=1.5):
    return f'<path d="{d}" stroke="{color}" stroke-width="{width}"/>'


def dot(x, y, r, color=INK, opacity=1.0):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{color}" opacity="{opacity:.2f}"/>'


def constellation(cx, cy, step, rmax, shaping, color=INK):
    """64-QAM grid; probabilistic shaping makes inner points more frequent (larger)."""
    out = []
    for i in range(8):
        for j in range(8):
            x, y = i - 3.5, j - 3.5
            p = math.exp(-shaping * (x * x + y * y))
            out.append(dot(cx + x * step, cy + y * step, max(0.7, rmax * math.sqrt(p)),
                           color, 0.35 + 0.65 * math.sqrt(p)))
    return out


def mesh():
    """A mesh of Mach-Zehnder interferometers, with one input lighting its way through."""
    ys = [100 + 60 * k for k in range(6)]
    x0, col = 80, 106
    base, lit, active = [], [], {2}
    for k, y in enumerate(ys):
        base.append(path(f"M40 {y}H{x0}", INK if k in active else DIM))
    for c in range(6):
        a, pairs = x0 + c * col, [(k, k + 1) for k in range(c % 2, 5, 2)]
        used = {k for pair in pairs for k in pair}
        nxt = set(active)
        for k in range(6):
            if k not in used:
                (lit if k in active else base).append(path(f"M{a} {ys[k]}h{col}", LIT if k in active else DIM, 2 if k in active else 1.5))
        for u, v in pairs:
            on = u in active or v in active
            color, width, target = (LIT, 2, lit) if on else (DIM, 1.5, base)
            mid = (ys[u] + ys[v]) / 2
            for y, s in ((ys[u], 1), (ys[v], -1)):
                near = mid - 6 * s
                target.append(path(
                    f"M{a} {y}C{a+14} {y} {a+14} {near} {a+28} {near}"
                    f"C{a+42} {near} {a+40} {y} {a+53} {y}"
                    f"C{a+66} {y} {a+64} {near} {a+78} {near}"
                    f"C{a+92} {near} {a+92} {y} {a+col} {y}", color, width))
            target.append(f'<rect x="{a+44}" y="{ys[u]-5}" width="18" height="4" fill="{color}"/>')
            if on:
                nxt |= {u, v}
        active = nxt
    end = x0 + 6 * col
    for k, y in enumerate(ys):
        lit.append(path(f"M{end} {y}H760", LIT, 2))
        lit.append(dot(760, y, 3 + 3 * abs(math.sin(k * 1.7 + 0.6)), LIT))
    svg("mesh", 800, 500, base + lit, bg=True)


def shaped():
    svg("shaped-qam", 800, 500, constellation(400, 250, 52, 17, 0.085), bg=True)


def paper_figures():
    W, H = 240, 150

    # neural network
    layers = [(40, 3), (100, 5), (160, 5), (200, 3)]
    nodes = [[(x, 75 + (i - (n - 1) / 2) * 28) for i in range(n)] for x, n in layers]
    body = [path(f"M{a} {b:.0f}L{c} {d:.0f}", DIM, 0.8)
            for l, r in zip(nodes, nodes[1:]) for a, b in l for c, d in r]
    body += [dot(x, y, 4, LIT if x == 200 else INK) for layer in nodes for x, y in layer]
    svg("paper-nn", W, H, body)

    # two polarisations of shaped 64-QAM
    svg("paper-dualpol", W, H,
        constellation(66, 75, 13, 4.6, 0.09) + constellation(174, 75, 13, 4.6, 0.09, LIT))

    # photodiode: light in, terahertz wave out
    body = [path("M92 57L128 75L92 93Z M128 57V93 M60 75H92", INK, 2)]
    for dy in (0, 22):
        body.append(path(f"M{62+dy} {18+dy*0.3:.0f}L{86+dy} {42+dy*0.3:.0f}m-10 -2l10 2l-2 -10", LIT, 2))
    body.append(path("M128 75h14 " + "q8 -26 16 0 t16 0 " * 1 + "t16 0 t16 0 t16 0", LIT, 2))
    svg("paper-photodiode", W, H, body)

    # waveguide flange with a wave leaving it
    body = [path("M36 55h44v40H36Z M36 55l-18 -16h44l18 16 M18 39v40l18 16", INK, 1.8),
            path("M47 66h22v18H47Z", LIT, 1.8)]
    for k in range(4):
        r = 26 + 26 * k
        body.append(path(f"M{80+r*0.8:.0f} {75-r*0.55:.0f}Q{80+r*1.25:.0f} 75 {80+r*0.8:.0f} {75+r*0.55:.0f}", LIT if k < 2 else DIM, 2))
    svg("paper-wr3", W, H, body)

    # two laser lines mix down to one carrier
    body = [path("M14 120H226", DIM, 1.2),
            path("M164 120V34 M196 120V48", INK, 2.5),
            path("M52 120V62", LIT, 2.5),
            path("M178 28C160 4 80 4 56 46m-2 -12l2 12l11 -5", DIM, 1.5)]
    svg("paper-upconversion", W, H, body)

    # shaping that changes over time
    body = []
    for n, s in enumerate((0.02, 0.09, 0.22)):
        body += constellation(46 + 74 * n, 66, 7.4, 2.9, s, LIT if n == 1 else INK)
    body.append(path("M20 126H216m-8 -5l8 5l-8 5", DIM, 1.5))
    svg("paper-adaptive", W, H, body)


def multispan():
    # fibre spans (coils) with an amplifier between each
    body = [path("M10 75H230", DIM, 1.2)]
    for n in range(3):
        x = 28 + 68 * n
        for k in range(3):
            body.append(f'<circle cx="{x+9+k*7}" cy="60" r="15" stroke="{INK}" stroke-width="1.5"/>')
        if n < 2:
            body.append(path(f"M{x+44} 64L{x+62} 75L{x+44} 86Z", LIT, 2))
    svg("paper-multispan", 240, 150, body)


if __name__ == "__main__":
    multispan()
    mesh()
    shaped()
    paper_figures()
