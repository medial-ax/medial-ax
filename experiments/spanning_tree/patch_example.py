import itertools, math, json
P = dict(a=(30, 100), b=(75, 45), c=(140, 30), d=(205, 55), e=(235, 120), f=(190, 170), g=(115, 175), h=(55, 155), i=(110, 100), k=(170, 108))
TRI = ["abi", "bci", "cki", "cdk", "dek", "efk", "fgk", "gik", "ghi", "hai"]
E = sorted({tuple(sorted((t[x], t[(x + 1) % 3]))) for t in TRI for x in range(3)})
V = list(P)
assert len(V) - len(E) + len(TRI) == 1                       # a disk
def tree(src):
    f = {v: (P[v][0] - src[0]) ** 2 + (P[v][1] - src[1]) ** 2 + src[2] ** 2 for v in V}
    rank = {v: r for r, v in enumerate(sorted(V, key=lambda v: (f[v], v)))}
    order = sorted(range(len(E)), key=lambda j: (max(rank[E[j][0]], rank[E[j][1]]), j))
    par = {v: v for v in V}
    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    T = set()
    for j in order:
        x, y = find(E[j][0]), find(E[j][1])
        if x != y: par[x] = y; T.add(E[j])
    return T, rank
def path_has(T, u, v, edge):
    adj = {x: [] for x in V}
    for s, t in T: adj[s].append(t); adj[t].append(s)
    prev = {u: None}; st = [u]
    while st:
        x = st.pop()
        for y in adj[x]:
            if y not in prev: prev[y] = x; st.append(y)
    x = v
    while prev[x] is not None:
        if tuple(sorted((x, prev[x]))) == edge: return True
        x = prev[x]
    return False
best = None
for px, py, qx, qy in itertools.product(range(-60, 320, 20), range(-60, 260, 20), range(-60, 320, 20), range(-60, 260, 20)):
    if abs(px - qx) + abs(py - qy) != 20: continue           # neighbouring probe points
    Tp, rp = tree((px, py, 60)); Tq, rq = tree((qx, qy, 60))
    out, inn = Tp - Tq, Tq - Tp
    if len(out) == 1 and len(inn) == 1:
        (b,), (c,) = out, inn
        if set(b) & set(c): continue                          # want b, c far apart
        if path_has(Tp, c[0], c[1], b) and path_has(Tq, b[0], b[1], c):
            dist = math.dist([(P[b[0]][k] + P[b[1]][k]) / 2 for k in (0, 1)], [(P[c[0]][k] + P[c[1]][k]) / 2 for k in (0, 1)])
            if best is None or dist > best[0]: best = (dist, (px, py), (qx, qy), sorted(Tp), sorted(Tq), b, c)
dist, p, q, Tp, Tq, b, c = best
print("edges:", len(E), "tree size:", len(Tp))
print("p", p, "q", q, "b (leaves)", b, "c (enters)", c, "distance between them", round(dist))
print("T_p", ["".join(e) for e in Tp]); print("T_q", ["".join(e) for e in Tq])
json.dump(dict(P=P, TRI=TRI, E=["".join(e) for e in E], Tp=["".join(e) for e in Tp], Tq=["".join(e) for e in Tq], b="".join(b), c="".join(c)), open("patch.json", "w"))
