import random, itertools

def mst(order, edges, n):
    par = list(range(n))
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    T = set()
    for e in order:
        u, v = edges[e]
        ru, rv = find(u), find(v)
        if ru != rv:
            par[ru] = rv; T.add(e)
    return frozenset(T)

def bubble(order, target):
    rank = {e: i for i, e in enumerate(target)}
    b = list(order)
    seq = [tuple(b)]
    changed = True
    while changed:
        changed = False
        for i in range(len(b) - 1):
            if rank[b[i]] > rank[b[i + 1]]:
                b[i], b[i + 1] = b[i + 1], b[i]
                seq.append(tuple(b)); changed = True
    return seq

random.seed(1)
stats = dict(same=0, same_but_bubble_changed=0, diff=0, diff_but_no_faustian=0, swaps_flip_one=0)
for trial in range(20000):
    n = random.randint(3, 7)
    allpairs = list(itertools.combinations(range(n), 2))
    # connected graph: random spanning path + random extras
    perm = list(range(n)); random.shuffle(perm)
    E = {tuple(sorted((perm[i], perm[i + 1]))) for i in range(n - 1)}
    E |= set(random.sample(allpairs, random.randint(0, len(allpairs))))
    edges = list(E)
    p = list(range(len(edges))); random.shuffle(p)
    q = list(p)
    for _ in range(random.randint(1, 3 * len(q))):  # local perturbation, so equal trees are common
        i = random.randrange(len(q) - 1); q[i], q[i + 1] = q[i + 1], q[i]
    Tp, Tq = mst(p, edges, n), mst(q, edges, n)
    seq = bubble(p, q)
    trees = [mst(s, edges, n) for s in seq]
    faustian = sum(1 for a, b in zip(trees, trees[1:]) if a != b)
    for a, b in zip(trees, trees[1:]):
        if len(a ^ b) not in (0, 2):
            stats['swaps_flip_one'] += 1
    if Tp == Tq:
        stats['same'] += 1
        if faustian: stats['same_but_bubble_changed'] += 1
    else:
        stats['diff'] += 1
        if not faustian: stats['diff_but_no_faustian'] += 1
print(stats)
