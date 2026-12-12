import json, math
d = json.load(open("../patch.json"))
P, E, Tp, Tq, b, c = d["P"], d["E"], set(d["Tp"]), set(d["Tq"]), d["b"], d["c"]
f = lambda v: f"{v:.1f}"
# ---- panel 1: the grid in space, with the surface in cross-section
def bez(t, p0, p1, p2, p3):
    return tuple((1-t)**3*p0[k] + 3*(1-t)**2*t*p1[k] + 3*(1-t)*t**2*p2[k] + t**3*p3[k] for k in (0, 1))
C = [(0, 182), (80, 140), (150, 205), (260, 128)]
pts = [bez(i / 200, *C) for i in range(201)]
mesh = [bez(t, *C) for t in [0.04, 0.16, 0.28, 0.40, 0.52, 0.64, 0.76, 0.88, 0.98]]
p, q = (110, 105), (150, 105)
rad = min(math.dist(p, s) for s in pts)
touch = min(pts, key=lambda s: math.dist(p, s))
o = ['<svg class="where" viewBox="0 0 260 212" role="img" aria-label="Grid points in space around the surface. Two neighbouring grid points p and q are joined by a segment; the wall between them is the face perpendicular to it. A sphere grows from p until it touches the surface.">']
for gx in range(30, 231, 40):
    for gy in range(25, 186, 40):
        if (gx, gy) not in (p, q):
            o.append(f'<circle class="gpt" cx="{gx}" cy="{gy}" r="2.6"/>')
o.append(f'<path class="surf" d="M{C[0][0]},{C[0][1]} C{C[1][0]},{C[1][1]} {C[2][0]},{C[2][1]} {C[3][0]},{C[3][1]}"/>')
o.append('<polyline class="meshline" points="' + " ".join(f"{f(x)},{f(y)}" for x, y in mesh) + '"/>')
for x, y in mesh:
    o.append(f'<circle class="mv" cx="{f(x)}" cy="{f(y)}" r="3.2"/>')
o.append(f'<circle class="sphere" cx="{p[0]}" cy="{p[1]}" r="{f(rad)}"/>')
o.append(f'<line class="radius" x1="{p[0]}" y1="{p[1]}" x2="{f(touch[0])}" y2="{f(touch[1])}"/>')
o.append(f'<line class="seg" x1="{p[0]}" y1="{p[1]}" x2="{q[0]}" y2="{q[1]}"/>')
o.append(f'<line class="wall" x1="130" y1="85" x2="130" y2="125"/>')
for (x, y), name, dx in ((p, "p", -10), (q, "q", 10)):
    o.append(f'<circle class="gp" cx="{x}" cy="{y}" r="5"/>')
    o.append(f'<text class="pname" x="{x+dx}" y="{y-11}" text-anchor="middle">{name}</text>')
o.append('<text class="wlabel" x="130" y="77" text-anchor="middle">wall W<tspan baseline-shift="sub" font-size="9">pq</tspan></text>')
o.append('<text class="glabel" x="36" y="14">grid points</text>')
o.append('<text class="slabel" x="252" y="160" text-anchor="end">surface, meshed as K</text>')
o.append(f'<text class="splabel" x="{f(p[0]-rad*0.72)}" y="{f(p[1]-rad*0.78)}" text-anchor="end">sphere from p</text>')
o.append("</svg>")
space = "\n".join(o)
# ---- panels 2 and 3: the trees on a piece of K
def patch(T, title_aria, at_p):
    o = [f'<svg class="where" viewBox="0 0 260 200" role="img" aria-label="{title_aria}">']
    for e in E:
        (x1, y1), (x2, y2) = P[e[0]], P[e[1]]
        if e == b: cls = "e-b" if at_p else "e-b dash"
        elif e == c: cls = "e-c dash" if at_p else "e-c"
        else: cls = "t" if e in T else "nt"
        o.append(f'<line class="{cls}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>')
    for v, (x, y) in P.items():
        o.append(f'<circle class="mv" cx="{x}" cy="{y}" r="4"/>')
    mb = [(P[b[0]][k] + P[b[1]][k]) / 2 for k in (0, 1)]; mc = [(P[c[0]][k] + P[c[1]][k]) / 2 for k in (0, 1)]
    o.append(f'<text class="lbl-b" x="{f(mb[0]-12)}" y="{f(mb[1])}" text-anchor="end" dominant-baseline="central">b</text>')
    o.append(f'<text class="lbl-c" x="{f(mc[0]+12)}" y="{f(mc[1])}" dominant-baseline="central">c</text>')
    o.append("</svg>")
    return "\n".join(o)
tp = patch(Tp, "The tree computed at p, drawn on a piece of the mesh: nine of its nineteen edges. b is in the tree; c is not.", True)
tq = patch(Tq, "The tree computed at q on the same piece of mesh: b has left the tree and c has entered.", False)
fig = f'''    <figure class="figure-trees">
      <div class="trees">
        <div class="tree-panel">
          <h4>In space: the grid</h4>
          {space}
          <p>Grid points sit around the surface. A segment joins two neighbours, and its wall is the face between them. Nothing is added here except, in the end, kept walls.</p>
        </div>
        <div class="tree-panel">
          <h4>On the surface: T<sub>p</sub></h4>
          {tp}
          <p>The sphere from p orders the simplices of K, and Kruskal picks the tree: 9 of these 19 edges, touching all 10 vertices. p keeps it as a label.</p>
        </div>
        <div class="tree-panel">
          <h4>On the surface: T<sub>q</sub></h4>
          {tq}
          <p>The same mesh, ordered from q, gives a slightly different tree: b left and c entered. The trees differ, so the wall between p and q is kept, before pruning.</p>
        </div>
      </div>
      <figcaption>Each grid point gets its own spanning tree of the whole mesh K; the tree lives on the surface, made of K's edges and vertices. The two right panels show a small piece of K, computed from two neighbouring viewpoints. Thick edges are in the tree; orange b leaves it and blue c enters.</figcaption>
    </figure>'''
open("fig_where.html", "w").write(fig + "\n"); print("ok, sphere radius", round(rad, 1))
