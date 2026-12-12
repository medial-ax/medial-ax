# Spanning-tree plan: finding mid-sphere walls without vineyards

Status on 2026-12-12, branch `treeture`. Dimension 1 (the mid-sphere axis) is implemented in Rust
and gives exactly the same walls as vineyards on the examples tried, about 40 times faster in wall
time.
Dimensions 0 and 2, pre-meditations and large inputs are still to do.

This document explains the method from scratch, says why it is correct, maps it onto the code, and
lists the remaining work in order. It assumes you can read Rust and know what a simplicial complex
is, but nothing about this project. The checklist, including the design decisions still open, is
`tree_todos.md`; longer notes and the November experiments are in `TODO.md`.

Contents:
1. What mars computes
2. The idea
3. Why it works
4. The algorithm as implemented
5. Code map and commands
6. What has been verified
7. The plan: remaining work, in order
8. Tried and rejected
9. Cost
10. Pitfalls
11. Glossary

## 1. What mars computes

**Input.** A triangulated surface K in R^3, read from an `.obj` file: vertices X (n of them),
edges and triangles. And a *grid*: points in space, *grid edges* (also called *segments*) joining
neighbouring points, and for each grid edge pq its dual face, the *wall* W_pq. Mesh grids, such as
the BCC lattice with its Voronoi cells, are read from an `.obj` file holding the grid edges and the
dual faces.

**The filter at a point x.** Every vertex v gets the value f_x(v) = |v - x|^2. Every edge and
triangle gets the maximum value of its vertices. Sorting the simplices by value, with ties broken
by dimension and then by index, gives the *filter* at x: an order in which every prefix is a
subcomplex. Within one dimension, the code sorts by value and breaks ties by canonical index
(`compute_permutations` in `mars-core/src/lib.rs`). Ties are frequent: all edges whose later vertex
is the same have the same value.

**Birth and death.** Adding the simplices in filter order, each simplex either *gives birth* to a
homology class or *gives death* to one. Homology is reduced and over Z2. Specifically:

| Simplex | Gives death when | Gives birth when |
| --- | --- | --- |
| vertex | it is the first vertex (it kills the empty set's class) | otherwise (a new component) |
| edge | it joins two components (a 0-dimensional class dies) | its endpoints are already connected (it closes a loop) |
| triangle | it fills a loop | it completes the 2-cycle of a closed surface (only the last triangle) |

Persistence pairs each death-giving simplex with the birth-giving simplex whose class it kills.
For a pair (a, b), write a = bth(b) and b = dth(a). The *lifetime* (persistence) of a birth-giving
simplex is f_x(dth) - f_x(itself), a difference of squared distances; it is infinite if the class
never dies.

**Faustian interchange.** As x moves, two simplices of the same dimension can swap places in the
filter. The swap is a *Faustian interchange* if they swap their types: one goes from death to birth
and the other from birth to death. Interchanges of vertices mark the medial axis (dimension 0), of
edges the mid-sphere axis (dimension 1), of triangles the circum-sphere axis (dimension 2). This
project is about dimension 1 first.

**The output.** For every grid edge pq, mars decides whether the filter has a Faustian interchange
somewhere between p and q. If one survives pruning, the wall W_pq is added to the output. The union
of the walls is a staircase approximation of the axis.

**How it is done today: vineyards.** For each grid edge, the code bubble-sorts the filter at p into
the filter at q, one adjacent transposition at a time, each dimension separately
(`compute_transpositions`). After each transposition it updates the reduced boundary matrix
(`perform_one_swap`) and records the transposition if it was a Faustian interchange. This is
correct but expensive. On `examples/cylinder` it is about 22,000 transpositions per grid edge at
about 650 instructions each.

**Pruning.** Most interchanges of the discrete filter have no counterpart on the smooth surface, so
they are pruned. For an interchange of b and c (two edges):
- *Euclidean*: drop it if the centroids of b and c are closer than a threshold. The code currently
  compares the threshold with the squared distance.
- *Face*: drop it if b and c share a vertex.
- *Coface*: drop it if b and c lie on a common triangle.
- *Persistence*: drop it if both stored lifetimes are below a threshold. The stored lifetimes are
  the post-meditations: the lifetime of c's loop at p and of b's loop at q.

The paper's rule, decided but not yet in the code, also uses the *pre-meditations*:
Pre_p = f_p(b) - f_p(bth_p(b)) and Pre_q = f_q(c) - f_q(bth_q(c)). An interchange is kept iff
max(Pre_p, Pre_q) >= eps and max(Post_p, Post_q) >= eps. A wall is kept iff at least one of its
interchanges survives. The thresholds are per dimension, in a JSON file such as
`examples/prune_cylinder.txt`.

What the two meditations mean geometrically, worked through on an elliptical tube, is in
`mid-sphere-intuition.md` section 3: Pre measures whether the two contact regions are genuinely
separate before the first saddle closes them up, Post whether the loop born at the second saddle
encircles anything. Note that the paper writes equations (1) and (2) in unsquared distance while
f_x is the squared distance and the code is squared throughout; that is unresolved
(`paper-summaries.md` section 4.3).

## 2. The idea

Whether an edge gives death depends only on which edges come before it, and the death-giving edges
are exactly the edges that Kruskal's algorithm keeps: a spanning tree T_x of K (a forest if K is
disconnected). An interchange of edges is therefore a change in this tree: one edge leaves and
another enters.

