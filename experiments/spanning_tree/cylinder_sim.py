import numpy as np, sys, time, random
from collections import Counter
from meshes import load_obj

V, F, E, TE, ET = load_obj(sys.argv[1])
G, GE = [], []
for line in open(sys.argv[2]):
    if line.startswith("v "): G.append([float(x) for x in line.split()[1:4]])
    elif line.startswith("l "):
        ids = [int(t) - 1 for t in line.split()[1:]]
        GE += list(zip(ids, ids[1:]))
G = np.array(G); GE = [(a, b) for a, b in GE if a != b]
nV, nE, nT = len(V), len(E), len(F)
ell = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1).mean()
glen = np.array([np.linalg.norm(G[a] - G[b]) for a, b in GE])
print(f"mesh: n={nV} edges={nE} tris={nT}, mean edge length l={ell:.4f}")
print(f"grid: {len(G)} points, {len(GE)} segments, segment length {glen.min():.4f}-{glen.max():.4f} = {glen.mean()/ell:.2f} l on average")
ecent = (V[E[:, 0]] + V[E[:, 1]]) / 2

def point_data(x):
    f = ((V - x) ** 2).sum(1)
    vr = np.empty(nV, int); vr[np.lexsort((np.arange(nV), f))] = np.arange(nV)
    ek = vr[E].max(1); tk = vr[F].max(1)
    eorder = np.lexsort((np.arange(nE), ek))
    epos = np.empty(nE, int); epos[eorder] = np.arange(nE)
    # forward: Kruskal with the elder rule
    par = list(range(nV)); birth = list(vr)
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    tree = np.zeros(nE, bool); bth = np.full(nE, -1)
    vert_of_rank = np.argsort(vr)
    for e in eorder:
        a, b = find(E[e, 0]), find(E[e, 1])
        if a != b:
            if birth[a] > birth[b]: a, b = b, a
            bth[e] = vert_of_rank[birth[b]]; par[b] = a; tree[e] = True
    # dual: triangles and edges in reverse filter order, outside node oldest
    keys = np.concatenate([ek * 3 + 1, tk * 3 + 2]); idx = np.concatenate([np.arange(nE), np.arange(nT)])
    dims = np.concatenate([np.ones(nE, int), np.full(nT, 2)])
    gorder = np.lexsort((idx, keys))       # forward order of edges+triangles
    tpos = np.empty(nT, int)
    for k, s in enumerate(gorder):
        if dims[s] == 2: tpos[idx[s]] = k
    OUT = nT
    dpar = list(range(nT + 1)); rep = list(tpos) + [10 ** 9]
    def dfind(a):
        while dpar[a] != a:
            dpar[a] = dpar[dpar[a]]; a = dpar[a]
        return a
    dth = np.full(nE, -1)
    for s in gorder[::-1]:
        if dims[s] == 1:
            e = idx[s]; ts = ET[e]
            a = dfind(ts[0]); b = dfind(ts[1] if len(ts) > 1 else OUT)
            if a != b:
                if rep[a] < rep[b]: a, b = b, a
                dth[e] = b; dpar[b] = a
    return dict(f=f, tree=tree, bth=bth, dth=dth, eorder=eorder, epos=epos)

t0 = time.time()
P = [point_data(x) for x in G]
print(f"trees + full pairing at all {len(G)} points: {time.time()-t0:.1f}s in Python")

ks = np.array([int((P[a]['tree'] & ~P[b]['tree']).sum()) for a, b in GE])
c = Counter(ks.tolist())
print(f"segments with a wall before pruning (k>=1): {np.mean(ks>=1)*100:.1f}%  ({(ks>=1).sum()} of {len(ks)})")
print("k distribution among walls:", {k: c[k] for k in sorted(c) if k > 0})

def evalue(pd, e): return pd['f'][E[e]].max()
def tvalue(pd, t): return pd['f'][F[t]].max()
EUC2, LIFE = 0.09, 0.001
def post(pd, e):
    """Lifetime of the loop born at e (inf if essential); None if e gives death here."""
    if pd['tree'][e]: return None
    t = pd['dth'][e]
    if t < 0 or t >= nT: return float('inf')
    return tvalue(pd, t) - evalue(pd, e)
def pre(pd, e):
    return None if not pd['tree'][e] else evalue(pd, e) - pd['f'][pd['bth'][e]]
def survives(pa, pb, b, c, rule):
    if set(E[b]) & set(E[c]): return False                      # face pruning
    if ((ecent[b] - ecent[c]) ** 2).sum() <= EUC2: return False  # Euclidean pruning (squared, as in the code)
    lp, lq = post(pa, c), post(pb, b)
    if lp is None or lq is None: return None                     # undefined: role edge gives death at that end
    if rule == "code": return lp >= LIFE or lq >= LIFE
    prp, prq = pre(pa, b), pre(pb, c)
    if prp is None or prq is None: return None
    return max(prp, prq) >= LIFE and max(lp, lq) >= LIFE         # the paper's rule

