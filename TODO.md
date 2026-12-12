# TODO

Things to try in the repo for the journal version ("Mid-sphere Axes: Theory and Two Algorithms"),
Section 3. Listed roughly in dependency order. Last updated 2026-12-12.
Shared checklist, including open design decisions: `tree_todos.md`. The spanning-tree method and
plan, written for newcomers: `span_plan.md`.

## 1. Code changes (decided; the paper text already assumes them)

- [ ] **Pre-meditation pruning** in `prune_persistence` (`mars-core/src/lib.rs`, both versions:
  the method on the swaps struct and the `SlimSwap` one).
  - Compute `Pre_p = f_p(b) - f_p(bth b)` and `Pre_q = f_q(c) - f_q(bth c)` alongside the existing
    post lifetimes.
  - Keep an interchange iff `max(Pre_p, Pre_q) >= eps` **and** `max(Post_p, Post_q) >= eps`.
  - Currently: pre-meditation is never computed, and an interchange is pruned only if *both*
    post lifetimes are below the threshold.
  - Check whether one `eps` works for both meditations.
- [ ] **Euclidean pruning on unsquared distance** in `prune_euclidian` (both versions).
  - Currently the threshold is compared against the *squared* centroid distance.
  - Old thresholds become their square roots, e.g. `0.01` becomes `0.1`.

## 2. Mismatch with the DGMM text, not yet decided

- [ ] **Coface pruning.** The default dim-1 pruning is Euclidean + face + persistence, but DGMM
  says coface pruning is used for the mid-sphere axis.
  - Either turn coface pruning on by default, or change the text.
  - Check which settings the DGMM figures used.

## 3. Figures (after step 1)

- [ ] Regenerate the two pruning figures from DGMM, which were computed with Z^3:
  - the hexagonal solid with Euclidean pruning;
  - the pink/black/blue pruning figure (medial, mid-sphere, circum-sphere axes).
- [ ] New figure: one shape computed with Z^3 and with BCC, at about the same number of grid edges.

## 4. Experiments

- [ ] **Grid spacing.** Run one shape at grid spacing `h = l, l/2, l/3, l/4`, where `l` is the
  triangle edge length of a uniform triangulation. Look at:
  - the unpruned vs the pruned walls;
  - the fraction of Faustian interchanges removed by face pruning;
  - whether fraying starts where the surface curves strongly toward the grid point.

  Goal: find out whether a coarse grid misses walls before pruning, or only after. The unpruned
  part doesn't depend on step 1, so it can run now.

  Hypothesis for why `l/3` works: in a flat uniform triangulation, the local vertex order near a
  contact point changes at the triangles of the barycentric subdivision, which are about
  0.25-0.3 `l` wide. A coarser grid passes several local reorderings per grid edge, so bubble sort
  may report chains of local swaps that pruning then deletes.

  Also check what BCC lattice constant the runs used. The rule limits the longest grid edge, and
  BCC's axis edges have length `a`, so `a` should be about `l/3`.