So instead of walking from p to q, compute T_p and T_q and compare them. The grid edge pq has a
dim-1 Faustian interchange exactly when the trees differ (section 3.2). Computing a tree costs a sort
and a union-find pass per grid point, about n log n. Vineyards cost about 7 n^2 / g transpositions
per grid point (measured on the cylinder), with g the grid side in lattice steps.

Pruning needs a little more, and that has cheap answers too:
- *Which pairs (b, c) interchange.* Take the pairs that are valid exchanges in both trees
  (section 3.4).
- *The post-meditations.* A second union-find pass, on the dual graph in reverse order
  (section 3.5).
- *The pre-meditations.* The elder rule during Kruskal (section 3.6).

```mermaid
flowchart LR
  subgraph point["Per grid point x (independent)"]
    A["sort simplices by f_x"] --> B["Kruskal: tree T_x"]
    A --> C["dual union-find, reverse order: lifetimes"]
    B --> D["DFS of T_x: O(1) path tests"]
  end
  subgraph edge["Per grid edge pq (independent)"]
    E["T_p minus T_q, T_q minus T_p"] --> F["symmetric-exchange pairs (b, c)"]
  end
  point --> edge --> G["slim state file"] --> H["prune --slim"] --> I["obj --slim: walls"]
```

## 3. Why it works

### 3.1 The death-giving edges are the Kruskal tree

An edge gives death iff it joins two components of the edges before it, that is, iff its endpoints
are not yet connected by earlier edges. That is exactly Kruskal's test, applied with the filter
order as the weights. So the death-giving edges form the minimum spanning tree T_x for that order.
It has n - k edges, where k is the number of components of K, whatever the order.

### 3.2 The wall test is exact

Claim: bubble-sorting the edge order at p into the edge order at q passes through a Faustian
interchange of edges iff T_p != T_q.

**If the trees differ, there is an interchange.** The type of an edge depends only on the set of
edges before it. An adjacent transposition of e1 and e2 changes that set for e1 and e2 only, so no
other edge changes type. The number of death-giving edges is fixed at n - k, so the transposition
flips the types of both edges or of neither. Flipping both is a Faustian interchange. An edge in
T_p but not in T_q changes type somewhere along the way, so some transposition flips it. This holds
for *any* sequence of adjacent transpositions from p's order to q's, not only bubble sort.

