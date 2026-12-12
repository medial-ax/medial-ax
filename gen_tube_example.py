"""Multi-panel SVG explaining the extruded-ellipse (elliptical tube) example for the
mid-sphere axis.  Throwaway figure generator; writes an .svg and nothing else."""

import math

# ---------------------------------------------------------------- geometry ---
A, B = 1.0, 0.55          # semi-axes of the cross-section
DEL, EPS = 0.09, 0.10     # displacement of x inside the cross-section

AA = ((A + DEL) ** 2 + (A - DEL) ** 2) / 2
BB = ((B - EPS) ** 2 + (B + EPS) ** 2) / 2
DD = ((A + DEL) ** 2 - (A - DEL) ** 2) / 2
EE = ((B - EPS) ** 2 - (B + EPS) ** 2) / 2

F_M1 = (B - EPS) ** 2     # nearest minimum (top)                        = m1
F_A = (B + EPS) ** 2      # second minimum  (bottom)   = a = bth(b)
F_B = (A - DEL) ** 2      # left saddle,  nearer                         = b
F_C = (A + DEL) ** 2      # right saddle, farther                        = c
F_D = 3.40                # pole of the nearer end cap  = d = dth(c)


def g(th):
    """squared distance from x to the surface point at angle th, z = 0."""
    return (AA + BB) / 2 + (AA - BB) / 2 * math.cos(2 * th) \
        + DD * math.cos(th) + EE * math.sin(th)


# ------------------------------------------------------------------ colours ---
INK, GREY, FAINT, MUTED = "#1f2933", "#9aa5b1", "#d4dae0", "#52606d"
BLUE, BLUEFILL = "#2563eb", "#dbeafe"
ORANGE, GREEN, PURPLE, RED = "#ea580c", "#15803d", "#7c3aed", "#dc2626"
SURF = "#f3f6f9"

FONT = 'font-family="Helvetica Neue, Helvetica, Arial, sans-serif"'
out = []
W, H = 1210, 1640


def add(s):
    out.append(s)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def txt(x, y, s, size=13, fill=INK, anchor="start", weight="normal", style="normal"):
    add(f'<text x="{x:.1f}" y="{y:.1f}" {FONT} font-size="{size}" fill="{fill}" '
        f'text-anchor="{anchor}" font-weight="{weight}" font-style="{style}">'
        f'{esc(s)}</text>')


def dot(x, y, r, fill, stroke="#ffffff", sw=1.6):
    add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{sw}"/>')


def ring(x, y, r, stroke, sw=3.4):
    add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#ffffff" '
        f'stroke="{stroke}" stroke-width="{sw}"/>')


def cross(x, y, s=7):
    add(f'<line x1="{x-s:.1f}" y1="{y-s:.1f}" x2="{x+s:.1f}" y2="{y+s:.1f}" '
        f'stroke="{INK}" stroke-width="2.3"/>')
    add(f'<line x1="{x-s:.1f}" y1="{y+s:.1f}" x2="{x+s:.1f}" y2="{y-s:.1f}" '
        f'stroke="{INK}" stroke-width="2.3"/>')


def panel(x, y, tag, title):
    txt(x, y, tag, 15, INK, weight="bold")
    txt(x + 22, y, title, 15, INK)


# ================================================================== canvas ===
add('<?xml version="1.0" encoding="UTF-8"?>')
add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
    f'viewBox="0 0 {W} {H}">')
