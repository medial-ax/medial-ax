import math
P = {"A": (40, 45), "B": (120, 45), "C": (200, 45), "D": (40, 150), "E": (120, 150), "F": (200, 150)}
EDGES = ["AB", "AD", "BE", "DE", "EF", "BC", "CF"]

def ladder(ranks, edge_cls, present=None, young=(), extra="", aria="", w=240):
    present = set(present or P)
    out = [f'<svg class="gr" viewBox="0 0 {w} 196" role="img" aria-label="{aria}">']
    for e in EDGES:
        (x1, y1), (x2, y2) = P[e[0]], P[e[1]]
        out.append(f'<line class="{edge_cls.get(e, "e-future")}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>')
    for v, (x, y) in P.items():
        cls = "v" + ("" if v in present else " future") + (" young" if v in young else "")
        out.append(f'<g class="{cls}"><circle cx="{x}" cy="{y}" r="13"/>'
                   f'<text x="{x}" y="{y}" text-anchor="middle" dominant-baseline="central">{v}</text></g>')
        ry = y - 24 if y < 100 else y + 26
        out.append(f'<text class="rank" x="{x}" y="{ry}" text-anchor="middle" dominant-baseline="central">{ranks[v]}</text>')
    out.append(extra)
    out.append("</svg>")
    return "\n".join(out)

rp = dict(A=1, F=2, B=3, D=4, E=5, C=6)
rq = dict(A=1, F=2, B=3, D=4, C=5, E=6)
T = "e-tree"; L = "e-loop"
frames = [
    ("1, 2: A and F", ladder(rp, {}, present="AF", young="F",
        aria="Vertices A and F have entered; no edges yet. F's component is marked as the younger one."),
     "Two local minima, so two components, born at A and F. Every edge waits for its later vertex."),
    ("3, 4: B and D", ladder(rp, {"AB": T, "AD": T}, present="ABDF", young="F",
        aria="B and D join A's component through AB and AD."),
     "B and D join A's component through their first lower edge, AB and AD. Each new vertex dies at once."),
    ("5: E", ladder(rp, {"AB": T, "AD": T, "BE": T, "DE": L, "EF": "e-b"}, present="ABDEF",
        extra='<text class="note-o" x="160" y="138" text-anchor="middle">merge</text>',
        aria="E enters with BE, DE and EF. BE joins E, DE closes the loop A-B-E-D, and EF merges F's component into A's."),
     "E brings BE, DE, EF, in index order. BE joins E; DE closes the loop A–B–E–D. EF merges the two components, and the younger one, born at F, dies: bth(EF) = F."),
    ("6: C", ladder(rp, {"AB": T, "AD": T, "BE": T, "DE": L, "EF": T, "BC": T, "CF": L}, present="ABCDEF",
        aria="C enters: BC joins it, CF closes a second loop. The finished tree is AB, AD, BE, EF, BC."),
     "BC joins C and CF closes a second loop. Five tree edges for six vertices; the two dashed edges give birth."),
]
build = ['    <figure class="figure-trees">', '      <div class="trees four">']
for title, svg, cap in frames:
    build += ['        <div class="tree-panel">', f'          <h4>Vertex {title}</h4>', "          " + svg, f'          <p>{cap}</p>', '        </div>']
build += ['      </div>',
          '      <figcaption>Kruskal\'s algorithm on two squares of K. Numbers give the filter order of the vertices, and each edge enters with its later vertex. Solid edges are in the tree and give death; dashed edges close a loop and give birth; faint ones have not entered yet. Orange marks the younger component and the edge where it dies.</figcaption>',
          '    </figure>']

lab_b = '<text class="lbl-b" x="160" y="138" text-anchor="middle">b</text>'
lab_c = '<text class="lbl-c" x="212" y="98" dominant-baseline="central">c</text>'
swp = ladder(rp, {"AB": T, "AD": T, "BE": T, "BC": T, "EF": "e-b", "DE": L, "CF": "e-c dash"}, extra=lab_b + lab_c, w=250,
             aria="At p: E comes before C. EF is in the tree and CF closes a loop.")
swq = ladder(rq, {"AB": T, "AD": T, "BE": T, "BC": T, "CF": "e-c", "DE": L, "EF": "e-b dash"}, extra=lab_b + lab_c, w=250,
             aria="At q: C comes before E. CF is in the tree and EF closes a loop.")
swap = f'''    <figure class="figure-trees">
      <div class="trees two">
        <div class="tree-panel">
          <h4>At p</h4>
          {swp}
          <p>E comes before C, so F's component is reached through b = EF, which gives death. c = CF closes a loop.</p>
        </div>
        <div class="tree-panel">
          <h4>At q</h4>
          {swq}
          <p>C now comes before E, so c = CF reaches F first and gives death, and b = EF closes the loop. One edge left the tree and one entered; c inherits F as its partner.</p>
        </div>
      </div>
      <figcaption>The same graph at two neighbouring grid points. Between them, x crosses the bisector of E and C, so the two vertices swap order. Orange is b, the edge that leaves the tree; blue is c, the edge that enters.</figcaption>
    </figure>'''