**If the trees agree, bubble sort finds none.** T is the minimum spanning tree of an order (with no
ties) iff every non-tree edge e comes after every tree edge on the tree path between e's endpoints
(the cycle property). If T_p = T_q = T, this holds at both ends. So every such pair (tree edge on
the path, non-tree edge) is in the same order at p and at q. Bubble sort only swaps pairs whose
order differs at the two ends, so it never swaps these pairs. At every intermediate order the cycle
property still holds, T stays the tree, and no edge changes type.

**Consequences:**
- The unpruned dim-1 walls of the tree test are exactly the vineyard walls, provided both use the
  same filter at each grid point. The code guarantees this by calling the same
  `compute_permutations`. `vineyards_step` re-sorts at every grid point, so the order does not
  depend on the path through the grid.
- The test agrees with bubble sort, not necessarily with the continuous motion of x along pq. The
  two can differ only on grid edges where every edge changes type an even number of times, for
  example where two sheets of the axis are closer than the grid spacing. The journal draft
  (Section 3.3) makes the same point.
- **The unpruned walls have no free boundary.** Each grid point carries a label T_x, and a wall
  separates two different labels. Around a Voronoi edge the cells form a cycle, and the walls on it
  can never number exactly 1, except at the boundary of the grid. Since the real axis does have
  boundary, pruning must remove the walls that close it up. This gives a cheap sanity check on any
  unpruned output.

### 3.3 Worked example

Six vertices A to F and seven edges. The numbers give the vertex order at p, and an edge's value is
its later vertex.

| | A | F | B | D | E | C |
| --- | --- | --- | --- | --- | --- | --- |
| rank at p | 1 | 2 | 3 | 4 | 5 | 6 |
| rank at q | 1 | 2 | 3 | 4 | 6 | 5 |

Between p and q only E and C swap.
- **Edge order at p:** AB, AD, BE, DE, EF, BC, CF. Ties are broken by index.
- **Kruskal at p:** AB, AD and BE join; DE closes the loop A-B-E-D; EF joins F; BC joins C; CF
  closes a loop. So T_p = {AB, AD, BE, EF, BC}.
- **Edge order at q:** AB, AD, BC, CF, BE, DE, EF. Now CF reaches F first, and EF closes a loop.
  So T_q = {AB, AD, BC, CF, BE}.
- **Comparison:** T_p \ T_q = {EF} and T_q \ T_p = {CF}. The trees differ, so the grid edge carries
  a wall, and the interchange is (b, c) = (EF, CF).
- **Bubble sort** reaches the same conclusion in six transpositions, of which only EF <-> CF is
  Faustian.

### 3.4 Which pairs interchange: symmetric exchange

The trees usually differ by more than one exchange. On the cylinder the median is 12, mostly
zero-persistence flips between edges that share a vertex. Pruning needs pairs (b, c), so the code
uses this rule:

> (b, c) is a candidate pair iff b is in T_p \ T_q, c is in T_q \ T_p, and both T_p - b + c and
> T_q - c + b are spanning trees.

Here T - e + f is a tree iff e lies on the tree path between f's endpoints. With one DFS of each
tree, that is an O(1) test (section 4).

Why the candidate set is never empty when the trees differ: the spanning trees of a graph are the
bases of a matroid. By the symmetric exchange property (Brualdi, 1969), for every b in T_p \ T_q
there is a c in T_q \ T_p with both exchanges valid. So "some candidate pair exists" is the same as
"the trees differ", and the wall test of section 3.2 is unchanged.

This rule is a choice, not a theorem. The tree pairs are not always the pairs bubble sort reports.
Bubble sort's pairs depend on the path it takes through the orders, while the tree pairs depend
only on p and q. What has been checked: on the cylinder, pruning the tree pairs with the real
`prune` command keeps exactly the same 136 walls as pruning the vineyard pairs. One advantage of the
tree pairs is that every one has a defined pre-meditation, because b is a tree edge at p and c is
one at q. With bubble-sort pairs, the paper's rule (emulated in Python) hit an undefined
pre-meditation on 3 of the cylinder's 7,092 wall segments.

### 3.5 Post-meditations: union-find on the dual graph, in reverse