- [ ] **Spanning-tree test**, a cheaper wall test than vineyards.
  - For each grid edge pq, compute the death-giving edges at p and at q. These form the minimum
    spanning tree of K under the filter order of the edges (Kruskal).
  - If the trees differ, then every sequence of contiguous edge transpositions from p's order to
    q's, bubble sort included, contains a Faustian interchange.
  - Why: an edge's type depends only on the set of edges before it, so a transposition can change
    the types of only the two swapped edges. The tree size is fixed, so it changes both or neither.
  - To try:
    - check that it matches the unpruned dim-1 vineyard walls **exactly**. Bubble sort finds a
      Faustian interchange of edges iff the trees at p and q differ (2026-11-13). If the trees
      agree, every non-tree edge comes after its tree path at both ends. Bubble sort never swaps
      a pair whose order agrees at both ends, so the tree never changes. A random-graph
      simulation agreed in all 20,000 cases. Any difference in the code is a bug;
    - time it against vineyards, and measure the average cost of one vineyard update. That cost
      is roughly the speedup: about 3x at n = 1,000 if updates are O(1), about 1,800x if they are
      O(n). Cost model page: https://claude.ai/artifact/U81NXUJUYufqs6Zqtqa9nr;
    - measure what fraction of segments carry a dim-1 Faustian interchange before pruning. Near
      the surface this may be a large share of all segments, as the Voronoi diagram of the
      vertices is for dim 0. If so, a pre-filter or pairings "only on wall segments" saves little;
    - consider it as a pre-filter that runs vineyards only on grid edges whose trees differ. By
      the above, this loses no unpruned dim-1 walls. The catch: the grid is walked
      breadth-first and vineyards carry the reduced matrix from point to point, so skipping grid
      edges isn't free. **Dropped (2026-11-26):** 99.3% of the cylinder's segments have
      different trees, so it would skip almost nothing.
  - **Results on `examples/cylinder` (2026-11-26, Python prototype against the Rust output).**
    The grid has 2,584 points and 7,141 segments of length 0.66 l.
    - Pruning works without vineyards. Kruskal with the elder rule gives `bth`. Union-find on the
      dual graph (triangles as nodes) in reverse filter order gives `dth`; for a mesh with
      boundary, add one "outside" node, oldest in the reverse order, joined to every boundary
      edge's triangle. This reproduced the full Z2 pairing in 120/120 random tests (sphere, torus,
      open cylinder). Requires a 2-manifold mesh (every edge in 1 or 2 triangles).
    - Unpruned dim-1 walls: identical to the Rust vineyard output (7,092 = 7,092).
    - Pruned dim-1 walls, with `prune_cylinder.txt` and the real `prune` command: identical
      (136 = 136). Pair rule for the trees: candidate pairs (b, c) with b leaving and c entering,
      where T_p - b + c and T_q - c + b are both trees. Keep the wall if any candidate survives.
    - All 119,635 lifetimes stored by vineyards equal the union-find ones.
    - Trees differ by one exchange on only 2% of segments; the median is 12, mostly
      zero-persistence tie-break flips that face pruning removes. Candidate pairs per segment:
      median 14.
    - Cost: vineyards took 2.0 s wall, 6.1 s CPU (4 threads), 1.03e11 instructions, 124 MB.
      That is about 22,000 swaps per segment, 62,000 per grid point, and about 650 instructions
      per swap. Trees and full pairing: 3.4 s in single-threaded Python. Estimated at about 1e9
      instructions in Rust, i.e. roughly 100x fewer.
    - With the paper's pre- and post-meditation rule (emulated in Python), the two methods
      differ on 3 of 7,092 segments. There, some bubble-sort pairs have an undefined
      pre-meditation.
    - Still to do: test BCC at l/3, closed shapes and dims 0 and 2.
  - **Rust version (2026-12-12), dim 1 only.** `mars-core/src/spanning_tree.rs`, run with
    `mars-cli run --trees`, which writes a slim state file that `prune --slim` and `obj --slim`
    read unchanged. Python prototype recovered into `experiments/spanning_tree/`.
    - Cylinder: unpruned walls 7,092 = 7,092, pruned 136 = 136 (`compare_slim.py`). Trees and
      walls take 42 ms (whole run 0.05 s wall, 0.33 s CPU) against 2.11 s wall, 6.09 s CPU for
      vineyards.
    - Test `trees_match_vineyards_on_cube`: BCC grid around the test cube, 953 walls and 13,289
      stored lifetimes equal the vineyard ones.
    - Next: dims 0 and 2, pre-meditations (the slim record holds only two lifetimes), memory for
      large grids (per-point data is kept for every grid point), more shapes and timings.
    - Dim 0, checked in Python against the cylinder's vineyard output: the 4,241 dim-0 walls are
      exactly the grid edges whose nearest vertex differs. On the 4,003 walls with one swap, the
      swap is (i, j) = (nearest at q, nearest at p); 238 walls have more than one swap.