add(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
add('<defs>'
    '<marker id="arg" markerWidth="9" markerHeight="9" refX="7.5" refY="3" '
    'orient="auto"><path d="M0,0 L8,3 L0,6 z" fill="#9aa5b1"/></marker>'
    '</defs>')

txt(40, 38, "The mid-sphere axis of a capped tube with elliptical cross-section",
    21, INK, weight="bold")
txt(40, 61, "Two saddles of the squared distance function from x swap roles: one "
    "merges two patches, the other closes a band around the tube.", 14, MUTED)

# ============================================= Panel A: the surface in space ===
panel(40, 100, "A", "the closed surface, and the cross-section through x")

apx, bpx = 82, 45
offx, offy = 104, -42          # half-vector along the tube, near end to centre
nx, ny = -offy, offx
nl = math.hypot(nx, ny)
nx, ny = nx / nl, ny / nl
R = math.hypot(apx * nx, bpx * ny)
t1 = math.atan2(bpx * ny / R, apx * nx / R)
ux, uy = offx / math.hypot(offx, offy), offy / math.hypot(offx, offy)

cx0, cy0 = 300, 232
fcx, fcy = cx0 - 1.75 * offx, cy0 - 1.75 * offy      # far end (long side)
bcx, bcy = cx0 + 0.80 * offx, cy0 + 0.80 * offy      # near end (short side)
CAPL, CAPS = 44, 34                                  # cap depths


def ept(cx, cy, t):
    return cx + apx * math.cos(t), cy + bpx * math.sin(t)


def arc(cx, cy, ta, tb, n=60):
    return [ept(cx, cy, ta + (tb - ta) * i / n) for i in range(n + 1)]


def bez(p0, p1, ctrl, n=40):
    return [((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * ctrl[0] + s * s * p1[0],
             (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * ctrl[1] + s * s * p1[1])
            for s in (i / n for i in range(n + 1))]


P_far_a, P_far_b = ept(fcx, fcy, t1), ept(fcx, fcy, t1 + math.pi)
P_nr_a, P_nr_b = ept(bcx, bcy, t1), ept(bcx, bcy, t1 + math.pi)
cap_near = bez(P_nr_a, P_nr_b, (bcx + ux * 2 * CAPS, bcy + uy * 2 * CAPS))
cap_far = bez(P_far_b, P_far_a, (fcx - ux * 2 * CAPL, fcy - uy * 2 * CAPL))
body = cap_near + cap_far
pts = " ".join(f"{px:.1f},{py:.1f}" for px, py in body)
add(f'<polygon points="{pts}" fill="{SURF}" stroke="{FAINT}" stroke-width="1.6"/>')
for (ex, ey) in ((bcx, bcy), (fcx, fcy)):
    add(f'<ellipse cx="{ex:.1f}" cy="{ey:.1f}" rx="{apx}" ry="{bpx}" fill="none" '
        f'stroke="{FAINT}" stroke-width="1.3" stroke-dasharray="4 4"/>')
add(f'<ellipse cx="{cx0}" cy="{cy0}" rx="{apx}" ry="{bpx}" fill="#ffffff" '
    f'fill-opacity="0.92" stroke="{INK}" stroke-width="2.4"/>')

dx_, dy_ = bcx + ux * CAPS, bcy + uy * CAPS
dot(dx_, dy_, 6, GREEN)
txt(dx_ + 12, dy_ + 16, "d", 15, GREEN, weight="bold")
for (px, py, col, lab, ddx, ddy, an) in (
        (cx0, cy0 - bpx, BLUE, "m₁", 0, -12, "middle"),
        (cx0, cy0 + bpx, BLUE, "a", 0, 23, "middle"),
        (cx0 - apx, cy0, ORANGE, "b", -14, 5, "end"),
        (cx0 + apx, cy0, PURPLE, "c", 14, 5, "start")):
    dot(px, py, 6, col)
    txt(px + ddx, py + ddy, lab, 15, col, anchor=an, weight="bold")
cross(cx0, cy0)
txt(cx0 + 13, cy0 - 9, "x", 15, INK, weight="bold", style="italic")

txt(70, 360, "Both ends are capped, so the surface is closed.  Two minima "
    "m₁, a and two saddles b, c lie", 13, MUTED)
txt(70, 378, "in the plane of x.  The maxima are on the two caps; d is the pole "
    "of the nearer one.", 13, MUTED)

# ========================================= Panel B: cross-section, distances ===
panel(640, 100, "B", "the four critical points of the cross-section, seen from x")

bcx0, bcy0 = 890, 232
arx, bry = 150, 82
px_, py_ = bcx0 - DEL * arx, bcy0 - EPS * arx

add(f'<ellipse cx="{bcx0}" cy="{bcy0}" rx="{arx}" ry="{bry}" fill="{SURF}" '
    f'stroke="{INK}" stroke-width="2.4"/>')
for (qx, qy, col, lab, dlab, ddx, ddy, an, lx, ly) in (
        (bcx0, bcy0 - bry, BLUE, "m₁", "B−ε", 0, -13, "middle", 12, -24),
        (bcx0, bcy0 + bry, BLUE, "a", "B+ε", 0, 25, "middle", 12, 42),
        (bcx0 - arx, bcy0, ORANGE, "b", "A−δ", -14, 5, "end", -58, -9),
        (bcx0 + arx, bcy0, PURPLE, "c", "A+δ", 14, 5, "start", 64, -9)):
    add(f'<line x1="{px_:.1f}" y1="{py_:.1f}" x2="{qx:.1f}" y2="{qy:.1f}" '
        f'stroke="{col}" stroke-width="1.4" opacity="0.65"/>')
    dot(qx, qy, 6.5, col)
    txt(qx + ddx, qy + ddy, lab, 15, col, anchor=an, weight="bold")
    txt(px_ + lx, py_ + ly, dlab, 12, col, anchor="middle")
cross(px_, py_)
txt(px_ - 11, py_ - 10, "x", 15, INK, anchor="end", weight="bold", style="italic")

txt(640, 360, "x sits just left of centre and just above it, so the four values "
    "are ordered", 13, MUTED)
txt(640, 378, "f(m₁) < f(a) < f(b) < f(c):  the left saddle b is reached "
    "before the right saddle c.", 13, MUTED)

# ===================================== Panel C: the unrolled wall, growing ===
panel(40, 424, "C", "the covered part of the tube wall, unrolled, as the sphere "
      "around x grows")

RW, RH, CY = 232, 162, 452
ZMAX = 1.25
zs = RH / (2 * ZMAX)

stages = [(0.26, "r² = 0.26", "m₁ appears", "β₀ = 1", BLUE),
          (0.52, "r² = 0.52", "a appears — birth", "β₀ = 2", BLUE),
          (0.95, "r² = 0.95", "b merges them — death",
           "β₀ = 1,  β₁ = 0", ORANGE),
          (1.25, "r² = 1.25", "c closes the band — birth",
           "β₀ = 1,  β₁ = 1", PURPLE)]

for k, (r2, rlab, event, betti, ecol) in enumerate(stages):
    ox, oy = 70 + k * (RW + 56), CY

    def X(th, _ox=ox):
        return _ox + th / (2 * math.pi) * RW

    def Z(z, _oy=oy):
        return _oy + RH / 2 - z * zs

    add(f'<rect x="{ox}" y="{oy}" width="{RW}" height="{RH}" fill="{SURF}" '
        f'stroke="{GREY}" stroke-width="1.2"/>')

    runs, cur = [], []
    for i in range(481):
        th = 2 * math.pi * i / 480
        v = r2 - g(th)
        if v > 0:
            cur.append((th, math.sqrt(v)))
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    for run in runs:
        top = " ".join(f"{X(t):.1f},{Z(min(h, ZMAX)):.1f}" for t, h in run)
        bot = " ".join(f"{X(t):.1f},{Z(-min(h, ZMAX)):.1f}" for t, h in reversed(run))
        add(f'<polygon points="{top} {bot}" fill="{BLUEFILL}" stroke="{BLUE}" '
            f'stroke-width="1.8" stroke-linejoin="round"/>')

    for ex in (ox, ox + RW):
        add(f'<line x1="{ex}" y1="{oy}" x2="{ex}" y2="{oy+RH}" stroke="{PURPLE}" '
            f'stroke-width="2.6" stroke-dasharray="6 4"/>')
    for (ey, lab) in ((oy, "rim of the far cap"), (oy + RH, "rim of the cap at d")):
        add(f'<line x1="{ox}" y1="{ey}" x2="{ox+RW}" y2="{ey}" stroke="{GREEN}" '
            f'stroke-width="2.2" stroke-dasharray="2 4" opacity="0.8"/>')
    for th, col, lab in ((0.0, PURPLE, "c"), (math.pi / 2, BLUE, "m₁"),
                         (math.pi, ORANGE, "b"), (3 * math.pi / 2, BLUE, "a")):
        if th == 0.0:
            dot(X(0.0), Z(0), 5.5, col)
            dot(X(2 * math.pi), Z(0), 5.5, col)
            txt(ox - 8, Z(0) + 4, lab, 13, col, anchor="end", weight="bold")
            txt(ox + RW + 8, Z(0) + 4, lab, 13, col, weight="bold")
        else:
            dot(X(th), Z(0), 5.5, col)
            txt(X(th), oy + 14, lab, 13, col, anchor="middle", weight="bold")

    txt(ox + RW / 2, oy - 9, rlab, 13, MUTED, anchor="middle")
    txt(ox + RW / 2, oy + RH + 22, event, 13.5, ecol, anchor="middle", weight="bold")
    txt(ox + RW / 2, oy + RH + 40, betti, 12.5, MUTED, anchor="middle")

txt(70, CY + RH + 72, "Horizontal: the angle θ once around the tube — the "
    "two purple edges are the same points, glued.  Vertical: position z along the "
    "tube; the green", 13, MUTED)
txt(70, CY + RH + 90, "edges are where the wall meets the two caps.  b joins two "
    "separate patches, so a component dies; c joins one patch to itself across the "
    "seam, so a band is born.", 13, MUTED)

# ========================================= Panel D: where the band dies, at d ===
panel(40, 790, "D", "zooming out along the tube: the band dies at the maximum d")

S = 48.0
zax, yax = 430, 900                       # tube axis, at the height of the axis
xz, xy = zax, yax + DEL * S               # x, offset towards b
r_c = S * (A + DEL)
r_d = math.sqrt(F_D) * S
zr = xz + math.sqrt(max(r_d ** 2 - (xy - yax) ** 2, 1.0)) - S   # right cylinder end
zl = xz - 250

add(f'<clipPath id="cpd"><circle cx="{xz:.1f}" cy="{xy:.1f}" r="{r_d:.1f}"/>'
    f'</clipPath>')
cap = (f'M {zl:.1f} {yax-S:.1f} L {zr:.1f} {yax-S:.1f} '
       f'A {S} {S} 0 0 1 {zr:.1f} {yax+S:.1f} L {zl:.1f} {yax+S:.1f} '
       f'A {S} {S} 0 0 1 {zl:.1f} {yax-S:.1f} Z')
add(f'<path d="{cap}" fill="{SURF}" stroke="{INK}" stroke-width="2.2"/>')
add(f'<path d="{cap}" fill="{BLUEFILL}" stroke="none" clip-path="url(#cpd)" '
    f'opacity="0.95"/>')
add(f'<path d="{cap}" fill="none" stroke="{INK}" stroke-width="2.2"/>')
for (rr, col, dash) in ((r_c, PURPLE, "5 4"), (r_d, GREEN, "7 5")):
    add(f'<circle cx="{xz:.1f}" cy="{xy:.1f}" r="{rr:.1f}" fill="none" '
        f'stroke="{col}" stroke-width="1.8" stroke-dasharray="{dash}"/>')
dot(xz, yax + S, 6.5, ORANGE)
txt(xz - 10, yax + S + 20, "b", 15, ORANGE, anchor="end", weight="bold")
dot(xz, yax - S, 6.5, PURPLE)
txt(xz - 10, yax - S - 10, "c", 15, PURPLE, anchor="end", weight="bold")
dot(zr + S, yax, 6.5, GREEN)
txt(zr + S + 12, yax + 5, "d", 15, GREEN, weight="bold")
cross(xz, xy)
txt(xz + 13, xy - 10, "x", 15, INK, weight="bold", style="italic")
txt(xz - r_c - 12, xy + r_c + 10, "r² = f(c):  band born", 12, PURPLE, anchor="end")
txt(xz - r_d - 10, xy - r_d + 24, "r² = f(d):  band dies", 12, GREEN, anchor="end")

TX = 740
txt(TX, 848, "The same tube seen from the side, with the short axis towards the "
    "viewer.", 13, MUTED)
txt(TX, 870, "At r² = f(c) the covered set is a narrow band around the tube "
    "(purple circle).", 13, MUTED)
txt(TX, 892, "The band separates the surface into a short right part and a long "
    "left part.", 13, MUTED)
txt(TX, 914, "As r grows the band widens; the loop dies the moment one side is "
    "covered", 13, MUTED)
txt(TX, 936, "completely.  That is the near cap, and its last point is the "
    "maximum d.", 13, MUTED)
txt(TX, 962, "Post = f(d) − f(c) is the width of the green ring over the "
    "purple one.", 13, GREEN)

# ====================================== Panel E: crossing the axis swaps them ===
panel(40, 1035, "E", "move x across the centre and the two saddles trade roles")

DY = 1060
for side, label, sgn in ((0, "x left of centre", -1), (1, "x right of centre", +1)):
    ox = 70 + side * 580
    ccx, ccy = ox + 215, DY + 96
    arx2, bry2 = 136, 72
    qx, qy = ccx + sgn * 0.11 * arx2, ccy - 0.10 * arx2

    add(f'<ellipse cx="{ccx}" cy="{ccy}" rx="{arx2}" ry="{bry2}" fill="{SURF}" '
        f'stroke="{INK}" stroke-width="2.2"/>')
    add(f'<line x1="{ccx-arx2-30}" y1="{ccy}" x2="{ccx+arx2+30}" y2="{ccy}" '
        f'stroke="{GREY}" stroke-width="1.6" stroke-dasharray="3 5"/>')
    add(f'<line x1="{ccx}" y1="{ccy-bry2-30}" x2="{ccx}" y2="{ccy+bry2+30}" '
        f'stroke="{RED}" stroke-width="2" stroke-dasharray="7 5"/>')
    for (sx2, lab, col, is_left) in ((ccx - arx2, "b", ORANGE, True),
                                     (ccx + arx2, "c", PURPLE, False)):
        near = is_left if sgn < 0 else (not is_left)
        if near:
            dot(sx2, ccy, 7.5, col)
            role = ["merges", "(death)"]
        else:
            ring(sx2, ccy, 7, col)
            role = ["closes band", "(birth)"]
        anch = "end" if is_left else "start"
        off = -18 if is_left else 18
        txt(sx2 + off, ccy - 16, lab, 15, col, anchor=anch, weight="bold")
        for j, line in enumerate(role):
            txt(sx2 + off, ccy + 5 + 15 * j, line, 11.5, col, anchor=anch)
    for yy in (ccy - bry2, ccy + bry2):
        dot(ccx, yy, 5.5, BLUE)
    cross(qx, qy, 6)
    txt(qx, qy - 12, "x", 14, INK, anchor="middle", weight="bold", style="italic")
    txt(ccx, DY + 10, label, 14, INK, anchor="middle", weight="bold")

txt(70, DY + 212, "The two axes are perpendicular sheets through the same tube:",
    13, MUTED)
txt(70, DY + 232, "red — where the two saddles tie:  the mid-sphere axis",
    13, RED)
txt(70, DY + 252, "grey — where the two minima tie:  the medial axis", 13, MUTED)

# ====================================== Panel F: the pairing, before and after ===
EY = 1375
panel(40, EY - 18, "F", "the pairing before and after — b and c swap partners")

BARW, vmin, vmax = 420, 0.10, 3.70


def vx(v, ox):
    return ox + (v - vmin) / (vmax - vmin) * BARW


for side, title in ((0, "before  (x left of centre)"),
                    (1, "after  (x right of centre)")):
    ox, oy = 80 + side * 580, EY + 22
    txt(ox, EY + 8, title, 14, INK, weight="bold")
    add(f'<line x1="{ox}" y1="{oy+74}" x2="{ox+BARW+26}" y2="{oy+74}" '
        f'stroke="{GREY}" stroke-width="1.4" marker-end="url(#arg)"/>')
    txt(ox + BARW + 32, oy + 79, "f", 13, MUTED, style="italic")

    sl, sr = (("b", ORANGE), ("c", PURPLE)) if side == 0 else \
             (("c", PURPLE), ("b", ORANGE))
    marks = [(F_M1, "m₁", BLUE), (F_A, "a", BLUE), (F_B, sl[0], sl[1]),
             (F_C, sr[0], sr[1]), (F_D, "d", GREEN)]
    bars = [(F_A, F_B, BLUE, 0, "Pre"), (F_C, F_D, PURPLE, 1, "Post")]

    for (v, lab, col) in marks:
        add(f'<line x1="{vx(v,ox):.1f}" y1="{oy+6}" x2="{vx(v,ox):.1f}" '
            f'y2="{oy+74}" stroke="{col}" stroke-width="1.1" stroke-dasharray="3 3" '
            f'opacity="0.5"/>')
        dot(vx(v, ox), oy + 74, 5, col)
        txt(vx(v, ox), oy + (108 if lab == "m₁" else 93), lab, 13, col,
            anchor="middle", weight="bold")
    for (v1, v2, col, row, lab) in bars:
        yy = oy + 18 + row * 26
        add(f'<line x1="{vx(v1,ox):.1f}" y1="{yy}" x2="{vx(v2,ox):.1f}" y2="{yy}" '
            f'stroke="{col}" stroke-width="7" stroke-linecap="round" opacity="0.85"/>')
        txt((vx(v1, ox) + vx(v2, ox)) / 2, yy - 9, lab, 12, col, anchor="middle")

txt(70, EY + 160, "Before:  a is killed by b, and c is killed by d.        After:  "
    "a is killed by c, and b is killed by d.   The two saddles have swapped their "
    "global types.", 13, MUTED)
txt(70, EY + 180, "Pre = f(b) − f(a) is how long the second patch lived "
    "before b merged it.   Post = f(d) − f(c) is how long the band lived "
    "before the cap at d filled it in.", 13, MUTED)
txt(70, EY + 200, "Pruning keeps the interchange only when both are large.",
    13, MUTED)

LY = EY + 242
items = [(BLUE, "minimum", "dot"), (GREEN, "maximum", "dot"),
         (ORANGE, "the left saddle b", "dot"), (PURPLE, "the right saddle c", "ring"),
         (GREY, "filled = gives death (merge)   •   ring = gives birth (loop)",
          "none")]
lx = 70
for (col, lab, kind) in items:
    if kind == "dot":
        dot(lx + 6, LY - 4, 6, col)
        lx += 18
    elif kind == "ring":
        ring(lx + 6, LY - 4, 5.5, col)
        lx += 18
    txt(lx, LY, lab, 12.5, MUTED)
    lx += 28 + len(lab) * 6.7

add("</svg>")

path = "/Users/martin.thoresen@cognitedata.com/priv/medial-ax/tube-example.svg"
with open(path, "w", encoding="utf-8") as fh:
    fh.write("\n".join(out))
print("wrote", path)