The post-meditation of a birth-giving edge e at x is f_x(d) - f_x(e), where d = dth(e) is the
triangle that kills e's loop. The code finds d without a boundary matrix:

1. Make a graph whose nodes are the triangles of K and whose edges are the edges of K. Each edge of
   K joins its two triangles. This needs K to be a 2-manifold: every edge in one or two triangles.
2. Add one extra node, the *outside*. Every boundary edge (one triangle) joins its triangle to it.
3. Process the edges in *reverse* filter order with union-find. Each component's root is its
   triangle that comes *latest* in the forward filter. The outside counts as later than every
   triangle.
4. When edge e joins two different components, the root that comes earlier in the forward filter
   loses (the elder rule, run backwards). That root is dth(e), so lifetime(e) = f_x(dth(e)) - f_x(e).
5. If e joins a component to itself, its lifetime stays infinite. Death-giving edges are never read
   here, and on a surface with genus, essential loops never die.

**Why it tracks loops.** Stop the sphere at a radius r. A simplex is *covered* if it is in the
filter at this radius. All other simplices are *uncovered*.

The uncovered triangles form groups. Two uncovered triangles are in the same group if they share an
uncovered edge. Each group is called a *patch*. In the dual graph, each patch is one connected
component of the uncovered triangles and uncovered edges. Vertices do not help here: two uncovered
triangles that share a covered edge are in different patches, and an edge is always covered before
its triangles.

Each patch has a cycle of covered edges around it. Persistence tracks these cycles. One cycle is
redundant, so the number of independent cycles is the number of patches minus 1 (genus adds
essential cycles).

When the radius increases, two events change the patches:
- **An edge e becomes covered.** If e divides one patch into two patches, a cycle is born. Then e
  is a birth-giving edge. If e does not divide a patch, e is a tree edge.
- **The last triangle of a patch becomes covered.** The patch is then gone, and the cycle around it
  dies.

The cycle born at e separates the two new patches. It dies when the first of these two patches is
gone. The last triangle of that patch is dth(e).

Example: in `tube-example.svg`, the edge at c divides the uncovered surface into a short patch and
a long patch. The short patch is gone first. Its last triangle is at d.

**Why the pass runs in reverse order.** In forward order, patches divide. Union-find can merge
components, but it cannot divide them. In reverse filter order, each division becomes a merge:
- The uncovered region starts empty and grows.
- A patch first appears at its latest triangle. This triangle is the root of the patch.
- When the pass processes an edge e that joins two patches, these are the two patches that e
  divided in forward order.
- Compare the two roots. The root that comes earlier in the forward filter belongs to the patch
  that was gone first. This root is dth(e), and lifetime(e) = f_x(dth(e)) - f_x(e).
- The other root stays as the root of the merged patch.

**The three types of edge.**

| Result when the pass processes e | Type of e | Lifetime |
| --- | --- | --- |
| e joins two different patches | birth-giving, and its cycle dies | finite: f_x(dth(e)) - f_x(e) |
| e joins a patch to itself, and e is a tree edge | death-giving | not used |
| e joins a patch to itself, and e is not a tree edge | birth-giving, and its cycle never dies (genus) | infinite |

The outside node comes later than every triangle. A patch that touches the boundary of the surface
is never gone, so the outside node never loses a comparison. On a closed surface, the patch of the
last triangle has the same role: it wins every merge, and the last triangle is never paired with an
edge.

**In the code.** All triangle nodes exist from the start, and the loop runs over the edges only.
This gives the same result, because a triangle comes after its three edges in the filter, so in
reverse order it is already uncovered when its edges are processed. The roots are compared by
filter position (`t_perm.inv`).

This pass is the Kruskal pass again, on the dual graph and in reverse order: the 1-dimensional
persistence of the surface is the 0-dimensional persistence of its dual graph.

How it was checked:
- 120 of 120 random points on a sphere, a torus and the open cylinder agreed with a Z2 matrix
  reduction (`experiments/spanning_tree/test_duality.py`).
