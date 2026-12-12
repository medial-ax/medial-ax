# medial-ax to-do: spanning trees and code issues

Last updated 2026-12-12. This is the shared checklist. `TODO.md` holds the longer notes and the
November results; `span_plan.md` explains the spanning-tree method and the plan.

## Done on 12 December 2026

The Rust spanning-tree test finds exactly the same dim-1 walls as vineyards on `examples/cylinder`,
before and after pruning, in 42 ms instead of 2.1 s.

| examples/cylinder | Vineyards (`run --slim`) | Trees (`run --trees`) |
| --- | --- | --- |
| Unpruned dim-1 walls | 7,092 | 7,092 |
| Pruned dim-1 walls (`prune_cylinder.txt`) | 136 | 136 |
| Wall-clock time, whole run | 2.11 s | 0.05 s |
| CPU time, whole run | 6.09 s | 0.33 s |

The grid has 2,584 points and 7,141 edges; the complex has 350 vertices, 980 edges and 630
triangles. The 42 ms covers the trees at every grid point and the walls on every grid edge.

- [x] `experiments/spanning_tree/`: the Python prototype, recovered from the November transcripts,
  with a README. `compare_slim.py` compares the walls of two slim state files.
- [x] `mars-core/src/spanning_tree.rs`: `SpanningTrees::new` (triangles of each edge; refuses a
  non-2-manifold), `at(x)` (Kruskal tree, cycle lifetimes from union-find on the dual graph, DFS
  times of the tree) and `swaps(p, q)` (symmetric-exchange pairs, in the slim format).
- [x] Test `trees_match_vineyards_on_cube`: a BCC grid around the test cube; 953 walls and 13,289
  stored lifetimes equal the vineyard ones exactly. All 53 tests pass.
- [x] `mars-cli run --trees`: writes a slim state file with dimension 1 only; `prune --slim` and
  `obj --slim` read it unchanged.
- [x] Reused rather than rewritten: `compute_permutations` (so ties break as in vineyards),
  `Complex::distances_to`, the slim swap format and the slim pruning. New:
  `VineyardsGridMesh::edges()`, and CLI helpers `load` and `write` that all three run modes now
  share.

## Decisions to make

Choices made on 12 December so that the code could be written. Each one works for now, but we
should decide them together.

- [ ] **Dimension 1 only.** With `--trees`, dimensions 0 and 2 are left empty and the run prints a
  warning. Decide whether to implement dims 0 and 2 with trees (planned in `span_plan.md`), or to
  fill them with vineyards in the same run until then.
- [ ] **Output format.** `--trees` writes the existing slim format, so `prune --slim` and
  `obj --slim` work unchanged. Each swap holds only two lifetimes, the post-meditations, so the
  decided pre- and post-meditation rule does not fit. Decide: widen the record (a new file format;
  old slim files would need a rerun), or prune inside the tree run and write only the result.
- [ ] **Multithreading in the CLI only.** `mars-cli` uses rayon over grid points and grid edges;
  `mars-core` gained no dependency, so the wasm crate builds unchanged. Decide: keep it that way,
  or add rayon to `mars-core` behind a feature flag so that other callers get it too.
- [ ] **Memory.** The data for every grid point is kept until the end, about 14 KB per point on
  the cylinder (n = 350), so it grows like (grid points) × n. Decide: walk the grid in blocks and
  free points whose grid edges are done, or recompute the two trees per grid edge.
- [ ] **Non-manifold complexes are refused.** The dual union-find needs every edge in one or two
  triangles; otherwise the run stops with an error. Decide: fall back to vineyards for such
  complexes, or require 2-manifolds.
  - Note (12 Dec): only the *lifetimes* need the 2-manifold. Kruskal and the wall test of
    `span_plan.md` §3.2 use the graph (X, E) alone, so `--trees` could emit correct unpruned walls
    for any complex and fall back to vineyards only where pruning needs `dth`. That is a third
    option, and it keeps the tool from being strictly less capable than before.
- [ ] **Changes to existing code.** `run`, `run --slim` and `run --trees` now share two helpers in
  `mars-cli/src/main.rs` (`load` reads the complex and the grid; `write` writes the state file),
  replacing duplicated code; the cylinder's vineyard output is unchanged. `VineyardsGridMesh::edges()`
  is new in `mars-core/src/grid.rs`. Decide whether to keep the refactor.
- [ ] **How `--trees` is invoked.** It is a flag on `run`, refused together with `--prune` (prune
  afterwards with `prune --slim`). Decide: keep the flag, make it a subcommand, or make trees the
  default for 2-manifolds.
- [ ] **Which list is the master copy.** This file, `TODO.md` and the Claude doc overlap. Decide
  which one we keep up to date. Two more docs arrived on 12 December, both about the papers rather
  than the code: `paper-summaries.md` (both papers section by section, plus a list of things the
  journal rewrite has to deal with) and `mid-sphere-intuition.md` with `tube-example.svg` (the
  worked elliptical-tube example: why the index-1 axis is the saddle one, and the bridge to the
  spanning tree).

## Spanning-tree implementation: next steps

Only dimension 1 is done, and only the cylinder and the test cube have been run. Details and
acceptance checks are in `span_plan.md`, section 7.

- [ ] Run more shapes: a BCC grid at spacing l/3, closed surfaces, and larger complexes.
- [ ] Time trees against vineyards as the complex and the grid grow. The cost model predicts that
  the speedup grows with n (`span_plan.md`, section 9).
