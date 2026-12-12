import numpy as np

def build(V, F):
    """Return V, F (triangles), E (sorted pairs), tri_edges, edge_tris."""
    F = [tuple(f) for f in F]
    eidx = {}
    E = []
    tri_edges = []
    for t in F:
        te = []
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]
            k = (min(a, b), max(a, b))
            if k not in eidx:
                eidx[k] = len(E); E.append(k)
            te.append(eidx[k])
        tri_edges.append(te)
    edge_tris = [[] for _ in E]
    for ti, te in enumerate(tri_edges):
        for e in te:
            edge_tris[e].append(ti)
    return np.asarray(V, float), np.asarray(F, int), np.asarray(E, int), np.asarray(tri_edges, int), edge_tris

def icosphere(sub, rng=None, noise=0.0):
    t = (1 + 5 ** 0.5) / 2
    V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
         (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
         (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    V = [np.array(v, float) / np.linalg.norm(v) for v in V]
    for _ in range(sub):
        cache = {}
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                m = V[a] + V[b]; V.append(m / np.linalg.norm(m)); cache[k] = len(V) - 1
            return cache[k]
        NF = []
        for a, b, c in F:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            NF += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        F = NF
    V = np.array(V)
    if rng is not None and noise > 0:
        V = V * (1 + noise * rng.standard_normal(len(V)))[:, None]
    return build(V, F)

def torus(nu, nv, R=1.0, r=0.4):
    V = []
    for i in range(nu):
        u = 2 * np.pi * i / nu
        for j in range(nv):
            v = 2 * np.pi * j / nv
            V.append(((R + r * np.cos(v)) * np.cos(u), (R + r * np.cos(v)) * np.sin(u), r * np.sin(v)))
    F = []
    idx = lambda i, j: (i % nu) * nv + (j % nv)
    for i in range(nu):
        for j in range(nv):
            a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            F += [(a, b, c), (a, c, d)]
    return build(V, F)

def load_obj(path):
    V, F = [], []
    for line in open(path):
        if line.startswith("v "):
            V.append([float(x) for x in line.split()[1:4]])
        elif line.startswith("f "):
            F.append([int(t.split("/")[0]) - 1 for t in line.split()[1:]])
    return build(V, F)