- In Rust, every lifetime that vineyards store matches exactly: 13,289 in the cube test, and
  119,635 on the cylinder in the Python check.

### 3.6 Pre-meditations: the elder rule in Kruskal (not implemented yet)

When a tree edge b merges two components, the younger component dies. The younger one is the one
whose oldest vertex (its root, the earliest vertex in the filter) comes later. That vertex is
a = bth(b), and Pre_x(b) = f_x(b) - f_x(a). To get it, Kruskal's union-find must keep the earliest
vertex as each component's root, and record a for every tree edge. The current code links roots
arbitrarily, because the tree itself does not depend on the elder rule.

For a candidate pair (b, c) on pq: Pre_p = Pre_p(b), with b a tree edge at p, and
Pre_q = Pre_q(c), with c a tree edge at q.

### 3.7 Dimensions 0 and 2 (not implemented yet)

The same argument works, and the labels are simpler than a tree.
- **Dimension 0.** Vertices have the empty simplex as their boundary (`complex.rs`: a vertex's
  `boundary` is `[0]`), so homology is reduced. Only the first vertex in the filter gives death; all
  others give birth. The label at x is the first vertex, the nearest one (ties by index). A
  transposition changes types only when it swaps the first two vertices, and then both flip. So
  bubble sort finds a dim-0 Faustian interchange iff the nearest vertex differs at p and q. The
  unpruned medial-axis staircase is the staircased Voronoi diagram of X. *Checked on the cylinder*
  (Python, against the vineyard output, 2026-12-12): the 4,241 dim-0 walls are exactly the grid
  edges whose nearest vertex differs.
- **Dimension 2.** On a connected closed surface only the last triangle gives birth (it completes
  the 2-cycle). The label is the last triangle in the filter: the highest-index triangle at the
  farthest vertex. Swapping the last two triangles flips both. A surface with boundary has no
  2-cycle, so it has no dim-2 interchanges; the cylinder has none. Up to tie-breaking, the unpruned
  circum-sphere staircase is the staircased farthest-point Voronoi diagram of X. With several closed
  components there are several birth-giving triangles. Vineyards then count a swap only for the
  first of them (the loop at the end of `perform_one_swap_top_dim`), and the trees must do the same.
- **Pairs.** Each wall gets one pair, the labels at p and at q, as
  `Swap { dim: 0, i: nearest at q, j: nearest at p }`. Vineyards may report more than one pair on a
  segment, when bubble sort brings an intermediate vertex to the front, so the pruned walls can
  differ. On the cylinder, 238 of the 4,241 dim-0 walls have more than one vineyard swap. On each of
  the other 4,003, the swap is exactly (i, j) = (nearest at q, nearest at p).
- **Lifetimes.** For dimension 0, Kruskal with the elder rule gives a component's lifetime as
  f(killing edge) - f(its root). It is 0 for a vertex that is not a local minimum; 96% of the stored
  dim-0 lifetimes on the cylinder are 0. For dimension 2, positive triangles never die, so both
  stored lifetimes are probably infinite. Confirm both against what vineyards store before relying
  on them.

## 4. The algorithm as implemented (dimension 1)

All of it is in `mars-core/src/spanning_tree.rs`, about 200 lines including a test.

`SpanningTrees::new(&complex)` builds, once, the triangles of every edge as `edge_tris[e] = [t1, t2]`.
A boundary edge gets `[t, nt]`, where index `nt` (the number of triangles) is the outside. It
returns an error if an edge is in 0 or 3+ triangles.

`SpanningTrees::at(x) -> PointTrees`, per grid point:
1. `complex.distances_to(x)` gives the values of vertices, edges and triangles, and
   `compute_permutations(complex, x)` gives the orders. `e_perm.map(k)` is the canonical index of
   the k-th edge in filter order, and `t_perm.inv(t)` is the filter position of triangle t.
2. Kruskal over the edges in order, with union-find on the vertices: `tree[e] = true` for edges that
   join two components.
