import numpy as np
rng = np.random.default_rng(11)
names = "ABCDEF"
X = {"A": (0.0, 1.1), "B": (1.05, 0.95), "C": (2.1, 1.05), "D": (0.05, 0.0), "E": (1.0, 0.05), "F": (2.0, -0.05)}
V = np.array([[*X[v], 0.0] for v in names])                         # the mesh piece lies in z = 0
EDGES = ["AB", "AD", "BE", "DE", "EF", "BC", "CF"]                    # index order = tie order
E = [(names.index(e[0]), names.index(e[1])) for e in EDGES]
def state(x):
    f = ((V - x) ** 2).sum(1)
    r = np.argsort(np.argsort(f, kind="stable"), kind="stable")
    order = sorted(range(7), key=lambda j: (max(r[E[j][0]], r[E[j][1]]), j))
    par = list(range(6)); mn = list(range(6))
    def find(a):
        while par[a] != a: a = par[a]
        return a
    T, pairs = set(), {}
    for j in order:
        a, b = find(E[j][0]), find(E[j][1])
        if a == b: continue
        young, old = (mn[a], mn[b]) if r[mn[a]] > r[mn[b]] else (mn[b], mn[a])
        pairs[EDGES[j]] = (names[young], max(f[E[j][0]], f[E[j][1]]) - f[young])   # (bth, pre-meditation)
        T.add(EDGES[j]); par[a] = b; mn[b] = old
    return frozenset(T), pairs, f
# the line of points equidistant from E, C, F is vertical through their circumcentre
e, c, fv = (np.array(X[k]) for k in "ECF")
M = np.array([[2*(c-e)[0], 2*(c-e)[1]], [2*(fv-e)[0], 2*(fv-e)[1]]])
cc = np.linalg.solve(M, [c@c - e@e, fv@fv - e@e])
print("circumcentre of E, C, F:", cc.round(3), " mean edge length ~1")
h = 0.2; best = None
for _ in range(20000):
    m = np.array([*(cc + rng.normal(0, 0.12, 2)), 0.6 + rng.normal(0, 0.05)])
    d = rng.normal(size=3); d /= np.linalg.norm(d)
    p, q = m - h/2*d, m + h/2*d
    Tp, _, _ = state(p); Tq, _, _ = state(q)
    if Tp != Tq: continue
    hits = []
    for t in np.linspace(0, 1, 401):
        T, pr, f = state((1-t)*p + t*q)
        if T != Tp: hits.append((t, T, pr))
    if not hits: continue
    sig = max((pr["CF"][1] for _, T, pr in hits if "CF" in pr and pr["CF"][0] == "F"), default=0)
    if best is None or sig > best[0]: best = (sig, p, q, hits, Tp)
sig, p, q, hits, Tp = best
print(f"segment of length {h}: p = {p.round(3)}, q = {q.round(3)}")
print("tree at p and q (equal):", sorted(Tp))
print(f"the tree differs on t in [{hits[0][0]:.3f}, {hits[-1][0]:.3f}] of the segment; there it is", sorted(hits[0][1]))
for t in (0.0, (hits[0][0]+hits[-1][0])/2, 1.0):
    T, pr, f = state((1-t)*p + t*q)
    order = "".join(names[i] for i in np.argsort(f, kind="stable"))
    who = "EF" if "EF" in pr and pr["EF"][0] == "F" else ("CF" if "CF" in pr and pr["CF"][0] == "F" else None)
    print(f"  t={t:.3f}: vertex order {order}; F's component dies at {who}, pre-meditation {pr[who][1]:.4f}" if who else
          f"  t={t:.3f}: vertex order {order}; F is not a local minimum (it dies at once)")
print(f"largest pre-meditation of the missed interchange over 20,000 random segments: {sig:.4f}")
print(f"compare: a pre-meditation scale away from the rim, e.g. f(E) - f(F) at a point above F: {state(np.array([2.0,-0.05,0.6]))[1]['EF'][1]:.3f}")