class Rooted:
    def __init__(s, tree_edges):
        adj = [[] for _ in range(nV)]
        for e in tree_edges:
            a, b = E[e]; adj[a].append((b, e)); adj[b].append((a, e))
        s.par = [-1] * nV; s.tin = [0] * nV; s.tout = [0] * nV; s.pe = [-1] * nV
        t = 0; seen = [False] * nV
        for r in range(nV):
            if seen[r]: continue
            stack = [(r, iter(adj[r]))]; seen[r] = True; s.tin[r] = t; t += 1
            while stack:
                v, it = stack[-1]
                for w, e in it:
                    if not seen[w]:
                        seen[w] = True; s.par[w] = v; s.pe[w] = e; s.tin[w] = t; t += 1
                        stack.append((w, iter(adj[w]))); break
                else:
                    s.tout[v] = t; stack.pop()
    def on_path(s, e, x, y):
        a, b = E[e]; ch = a if s.pe[a] == e else b
        ins = lambda v: s.tin[ch] <= s.tin[v] < s.tout[ch]
        return ins(x) != ins(y)

def bubble(pa, pb):
    """The code's compute_transpositions on the edge order, tracking the Kruskal tree."""
    edges = list(pa['eorder']); bpos = [pb['epos'][e] for e in edges]
    T = set(np.flatnonzero(pa['tree']).tolist()); R = Rooted(T)
    n = len(edges); faust = []; swaps = 0
    while True:
        moved = False
        for i in range(n - 1):
            if bpos[i] > bpos[i + 1]:
                e1, e2 = edges[i], edges[i + 1]; swaps += 1
                if e1 in T and e2 not in T and R.on_path(e1, *E[e2]):
                    faust.append((e1, e2)); T.remove(e1); T.add(e2); R = Rooted(T)
                edges[i], edges[i + 1] = e2, e1; bpos[i], bpos[i + 1] = bpos[i + 1], bpos[i]
                moved = True
        if not moved: break
    assert T == set(np.flatnonzero(pb['tree']).tolist())
    return faust, swaps

def canonical_pairs(pa, pb):
    out = np.flatnonzero(pa['tree'] & ~pb['tree']); inn = np.flatnonzero(pb['tree'] & ~pa['tree'])
    Ra = Rooted(np.flatnonzero(pa['tree'])); Rb = Rooted(np.flatnonzero(pb['tree']))
    return [(b, c) for b in out for c in inn if Ra.on_path(b, *E[c]) and Rb.on_path(c, *E[b])]

random.seed(0)
walls = [i for i in range(len(GE)) if ks[i] >= 1]
nowall = random.sample([i for i in range(len(GE)) if ks[i] == 0], min(60, int((ks == 0).sum())))
sample = walls if len(walls) <= int(sys.argv[3]) else random.sample(walls, int(sys.argv[3]))
t0 = time.time()
false_pos = sum(1 for i in nowall if bubble(P[GE[i][0]], P[GE[i][1]])[0])
print(f"bubble sort on {len(nowall)} segments with equal trees: {false_pos} report an interchange")
stats = Counter(); swapcounts = []; agree = Counter(); nf = []; ncand = []
for i in sample:
    a, b = GE[i]; pa, pb = P[a], P[b]
    faust, swaps = bubble(pa, pb); swapcounts.append(swaps)
    k = ks[i]; canon = canonical_pairs(pa, pb); nf.append(len(faust)); ncand.append(len(canon))
    stats["k=1" if k == 1 else "k>1"] += 1
    if k == 1:
        stats["k=1, bubble = the single exchange" if faust == canon else "k=1, bubble reports a chain or other pairs"] += 1
    stats[f"bubble reports {min(len(faust),4) if len(faust)<4 else '4+'} interchange(s)"] += 1
    if Counter(x for pr in faust for x in pr).most_common(1)[0][1] > 1: stats["some edge flips more than once"] += 1
    for rule in ("code", "paper"):
        vs = [survives(pa, pb, bb, cc, rule) for bb, cc in faust]
        ts = [survives(pa, pb, bb, cc, rule) for bb, cc in canon]
        if None in vs: stats[f"[{rule}] bubble pair with undefined lifetime"] += 1
        vw = any(v is True for v in vs); tw = any(v is True for v in ts)
        agree[(rule, vw, tw)] += 1
print(f"bubble sort on {len(sample)} wall segments: {time.time()-t0:.0f}s; edge swaps per segment: "
      f"median {int(np.median(swapcounts))}, mean {np.mean(swapcounts):.0f}")
for k in sorted(stats): print(f"  {k}: {stats[k]}")
for rule in ("code", "paper"):
    tot = sum(v for (r, _, _), v in agree.items() if r == rule)
    same = sum(v for (r, x, y), v in agree.items() if r == rule and x == y)
    print(f"  pruned with the {rule} rule: methods agree on {same}/{tot} segments; "
          f"vineyards only {agree[(rule,True,False)]}, trees only {agree[(rule,False,True)]}, "
          f"both keep {agree[(rule,True,True)]}")

print(f"  Faustian interchanges per segment (bubble): median {int(np.median(nf))}, mean {np.mean(nf):.1f}")
print(f"  candidate pairs per segment (trees): median {int(np.median(ncand))}, mean {np.mean(ncand):.1f}, max {max(ncand)}")