3. Dual union-find over the edges in reverse order (section 3.5): `lifetime[e]` for birth-giving
   edges, infinite otherwise.
4. An iterative DFS of the tree, giving entry and exit times `tin`/`tout` and `parent_edge` per
   vertex. For a tree edge e with lower endpoint `child`, vertex w is below e iff
   `tin[child] <= tin[w] < tout[child]`. So "T - e + f is a tree" iff exactly one endpoint of f is
   below e (`exchangeable`).

`SpanningTrees::swaps(p, q) -> Vec<(Swap, f64, f64)>`, per grid edge:
- `out` = T_p \ T_q and `inn` = T_q \ T_p.
- For every b in `out` and c in `inn` with `exchangeable(p, b, c) && exchangeable(q, c, b)`, emit
  `(Swap { dim: 1, i: c, j: b }, lifetime_p(c), lifetime_q(b))`.
- The result is empty iff the trees agree.

The output follows the vineyard slim format exactly:
- `Swap.i` is birth-giving at the grid edge's first point ("from").
- `Swap.j` is birth-giving at the second point ("to").
- The two numbers are their lifetimes at those points, the post-meditations.

`mars-cli run --trees` (`run_trees` in `mars-cli/src/main.rs`):
- Computes `at(x)` for all grid points in parallel (rayon), then `swaps` for all grid edges in
  parallel. Grid edges come from `VineyardsGridMesh::edges()`, as (a, b) with a < b.
- Writes a slim state file `([dim0, dim1, dim2], Mars)` with dims 0 and 2 empty.
- Every grid edge is listed, including those with no swaps, as the vineyard slim output does.

Costs:
- Per grid point: one sort, O(n log n), then two near-linear union-find passes and an O(n) DFS.
- Per grid edge: O(n) to compare the trees, plus |out| × |inn| exchange tests.
- Memory: the per-point data is kept for all grid points, about 14 KB per point for n = 350.

## 5. Code map and commands

| What | Where |
| --- | --- |
| Tree test, lifetimes, pairs, test | `mars-core/src/spanning_tree.rs` |
| Filter orders (shared with vineyards) | `compute_permutations`, `mars-core/src/lib.rs` |
| Values of all simplices at x | `Complex::distances_to`, `mars-core/src/complex.rs` |
| Grid edges | `VineyardsGridMesh::edges`, `mars-core/src/grid.rs` |
| Vineyards (the reference) | `Mars::run_slim` and `vineyards_step`, `mars-core/src/lib.rs` |
| Slim pruning | `mod prune` in `mars-core/src/lib.rs` (`prune_dim`, `prune_euclidian`, `prune_common_face`, `prune_coboundary`, `prune_persistence`) |
| CLI | `mars-cli/src/main.rs`: `run_trees`, `run_slim`, `SlimFile` |
| Python prototype and checks | `experiments/spanning_tree/` (see its README) |
| Wall comparison of two state files | `experiments/spanning_tree/compare_slim.py` |

Commands, from the repo root:

```sh
cargo test -p mars_core --lib spanning_tree          # tree test vs vineyards on the BCC cube
cargo build --release -p mars-cli

cd examples
M=../target/release/mars-cli
$M run cylinder.obj -m cylinder_grid.obj -s -o /tmp/vine.bin       # vineyards
$M run cylinder.obj -m cylinder_grid.obj --trees -o /tmp/tree.bin  # trees
python3 ../experiments/spanning_tree/compare_slim.py /tmp/vine.bin /tmp/tree.bin 1
$M prune -s /tmp/vine.bin -o /tmp/vine_p.bin -p prune_cylinder.txt
$M prune -s /tmp/tree.bin -o /tmp/tree_p.bin -p prune_cylinder.txt
python3 ../experiments/spanning_tree/compare_slim.py /tmp/vine_p.bin /tmp/tree_p.bin 1
$M obj -s /tmp/tree_p.bin -a /tmp/axis.obj                         # walls as .obj
```

## 6. What has been verified

