import numpy as np, sys
from meshes import icosphere, torus, load_obj
from pairing import filter_order, reduce_pairs, uf_pairs
rng = np.random.default_rng(1)
cases = [("sphere", icosphere(2, rng, 0.15)), ("torus", torus(18, 8)),
         ("cylinder (open)", load_obj(sys.argv[1]))]
for name, (V, F, E, tri_edges, edge_tris) in cases:
    lo, hi = V.min(0), V.max(0); span = hi - lo
    ok = 0; trials = 40
    for _ in range(trials):
        x = lo - 0.3 * span + 1.6 * span * rng.random(3)
        order, _ = filter_order(V, E, F, x)
        if reduce_pairs(V, E, F, tri_edges, order) == uf_pairs(V, E, F, edge_tris, order):
            ok += 1
    chi = len(V) - len(E) + len(F)
    print(f"{name:16s} n={len(V):4d} edges={len(E):4d} tris={len(F):4d} chi={chi:3d}: "
          f"pairings agree at {ok}/{trials} random points")