- [ ] Dimension 0 (medial axis): the label is the nearest vertex, so a wall carries one swap (the
  nearest vertices at p and at q). Its lifetimes come from Kruskal with the elder rule. Checked in
  Python on the cylinder: the 4,241 vineyard dim-0 walls are exactly the grid edges whose nearest
  vertex differs.
- [ ] Dimension 2 (circum-sphere axis): the same on the dual graph, with the last triangle. Only
  closed surfaces have dim-2 interchanges; the cylinder has none.
- [ ] Pre-meditations for the decided pruning rule. Kruskal with the elder rule gives bth(b); where
  to store them depends on the output-format decision above.
- [ ] Decide what to do where a pre-meditation is undefined. The Python emulation of the paper's
  rule disagreed with bubble sort on 3 of 7,092 cylinder segments. (The tree pairs always have one.)
- [ ] Check that the unpruned dim-1 walls have no free boundary: never exactly 1 wall around a
  Voronoi edge, except at the grid's boundary.
- [ ] Web demo: not wired up. `mars-core` gained no dependency, so the wasm crate still builds.
- [ ] Tidy the Python prototype, or retire `vs_rust.py` now that the Rust test and
  `compare_slim.py` cover it. `survives()` hard-codes today's pruning rules, the scripts read their
  inputs from the working directory, and `vs_rust.py` has a leftover `if False else`.

## Pruning changes already decided

The paper text already assumes the first two; the pruning figures are regenerated after them. Both
live in two versions in `mars-core/src/lib.rs`: the methods on `Swaps` and the slim functions in
`mod prune`.

- [ ] Pre-meditation pruning in `prune_persistence`: keep an interchange iff
  max(Pre_p, Pre_q) >= eps and max(Post_p, Post_q) >= eps, with Pre_p = f_p(b) - f_p(bth b) and
  Pre_q = f_q(c) - f_q(bth c). Today pre-meditation is never computed, and an interchange is pruned
  only when both post lifetimes are below eps. Check whether one eps works for both.
- [ ] Euclidean pruning on the unsquared distance in `prune_euclidian`. It now compares the
  threshold with the squared centroid distance, so old thresholds become their square roots (0.01
  becomes 0.1).
- [ ] Coface pruning, not yet decided. The dim-1 default is Euclidean + face + persistence, but
  DGMM says coface pruning is used for the mid-sphere axis. Turn it on by default or change the
  text, after checking which settings the DGMM figures used.

## Other issues in the code

None of these changes the computed axes; the first is the one worth fixing soon, because pruning
now takes longer than the tree run itself.

- [ ] Slim pruning is slow. `prune::prune_dim` calls `prune_common_face` and `prune_coboundary`
  once per grid edge, and each call rebuilds a hash map over all simplices. On the cylinder,
  `prune --slim` takes 2.5 s (trees file) to 3.4 s (vineyards file). Build the maps once per
  `prune_dim`; `Vineyards::prune_dim` has the same pattern.
- [ ] `Reduction::assert_ordering` reads `s.boundary[1]` twice for triangles
  (`let ci = s.boundary[1]` should be `[2]`), so it checks only two of the three edges.
- [ ] The `--threads` option of `mars-cli run` is never read. Vineyards always split the grid into
  four parts (`split_into_4`), so at most four cores work.
- [ ] `run_vineyards_slim` uses `stack.remove(0)` as a queue, which costs O(queue length) per step.
  Use a `VecDeque`.
- [ ] `vineyards_step` clones all three matrix stacks for every grid edge, so each edge pays
  O(total nonzeros) before its first swap.
- [ ] `Mars::run_slim` is `todo!()` for regular grids.
- [ ] The doc comment of `SlimFile` in `mars-cli/src/main.rs` breaks off: "(0.0 if )."
- [ ] `cargo fmt --check` reports diffs in `grid.rs`, `lib.rs`, `test.rs` and `main.rs` that
  predate the spanning-tree work.

## Figures and experiments

The figures wait for the pruning changes; the unpruned experiments can run now, and `--trees` makes
their dim-1 part cheap.

- [ ] Regenerate the two DGMM pruning figures (computed with Z^3): the hexagonal solid with
  Euclidean pruning, and the pink/black/blue figure of the medial, mid-sphere and circum-sphere
  axes.
- [ ] New figure: one shape computed with Z^3 and with BCC, at about the same number of grid edges.
- [ ] Grid spacing: one shape at h = l, l/2, l/3 and l/4, where l is the triangle edge length.
  Compare unpruned and pruned walls, the share of interchanges removed by face pruning, and where
  fraying starts. Also check that the BCC lattice constant a is about l/3.
- [ ] Blue-noise probe points in 3D (Section 3.5). The `.obj` grid reader matches walls to edges by
  geometry, so an irregular point set with its Voronoi diagram should load; untested.
- [ ] Instrument the vineyard updates in `perform_one_swap`: swaps per case (bb, bd, db, dd),
  column additions and their lengths. Lower priority if trees replace vineyards for dimension 1.

## Housekeeping

- [x] Commit the spanning-tree work: `TODO.md`, `experiments/spanning_tree/`, `spanning_tree.rs`
  and the CLI changes are in commit `697773f` on branch `treeture` (from
  `feature/add_bcc_lattice_and_voronoi`), pushed 2026-12-12.
- [ ] Merge BCC support into `master`. `treeture` contains it, but `master` and the web demo are
  still cubic-only, which matters for the paper's code-availability paragraph.
- [ ] Keep `TODO.md` and this file in step (see "Which list is the master copy" above).