| Check | Result |
| --- | --- |
| Unpruned dim-1 walls, cylinder (350 vertices, 2,584 grid points, 7,141 grid edges) | 7,092 = 7,092 |
| Pruned dim-1 walls, cylinder, `prune_cylinder.txt` | 136 = 136 |
| Stored lifetimes equal to the vineyard ones | 13,289 of 13,289 (BCC cube test); 119,635 of 119,635 (cylinder, Python) |
| Unpruned walls, BCC grid around the closed test cube | 953 = 953 (`trees_match_vineyards_on_cube`) |
| Dual union-find vs Z2 reduction | 120 of 120 random points, on a sphere, a torus and the open cylinder |
| Bubble sort has a Faustian interchange iff the trees differ | 20,000 of 20,000 random graphs |
| Dim-0 vineyard walls = grid edges where the nearest vertex changes (cylinder, Python) | 4,241 = 4,241 |
| Time on the cylinder | trees 0.05 s wall, 0.33 s CPU; vineyards 2.11 s wall, 6.09 s CPU |

Not yet tried:
- a BCC grid at spacing l/3 on a real shape;
- a closed surface other than the test cube;
- complexes much larger than n = 350;
- dimensions 0 and 2 in Rust (dimension 0 is checked in Python only, dimension 2 not at all).

## 7. The plan: remaining work, in order

The open design decisions behind several of these steps are listed in `tree_todos.md`, under
"Decisions to make". Do not settle them silently.

**Step 1. Pre-meditations and the decided pruning rule.**
- Add the elder rule to Kruskal in `at()`, with the earliest vertex as each root, and store
  Pre_x(b) for every tree edge (section 3.6).
- Get Pre_p and Pre_q to the pruning step. Either widen the swap record or prune inside the tree
  run; this is an open decision.
- Implement the rule in both versions of `prune_persistence`: keep iff max(Pre) >= eps and
  max(Post) >= eps. Also switch `prune_euclidian` to the unsquared distance; old thresholds become
  their square roots.
- *Done when:* the cube test also checks the pre-meditations against an independent computation,
  for example a brute-force elder-rule Kruskal or the matrix reduction. The cylinder's pruned walls
  are then recomputed with the new rule and inspected.

**Step 2. Dimensions 0 and 2.**
- Labels are the first vertex and the last triangle (section 3.7). Emit one pair per wall, in the
  vineyard convention (`i` birth-giving at "from"; for dim 0, `i` = nearest at q and `j` = nearest
  at p), with the lifetimes vineyards would store.
- Write the dims 0 and 2 parts of the slim file, so that `--trees` no longer leaves them empty.
- *Done when:* the cube test compares the dim-0 and dim-2 walls and lifetimes with vineyards and
  they agree; the cylinder has no dim-2 walls; and the pruned dim-0 walls are compared on the
  cylinder, with any difference explained.

**Step 3. Scale and measure.**
- Fix slim pruning: build the face and coface maps once per `prune_dim`, not once per grid edge.
  Pruning now takes longer than the tree run.
- Bound the memory: walk the grid in blocks and free points whose grid edges are done, or recompute
  per grid edge. This is an open decision.
- Run larger and closed shapes, and a BCC grid at l/3. Record the time and peak memory against
  vineyards.
- Implement the free-boundary check of section 3.2 on an unpruned output: never exactly one wall
  around a Voronoi edge.
- *Done when:* a timing table over several sizes exists, and the walls match vineyards on every
  shape where vineyards finish. Compare the **pruned** walls too, not only the unpruned ones: the
  wall test is exact (section 3.2) but the pair rule is a choice (section 3.4), and pruning acts on
  the pairs. The 136 = 136 agreement on the cylinder is evidence, not proof; a closed surface and a
  second grid spacing are the cases that could diverge without the unpruned counts warning us.

**Step 4. Integrate.**
- Decide how trees are invoked: a flag, a subcommand, or the default for 2-manifolds.
- Decide what happens for non-manifold complexes.
- Wire the trees into the web demo. `mars-core` has no new dependency, so the wasm build works;
  there it runs single-threaded.