# ---- fan for the dual union-find
cx, cy, R = 120, 104, 74
ring = [(cx + R * math.cos(math.radians(-90 + 60 * k)), cy + R * math.sin(math.radians(-90 + 60 * k))) for k in range(6)]
rank = [1, 4, 2, 6, 3, 5]
tris = [(k, (k + 1) % 6) for k in range(6)]                      # t1..t6 = (O, Rk, Rk+1)
cent = [((cx + ring[a][0] + ring[b][0]) / 3, (cy + ring[a][1] + ring[b][1]) / 3) for a, b in tris]
C_EDGE = (3, 4); D_TRI = 5
f = lambda v: f"{v:.1f}"
def fan(dual):
    o = [f'<svg class="fan" viewBox="0 0 240 214" role="img" aria-label="{"Dual graph of the fan in reverse order: the six triangles join through the spokes, and c connects them to the outside." if dual else "A fan of six triangles around a centre that enters last. The ring edge c closes the loop; the last triangle, d, fills it."}">']
    for i, (a, b) in enumerate(tris):
        cls = "tri" + (" d" if (i == D_TRI and not dual) else "") + (" faint" if dual else "")
        o.append(f'<polygon class="{cls}" points="{cx},{cy} {f(ring[a][0])},{f(ring[a][1])} {f(ring[b][0])},{f(ring[b][1])}"/>')
    for k in range(6):
        o.append(f'<line class="spoke{" faint" if dual else ""}" x1="{cx}" y1="{cy}" x2="{f(ring[k][0])}" y2="{f(ring[k][1])}"/>')
    for a, b in tris:
        cls = "ring" + (" c" if (a, b) == C_EDGE and not dual else "") + (" faint" if dual else "")
        o.append(f'<line class="{cls}" x1="{f(ring[a][0])}" y1="{f(ring[a][1])}" x2="{f(ring[b][0])}" y2="{f(ring[b][1])}"/>')
    mx, my = [(ring[3][i] + ring[4][i]) / 2 for i in (0, 1)]
    dx, dy = mx - cx, my - cy; n = math.hypot(dx, dy); dx, dy = dx / n, dy / n
    if not dual:
        for k in range(6):
            x, y = ring[k]; vx, vy = (x - cx) / R, (y - cy) / R
            o.append(f'<g class="vtx"><circle cx="{f(x)}" cy="{f(y)}" r="9"/><text x="{f(x)}" y="{f(y)}" text-anchor="middle" dominant-baseline="central">{rank[k]}</text></g>')
        o.append(f'<g class="vtx"><circle cx="{cx}" cy="{cy}" r="9"/><text x="{cx}" y="{cy}" text-anchor="middle" dominant-baseline="central">7</text></g>')
        for i, (x, y) in enumerate(cent):
            o.append(f'<text class="tlabel{" d" if i == D_TRI else ""}" x="{f(x)}" y="{f(y)}" text-anchor="middle" dominant-baseline="central">t{i+1}</text>')
        o.append(f'<text class="lbl-c" x="{f(mx + dx*18)}" y="{f(my + dy*18)}" text-anchor="middle" dominant-baseline="central">c</text>')
    else:
        for k in range(6):
            a, b = cent[k], cent[(k + 1) % 6]
            o.append(f'<line class="dedge" x1="{f(a[0])}" y1="{f(a[1])}" x2="{f(b[0])}" y2="{f(b[1])}"/>')
        for i, (a, b) in enumerate(tris):
            mx2, my2 = [(ring[a][j] + ring[b][j]) / 2 for j in (0, 1)]
            ex, ey = mx2 - cx, my2 - cy; nn = math.hypot(ex, ey); ex, ey = ex / nn, ey / nn
            end = (mx2 + ex * 20, my2 + ey * 20)
            cls = "dout" + (" c" if (a, b) == C_EDGE else "")
            o.append(f'<line class="{cls}" x1="{f(cent[i][0])}" y1="{f(cent[i][1])}" x2="{f(end[0])}" y2="{f(end[1])}"/>')
        for i, (x, y) in enumerate(cent):
            o.append(f'<circle class="dnode{" d" if i == D_TRI else ""}" cx="{f(x)}" cy="{f(y)}" r="5"/>')
        dxx, dyy = cent[D_TRI]
        o.append(f'<text class="lbl-c" x="{f(dxx - 14)}" y="{f(dyy - 12)}" text-anchor="middle" dominant-baseline="central">d</text>')
        o.append(f'<text class="lbl-c" x="{f(mx + dx*30)}" y="{f(my + dy*30)}" text-anchor="middle" dominant-baseline="central">c</text>')
        o.append('<text class="outside" x="232" y="14" text-anchor="end">outside</text>')
    o.append("</svg>")
    return "\n".join(o)
dual = f'''    <figure class="figure-trees">
      <div class="trees two">
        <div class="tree-panel">
          <h4>Forward</h4>
          {fan(False)}
          <p>The ring vertices enter in the order shown, and c closes the ring at vertex 6. The loop lasts until the disk is filled: the six triangles enter with the centre (7), in index order, so it dies at the last one, d = t6.</p>
        </div>
        <div class="tree-panel">
          <h4>Reverse, on the dual graph</h4>
          {fan(True)}
          <p>Triangles become nodes. In reverse order they arrive first and join through the spokes into one disk. c is the first ring edge, so it joins the disk to the older outside. The disk dies, and its oldest node in this order is the latest triangle forward: dth(c) = d.</p>
        </div>
      </div>
      <figcaption>Why the dual union-find gives dth. The loop born at c dies far from c, on the other side of the disk; the dual pass finds that triangle without a matrix.</figcaption>
    </figure>'''
open("fig_build.html", "w").write("\n".join(build) + "\n")
open("fig_swap.html", "w").write(swap + "\n")
open("fig_dual.html", "w").write(dual + "\n")
print("generated")
