# Kruskal tree: leaves = vertices, internal node = MST edge joining two components.
# Check (1) a contiguous swap (b tree, c non-tree, b before c) changes the MST iff LCA(c's endpoints) == b,
#       (2) when it does, node c after the swap merges exactly the same two vertex sets as node b before.
import random, itertools

def kruskal_tree(order, edges, n):
    comp = {v: frozenset([v]) for v in range(n)}  # vertex -> its current component (as set)
    node_of = {v: ('v', v) for v in range(n)}     # vertex -> current root node of its component
    parent, children = {}, {}
    for e in order:
        u, v = edges[e]
        if comp[u] is comp[v] or comp[u] == comp[v]:
            continue
        A, B = comp[u], comp[v]
        nu, nv = node_of[u], node_of[v]
        node = ('e', e)
        children[e] = (A, B)
        parent[nu] = node; parent[nv] = node
        AB = A | B
        for w in AB: comp[w] = AB; node_of[w] = node
    return parent, children

def lca(parent, a, b):
    anc = set(); x = ('v', a)
    while x in parent: x = parent[x]; anc.add(x)
    x = ('v', b)
    while x in parent:
        x = parent[x]
        if x in anc: return x
    return None

random.seed(2)
checked = faust = mismatch = shape_bad = 0
for trial in range(4000):
    n = random.randint(3, 8)
    allpairs = list(itertools.combinations(range(n), 2))
    perm = list(range(n)); random.shuffle(perm)
    E = {tuple(sorted((perm[i], perm[i + 1]))) for i in range(n - 1)}
    E |= set(random.sample(allpairs, random.randint(0, len(allpairs))))
    edges = list(E)
    order = list(range(len(edges))); random.shuffle(order)
    par, ch = kruskal_tree(order, edges, n)
    for i in range(len(order) - 1):
        b, c = order[i], order[i + 1]
        if b in ch and c not in ch:
            checked += 1
            new = order[:i] + [c, b] + order[i + 2:]
            par2, ch2 = kruskal_tree(new, edges, n)
            changed = (b not in ch2)
            pred = (lca(par, *edges[c]) == ('e', b))
            if changed != pred: mismatch += 1
            if changed:
                faust += 1
                if set(ch[b]) != set(ch2[c]): shape_bad += 1
print(dict(checked=checked, faustian=faust, lca_test_mismatches=mismatch, shape_changed=shape_bad))
