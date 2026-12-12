import numpy as np

def filter_order(V, E, F, x):
    """Lower-star filter of f_x = |v - x|^2, ties by dimension then index.
    Returns list of (dim, idx) in filter order, and rank of each vertex."""
    f = ((V - x) ** 2).sum(1)
    vr = np.empty(len(V), int); vr[np.lexsort((np.arange(len(V)), f))] = np.arange(len(V))
    ek = vr[E].max(1); tk = vr[F].max(1)
    keys = ([(vr[i], 0, i) for i in range(len(V))] + [(ek[i], 1, i) for i in range(len(E))]
            + [(tk[i], 2, i) for i in range(len(F))])
    keys.sort()
    return [(d, i) for _, d, i in keys], f

def reduce_pairs(V, E, F, tri_edges, order):
    """Standard Z2 column reduction; returns set of pairs ((d,i),(d+1,j))."""
    pos = {s: k for k, s in enumerate(order)}
    piv = {}
    pairs = set()
    for k, (d, i) in enumerate(order):
        if d == 0:
            continue
        faces = [(0, E[i][0]), (0, E[i][1])] if d == 1 else [(1, e) for e in tri_edges[i]]
        col = 0
        for s in faces:
            col ^= 1 << pos[s]
        while col:
            low = col.bit_length() - 1
            if low in piv:
                col ^= piv[low]
            else:
                piv[low] = col
                pairs.add((order[low], (d, i)))
                break
    return pairs

class UF:
    def __init__(s): s.p = {}; s.rep = {}
    def add(s, a, rep): s.p[a] = a; s.rep[a] = rep
    def find(s, a):
        while s.p[a] != a:
            s.p[a] = s.p[s.p[a]]; a = s.p[a]
        return a

def uf_pairs(V, E, F, edge_tris, order):
    """Dim 0 by Kruskal with the elder rule; dim 1 by union-find on the dual graph in reverse
    order, with one 'outside' node (oldest) joined to the single triangle of every boundary edge."""
    pos = {s: k for k, s in enumerate(order)}
    pairs = set()
    uf = UF()
    for (d, i) in order:
        if d == 0:
            uf.add(('v', i), pos[(0, i)])
        elif d == 1:
            a, b = uf.find(('v', E[i][0])), uf.find(('v', E[i][1]))
            if a != b:
                if uf.rep[a] > uf.rep[b]: a, b = b, a      # a older (smaller position)
                pairs.add((order[uf.rep[b]], (1, i)))
                uf.p[b] = a
    du = UF()
    du.add('out', float('inf'))
    for (d, i) in reversed(order):
        if d == 2:
            du.add(('t', i), pos[(2, i)])
        elif d == 1:
            ts = edge_tris[i]
            ends = [('t', t) for t in ts] + (['out'] if len(ts) == 1 else [])
            a, b = du.find(ends[0]), du.find(ends[1])
            if a != b:
                if du.rep[a] < du.rep[b]: a, b = b, a      # a older in reverse (larger forward position)
                pairs.add(((1, i), order[du.rep[b]]))
                du.p[b] = a
    return pairs
