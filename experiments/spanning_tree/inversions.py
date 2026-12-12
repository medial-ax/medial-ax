import numpy as np, sys, random
from meshes import load_obj
V, F, E, TE, ET = load_obj(sys.argv[1])
G, GE = [], []
for line in open(sys.argv[2]):
    if line.startswith("v "): G.append([float(x) for x in line.split()[1:4]])
    elif line.startswith("l "):
        ids = [int(t) - 1 for t in line.split()[1:]]; GE += list(zip(ids, ids[1:]))
G = np.array(G)
def ranks(x):
    f = ((V - x) ** 2).sum(1); n = len(V)
    vr = np.empty(n, int); vr[np.lexsort((np.arange(n), f))] = np.arange(n)
    out = []
    for keys in (vr, vr[E].max(1), vr[F].max(1)):
        o = np.lexsort((np.arange(len(keys)), keys)); p = np.empty(len(keys), int); p[o] = np.arange(len(keys)); out.append(p)
    return out
def inv(pa, pb):
    a = np.argsort(pa); seq = pb[a]                      # q-positions in p-order
    return int((seq[:, None] > seq[None, :])[np.triu_indices(len(seq), 1)].sum())
random.seed(1); tot = np.zeros(3)
S = random.sample(GE, 150)
for a, b in S:
    ra, rb = ranks(G[a]), ranks(G[b]); tot += [inv(ra[d], rb[d]) for d in range(3)]
per_seg = tot / len(S)
print("swaps per segment: vertices %.0f, edges %.0f, triangles %.0f, total %.0f" % (*per_seg, per_seg.sum()))
print("segments per grid point: %.2f" % (len(GE) / len(G)))
print("swaps per grid point: %.0f" % (per_seg.sum() * len(GE) / len(G)))