- Retire or tidy the Python prototype.

## 8. Tried and rejected

- **Trees as a pre-filter for vineyards.** The idea was to run vineyards only where the trees
  differ, but on the cylinder 99.3% of grid edges have different trees.
- **Following x continuously along each grid edge with a Kruskal (merge) tree.** The idea was to
  update the tree at each bisector crossing: a Faustian interchange only renames a node, but
  "rotations" also change the hierarchy. On the cylinder the Kruskal tree is nearly a chain (median
  depth 349 for n = 350). Each grid edge had about 2,100 rotations against about 23 Faustian
  interchanges, so this does more work than rebuilding at each grid point. Its only advantage is
  exactness, since it finds interchanges where x really meets them. Scripts:
  `kruskal_tree_check.py` and `rotation_count.py`.
- **Updating the tree swap by swap along bubble sort.** A grid edge has more swaps than a rebuild
  costs, and the updates would need link-cut or top trees.

## 9. Cost

With n vertices and g^3 grid points (g is the grid side in lattice steps):

| Method | Work over the whole grid |
| --- | --- |
| Reduce from scratch at every grid point | g^3 n^3 |
| Vineyards | g^3 n log n for the sorts, plus about c g^2 n^2 swaps at O(1) to O(n) each |
| Trees (walls only) | g^3 n log n + g^3 n |
| Trees with pairs and lifetimes | the above, plus the pair tests: about 1.5 (n/g)^2 per point on the cylinder |

Here c is the number of swaps per grid point in units of n^2/g: about 6.9 on the cylinder, where a
swap costs about 650 instructions. With a grid at spacing l/3 (l the triangle edge length), g grows
like sqrt(n), so the advantage of trees grows with n. Measured on the cylinder: 1.03 × 10^11
instructions for vineyards, against an estimated 10^9 for trees. The whole runs took 2.11 s against
0.05 s wall time, and 6.09 s against 0.33 s CPU time. Both include reading the inputs; vineyards use
4 threads, and trees use all cores.

## 10. Pitfalls

- **Sort with `compute_permutations`, not on your own.** Ties are common, and exact agreement with
  vineyards needs the same tie-breaking: stable sort by value, then canonical index.
- **Index spaces.** Swaps, trees and lifetimes use canonical indices, which index into
  `complex.simplices_per_dim[d]`. Filter positions come from `perm.inv(canonical)`.
- **`Reduction::persistence` is only for birth-giving simplices.** It panics otherwise. The slim
  format stores lifetimes of the birth-giving member at each end for this reason.
- **Units.** Lifetimes and the Euclidean threshold are in squared distance, for now.
- **Non-manifold input.** The dual union-find needs 2-manifolds. `SpanningTrees::new` refuses
  anything else rather than giving wrong lifetimes.
- **`compare_slim.py` compares walls only**, not pairs or lifetimes. For lifetimes, extend the Rust
  test.

## 11. Glossary

| Term | Meaning |
| --- | --- |
| K, X, n | the triangulated surface, its vertices, and their number |
| f_x | squared distance from x; an edge or triangle takes the maximum over its vertices |
| filter | the simplices sorted by f_x, ties by dimension and then index |
| grid edge, segment, pq | an edge of the grid between neighbouring points p and q |
| wall W_pq | the face dual to pq (for BCC, a face of a truncated octahedron) |
| T_x | the death-giving edges at x: Kruskal's minimum spanning tree for the filter order |
| Faustian interchange | a swap of two simplices that also swaps their types |
| bth, dth | birth and death partner in the persistence pairing |
| pre-, post-meditation | f(b) - f(bth b) and f(dth c) - f(c) for an interchange of b and c |
| slim file | MessagePack of `([Vec<(Index, Index, Vec<(Swap, f64, f64)>)>; 3], Mars)` |
| vineyards | the current method: matrix updates along bubble sort, per grid edge |
