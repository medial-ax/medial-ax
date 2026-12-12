"""Follow x continuously along real cylinder segments. Between consecutive bisector crossings the
filter is constant, so rebuild the Kruskal tree once per crossing and count what changed:
relabels (Faustian interchanges: a tree edge swapped for another, same clusters) and rotations
(a cluster of the hierarchy replaced by another)."""
import numpy as np, random, sys
from meshes import load_obj
V, F, E, TE, ET = load_obj(sys.argv[1])
G, GE = [], []
for line in open(sys.argv[2]):
    if line.startswith("v "): G.append([float(x) for x in line.split()[1:4]])
    elif line.startswith("l "):
        ids = [int(t) - 1 for t in line.split()[1:]]; GE += list(zip(ids, ids[1:]))
G = np.array(G); nV, nE = len(V), len(E)
rng = np.random.default_rng(3); key = rng.integers(1, 2**62, nV)       # random hash per vertex

def ktree(x):
    f = ((V - x) ** 2).sum(1)
    vr = np.empty(nV, int); vr[np.lexsort((np.arange(nV), f))] = np.arange(nV)
    order = np.lexsort((np.arange(nE), vr[E].max(1)))
    par = list(range(nV)); h = [int(k) for k in key]; depth = [0] * nV
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    T = set(); clusters = set(); single = 0
    for e in order:
        a, b = find(E[e, 0]), find(E[e, 1])
        if a == b: continue
        T.add(int(e)); par[a] = b; h[b] ^= h[a]; clusters.add(h[b])
        depth[b] = max(depth[a], depth[b]) + 1
        single += (h[a] in key) or False
    return T, clusters, max(depth)

def depth_stats():
    ds = [ktree(G[i])[2] for i in random.sample(range(len(G)), 40)]
    return min(ds), int(np.median(ds)), max(ds)

random.seed(5)
lo, med, hi = depth_stats()
print(f"Kruskal tree depth at 40 grid points: min {lo}, median {med}, max {hi} (n = {nV}; a balanced tree would be about {int(np.ceil(np.log2(nV)))})")
tot = dict(cross=0, changed=0, relabel=0, rot=0, rot_cross=0)
segs = random.sample(GE, int(sys.argv[3]))
for a, b in segs:
    p, q = G[a], G[b]
    fp, fq = ((V - p) ** 2).sum(1), ((V - q) ** 2).sum(1)
    dp = fp[:, None] - fp[None, :]; dq = fq[:, None] - fq[None, :]
    iu = np.triu_indices(nV, 1)
    sw = np.sign(dp[iu]) != np.sign(dq[iu])
    t = dp[iu][sw] / (dp[iu][sw] - dq[iu][sw])                         # crossing times in (0, 1)
    ts = np.sort(t); mids = np.concatenate([[0.0], (ts[:-1] + ts[1:]) / 2, [1.0]])
    prevT, prevC, _ = ktree(p)
    for m in mids[1:]:
        T, C, _ = ktree((1 - m) * p + m * q)
        rel = len(T - prevT); rot = len(C - prevC)
        tot["cross"] += 1; tot["changed"] += (rel > 0 or rot > 0)
        tot["relabel"] += rel; tot["rot"] += rot; tot["rot_cross"] += rot > 0
        prevT, prevC = T, C
k = len(segs)
print(f"{k} segments followed continuously:")
print(f"  bisector crossings per segment:            {tot['cross']/k:8.0f}")
print(f"  crossings that change the tree at all:     {tot['changed']/k:8.0f}")
print(f"  rotations per segment (clusters replaced): {tot['rot']/k:8.0f}")
print(f"  relabels per segment (Faustian, true motion): {tot['relabel']/k:5.1f}")
print(f"  share of crossings with a rotation:        {tot['rot_cross']/tot['cross']*100:7.0f}%")
