import random
from collections import Counter

def kruskal_tree(n, E, order, vrank):
    """Kruskal tree: leaves ('v',i); one internal node per tree edge, children = the two
    component roots it joins. Returns tree set, children map, parent map, bth (elder rule)."""
    par = list(range(n)); top = [('v', i) for i in range(n)]; mn = list(range(n))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    T, ch, parent, bth = set(), {}, {}, {}
    for e in order:
        a, b = find(E[e][0]), find(E[e][1])
        if a == b: continue
        T.add(e); ch[e] = frozenset((top[a], top[b])); parent[top[a]] = e; parent[top[b]] = e
        young, old = (mn[a], mn[b]) if vrank[mn[a]] > vrank[mn[b]] else (mn[b], mn[a])
        bth[e] = young
        par[a] = b; top[b] = e; mn[b] = old
    return T, ch, parent, bth

def ancestors(parent, x):
    out = [x]
    while x in parent: x = parent[x]; out.append(x)
    return out
def lca(parent, u, v):
    au = set(ancestors(parent, ('v', u)))
    for x in ancestors(parent, ('v', v)):
        if x in au: return x
def tree_path_max(n, E, T, order, u, v):
    pos = {e: k for k, e in enumerate(order)}
    adj = {i: [] for i in range(n)}
    for e in T: a, b = E[e]; adj[a].append((b, e)); adj[b].append((a, e))
    prev = {u: None}; st = [u]
    while st:
        x = st.pop()
        for y, e in adj[x]:
            if y not in prev: prev[y] = (x, e); st.append(y)
    best = None; x = v
    while prev[x] is not None:
        x, e = prev[x]
        if best is None or pos[e] > pos[best]: best = e
    return best

random.seed(7); stats = Counter(); bad = Counter()
for trial in range(400):
    n = random.randint(5, 25)
    E = [(i, random.randrange(i)) for i in range(1, n)]                   # spanning, connected
    E += [tuple(random.sample(range(n), 2)) for _ in range(random.randint(0, 2 * n))]
    vrank = random.sample(range(n), n)
    order = random.sample(range(len(E)), len(E))
    T, ch, parent, bth = kruskal_tree(n, E, order, vrank)
    for _ in range(5):                                                    # property 1
        u, v = random.sample(range(n), 2)
        bad["path max != LCA"] += tree_path_max(n, E, T, order, u, v) != lca(parent, u, v)
        stats["path-max checks"] += 1
    for _ in range(15):                                                   # every kind of adjacent swap
        i = random.randrange(len(E) - 1); e1, e2 = order[i], order[i + 1]
        o2 = order[:]; o2[i], o2[i + 1] = e2, e1
        T2, ch2, parent2, bth2 = kruskal_tree(n, E, o2, vrank)
        t1, t2 = e1 in T, e2 in T
        if t1 and not t2 and lca(parent, *E[e2]) == e1:
            kind = "tree b, non-tree c, b = LCA(c): Faustian"
            exp = {(e2 if k == e1 else k): frozenset(e2 if c == e1 else c for c in v) for k, v in ch.items()}
            bad[kind + " (not a relabel)"] += ch2 != exp
            bad[kind + " (partner not inherited)"] += bth2[e2] != bth[e1]
            bad[kind + " (types)"] += T2 != (T - {e1}) | {e2}
        elif t1 and t2 and parent.get(e1) == e2:
            kind = "tree, tree, parent and child: rotation"
            X = next(iter(ch[e2] - {e1}))
            side = lambda node, vtx: ('v', vtx) == node or node in ancestors(parent, ('v', vtx))
            Y, Z = tuple(ch[e1])
            if not any(side(Z, w) for w in E[e2]): Y, Z = Z, Y            # Z holds e2's endpoint below e1
            exp = {k: frozenset(e1 if c == e2 else c for c in v) for k, v in ch.items()}  # node above now points to e1
            exp[e2] = frozenset((Z, X)); exp[e1] = frozenset((Y, e2))
            bad[kind + " (not this rotation)"] += ch2 != exp
            bad[kind + " (types)"] += T2 != T
            stats["rotations that switch a 0-dim partner"] += bth2 != bth
        else:
            kind = {(False, False): "non-tree, non-tree", (False, True): "non-tree, tree",
                    (True, False): "tree, non-tree, b != LCA(c)", (True, True): "tree, tree, unrelated"}[(t1, t2)]
            bad[kind + " (tree or partners changed)"] += (ch2 != ch) or (bth2 != bth) or (T2 != T)
        stats[kind] += 1
for k in sorted(stats): print(f"{stats[k]:6d}  {k}")
print("failures:", {k: v for k, v in bad.items() if v} or "none")