- [ ] **Unpruned dim-1 walls should have no free boundary.** By the above, they are exactly the
  walls between grid points with different spanning trees. So around every Voronoi edge (dual
  to a Delaunay triangle pqr) there are 0, 2 or 3 reported walls, never 1, except at the
  boundary of the grid region. The real mid-sphere axis has boundary, so the unpruned staircase
  must close it up with extra walls that pruning removes. This is the dim-1 analogue of the
  Voronoi diagram of the vertices containing the medial axis. Check it on an unpruned output; it
  may also be a good point for 3.4 ("pruning is essential").
  - ~~Limitation: it gives no pairing, so it can't prune.~~ Wrong for 2-manifold meshes: the dual
    union-find gives `dth(c)`. See the results above.
- [ ] **Blue-noise probe points in 3D** (Section 3.5). A Poisson-disk sample has only been tried in
  2D, in the thesis. The `.obj` grid reader matches walls to edges by geometry, so an irregular
  point set with its Voronoi diagram should load, but this is untested.
- [ ] **Instrument the vineyard updates** in `perform_one_swap`. Count swaps per case (bb, bd,
  db, dd), how many need a column addition, and the lengths of the added columns. This puts the
  real cost between the O(1) and O(n) curves of the cost model page.
  - Row and column swaps are already O(1): `SneakyMatrix` swaps index permutations.
  - Column additions are sparse merges costing O(nonzeros), up to O(n).
  - Overhead outside the swaps: `vineyards_step` clones all three matrix stacks for every
    segment, so each segment pays O(total nonzeros) before its first swap.
- [ ] **Kruskal tree (Herbert's idea).** Leaves are vertices; each internal node is an MST edge
  that joins its two subtrees; the root is the last MST edge. It is the merge tree of f_x.
  - Checked by simulation on about 5,000 swaps: the latest edge on the tree path between u and
    v is LCA(u, v). So a tree/non-tree swap (b, c) is Faustian iff LCA(c's endpoints) = b.
  - A Faustian interchange only relabels node b as c; the tree's shape is unchanged.
  - Rebuilding at every point never deletes, so union-find is fine there. Updating swap by swap
    needs link-cut or top trees, but a segment has more swaps (about 2.7 n²/g for edges) than a
    rebuild costs (about 3n log 3n).
  - Kinetic version (process only Faustian interchanges and rotations): **measured 2026-11-26 on
    the cylinder, it saves no work.** The Kruskal tree is nearly a chain (median depth 349 for
    n = 350). Following x continuously gave about 2,100 rotations per segment against about 23
    Faustian interchanges; 79% of the 2,300 bisector crossings rotate the tree. Its only
    advantage is exactness: real interchange points, and meditations measured there. A fresh
    check of all six swap cases (6,000 random swaps) found no exceptions.

## 5. Housekeeping

- [ ] **Slim pruning is slow.** `prune::prune_dim` calls `prune_common_face` and
  `prune_coboundary` per grid edge, and each call rebuilds a hash map over all simplices: 2.5-3.4 s
  on the cylinder, longer than the tree run. Build the maps once (`Vineyards::prune_dim` too).
- [ ] Smaller issues found 2026-12-12: `assert_ordering` reads `s.boundary[1]` twice for triangles
  (should be `[2]`); `run --threads` is never read (vineyards always use `split_into_4`);
  `run_vineyards_slim` uses `stack.remove(0)` as a queue (use `VecDeque`); `Mars::run_slim` is
  `todo!()` for regular grids; the `SlimFile` doc comment breaks off; `cargo fmt --check` is not
  clean on `grid.rs`, `lib.rs`, `test.rs`, `main.rs`.
- [x] Commit `TODO.md`, `experiments/spanning_tree/` and the spanning-tree code: commit `697773f`
  on branch `treeture`, pushed 2026-12-12.

- [ ] BCC support is only on `feature/add_bcc_lattice_and_voronoi`, not merged, and the web demo
  is cubic-only. This matters for the paper's code-availability paragraph.
