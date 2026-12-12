import numpy as np, time
from mp import unpack
raw = unpack(open("cyl_out.bin", "rb").read())
pru = unpack(open("cyl_pruned.bin", "rb").read())
spd = raw[1][0][0]
V = np.array([s[1] for s in spd[0]], float)
E = np.array([s[2] for s in spd[1]], int)
FE = [s[2] for s in spd[2]]
F = np.array([sorted(set(E[e].tolist()) | set()) for e in [fe for fe in FE] for _ in [0]] if False else
             [sorted(set(np.concatenate([E[e] for e in fe]).tolist())) for fe in FE], int)
assert all(s[0] == i for i, s in enumerate(spd[1])) and all(s[0] == i for i, s in enumerate(spd[2]))
ET = [[] for _ in E]
for t, fe in enumerate(FE):
    for e in fe: ET[e].append(t)
G = np.array(raw[1][1]["Mesh"][0], float)
nV, nE, nT = len(V), len(E), len(F)
print(f"Rust complex: {nV} vertices, {nE} edges, {nT} triangles; grid {len(G)} points")
ecent = (V[E[:, 0]] + V[E[:, 1]]) / 2

def point_data(x):
    f = ((V - x) ** 2).sum(1)
    vr = np.empty(nV, int); vr[np.lexsort((np.arange(nV), f))] = np.arange(nV)
    ek = vr[E].max(1); tk = vr[F].max(1)
    eorder = np.lexsort((np.arange(nE), ek))
    par = list(range(nV)); birth = list(vr)
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    tree = np.zeros(nE, bool); bth = np.full(nE, -1); vor = np.argsort(vr)
    for e in eorder:
        a, b = find(E[e, 0]), find(E[e, 1])
        if a != b:
            if birth[a] > birth[b]: a, b = b, a
            bth[e] = vor[birth[b]]; par[b] = a; tree[e] = True
    keys = np.concatenate([ek * 3 + 1, tk * 3 + 2]); idx = np.concatenate([np.arange(nE), np.arange(nT)])
    dims = np.concatenate([np.ones(nE, int), np.full(nT, 2)])
    gorder = np.lexsort((idx, keys)); tpos = np.empty(nT, int)
    for k, s in enumerate(gorder):
        if dims[s] == 2: tpos[idx[s]] = k
    OUT = nT; dpar = list(range(nT + 1)); rep = list(tpos) + [10 ** 9]
    def dfind(a):
        while dpar[a] != a: dpar[a] = dpar[dpar[a]]; a = dpar[a]
        return a
    dth = np.full(nE, -1)
    for s in gorder[::-1]:
        if dims[s] == 1:
            e = idx[s]; ts = ET[e]
            a = dfind(ts[0]); b = dfind(ts[1] if len(ts) > 1 else OUT)
            if a != b:
                if rep[a] < rep[b]: a, b = b, a
                dth[e] = b; dpar[b] = a
    return dict(f=f, tree=tree, bth=bth, dth=dth)

t0 = time.time(); P = [point_data(x) for x in G]
print(f"trees + full pairing at all points (Python, 1 thread): {time.time()-t0:.1f}s")

class Rooted:
    def __init__(s, tree_edges):
        adj = [[] for _ in range(nV)]
        for e in tree_edges:
            a, b = E[e]; adj[a].append((b, e)); adj[b].append((a, e))
        s.tin = [0] * nV; s.tout = [0] * nV; s.pe = [-1] * nV; t = 0; seen = [False] * nV
        for r in range(nV):
            if seen[r]: continue
            st = [(r, iter(adj[r]))]; seen[r] = True; s.tin[r] = t; t += 1
            while st:
                v, it = st[-1]
                for w, e in it:
                    if not seen[w]:
                        seen[w] = True; s.pe[w] = e; s.tin[w] = t; t += 1; st.append((w, iter(adj[w]))); break
                else:
                    s.tout[v] = t; st.pop()
    def on_path(s, e, x, y):
        a, b = E[e]; ch = a if s.pe[a] == e else b
        ins = lambda v: s.tin[ch] <= s.tin[v] < s.tout[ch]
        return ins(x) != ins(y)
R = [Rooted(np.flatnonzero(p['tree'])) for p in P]

def post(pd, e):
    if pd['tree'][e]: return None
    t = pd['dth'][e]
    if t < 0 or t >= nT: return float('inf')
    return pd['f'][F[t]].max() - pd['f'][E[e]].max()
def survives(pa, pb, b, c):            # the cylinder's dim-1 settings, code rule
    if set(E[b]) & set(E[c]): return False
    if ((ecent[b] - ecent[c]) ** 2).sum() <= 0.09: return False
    return post(pa, c) >= 0.001 or post(pb, b) >= 0.001

seg = [(s[0][0], s[1][0]) for s in raw[0][1]]
rust_unpruned = {(a, b) for (a, b), s in zip(seg, raw[0][1]) if s[2]}
rust_pruned = {(s[0][0], s[1][0]) for s in pru[0][1] if s[2]}
tree_unpruned, tree_pruned = set(), set()
life_checked = life_bad = 0
for (a, b), s in zip(seg, raw[0][1]):
    pa, pb = P[a], P[b]
    out = np.flatnonzero(pa['tree'] & ~pb['tree']); inn = np.flatnonzero(pb['tree'] & ~pa['tree'])
    if len(out): tree_unpruned.add((a, b))
    cand = [(x, y) for x in out for y in inn if R[a].on_path(x, *E[y]) and R[b].on_path(y, *E[x])]
    if any(survives(pa, pb, x, y) for x, y in cand): tree_pruned.add((a, b))
    for sw, lf, lt in s[2]:              # check the stored lifetimes against the union-find pairing
        lp, lq = post(pa, sw[1]), post(pb, sw[2])
        if lp is not None and lq is not None:
            life_checked += 1
            life_bad += not (np.isclose(lp, lf) or lp == lf) or not (np.isclose(lq, lt) or lq == lt)
print(f"unpruned dim-1 walls: Rust {len(rust_unpruned)}, trees {len(tree_unpruned)}, identical: {rust_unpruned == tree_unpruned}")
print(f"pruned dim-1 walls:   Rust {len(rust_pruned)}, trees {len(tree_pruned)}, identical: {rust_pruned == tree_pruned}; "
      f"Rust only {len(rust_pruned - tree_pruned)}, trees only {len(tree_pruned - rust_pruned)}")
print(f"stored lifetimes vs union-find pairing: {life_checked - life_bad}/{life_checked} match")
