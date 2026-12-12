# Paper summaries

Reference notes on the two papers in this repo. Written 2026-12-12 from `paper.pdf` and
`new-paper.pdf`. The two are summarized separately; a comparison section at the end lists what
changed and what is still missing from the draft.

---

## 1. `paper.pdf` — "The Mid-sphere Cousin of the Medial Axis Transform"

Edelsbrunner, Stephenson, Thoresen. arXiv:2504.14743v2 (31 Jul 2026); published as
DGMM 2025, Springer LNCS 16296, 133–147. 14 pages, 7 sections + pseudocode appendix.
Status: **finished and published**. This is the conference paper.

### 1.1 Contribution

Introduces the **mid-sphere axis transform** of a smoothly embedded closed surface `M ⊆ R³`, a
third member of a family with the medial axis and the circum-sphere axis. All three are subsets
of the *symmetry set* (centers of spheres touching `M` in ≥ 2 points), which is itself
"hopelessly complicated"; the three axes are sparse skeleta each sensitive to a different kind of
feature. The mid-sphere axis is sensitive to **ridge-like structures** — the classical definition
of a ridge is differential and hyper-sensitive to noise, and the claim is that adding global
topological conditions gives more reliably computable access to the same structures.

Terminology is borrowed from polytope geometry: the mid-sphere of a convex polytope touches every
edge. Footnote 4 notes the Koebe–Andreev–Thurston circle packing theorem — every 2-connected
planar graph realizes as a polytope with a mid-sphere, which is *not* true for in-spheres or
circum-spheres.

### 1.2 Definition (Section 2)

**Definition 1.** `(x, r) ∈ R³ × R` is in `Mid(M)` if

1. `S = S(x,r)` touches `M` generically in at least two points `b ≠ c`
   ("generically" = `1/r` differs from both principal curvatures at the contact point);
2. there is a smooth closed curve `µ ⊆ M` through `b` and `c`, otherwise **inside** `S`;
3. there is a smooth closed curve `σ ⊆ S` through `b` and `c`, and a filling surface `τ` with
   `∂τ = σ`, both otherwise **inside** `M`.

`τ` may be any orientable 2-manifold with boundary `σ` (may have handles); its purpose is to
separate the two arcs of `µ \ {b,c}`. If `M ≅ S²`, condition (iii) follows from `σ` alone.

Generically `Mid(M)` is a 2-manifold in `R⁴`. The **mid-sphere axis** is its projection to `R³`
(forget `r`). Unlike the medial and circum-sphere axes, this projection need **not** be injective:
Figure 2 shows two coaxial elliptic cylinders whose concentric mid-spheres of different radii give
two sheets through the same center. So the mid-sphere axis can self-intersect.

### 1.3 Morse theory background (Section 3)

`fx : M → R`, `fx(y) = ‖y − x‖²` (squared, so it is smooth even at `x ∈ M`). Generically Morse.
Three *local* types by index: minima (0), saddles (1), maxima (2).

Two *global* types, read off the sublevel sets `M_r = fx⁻¹[0, r²]`:
- min: `β₀ + 1`, except the first, which takes `β₋₁` from 1 to 0 (reduced homology);
- saddle: either `β₀ − 1` (merge) or `β₁ + 1` (new loop);
- max: `β₁ − 1`, except the last, which takes `β₂` from 0 to 1.

Each non-degenerate critical point changes exactly one rank by exactly 1. It **gives birth** if the
rank goes up, **gives death** if it goes down.

### 1.4 Faustian interchanges (Section 4)

Along a 1-parameter family of smooth functions, Cerf theory says one can arrange for finitely many
non-Morse members, each violating exactly one Morse condition:

- **II** one degenerate critical point → *cancellation* (two critical points annihilate) or its
  inverse, *anti-cancellation*;
- **I** two critical points sharing a value → *interchange*.

**Definition 2.** A **Faustian interchange** is an interchange in which the two critical points
*swap their global types* — one goes from death-giving to birth-giving, the other the reverse.

Interchanging critical points that swap global types necessarily have the same index. Then:

| index | Faustian interchange of | corresponds to |
|---|---|---|
| 0 | two minima | medial axis |
| 1 | two saddles | **mid-sphere axis** |
| 2 | two maxima | circum-sphere axis |

**Theorem 1.** `(x, r)` is in `Mid(M)` iff `fx` has a Faustian interchange of two saddles at `r²`.
Proved both directions by looking at the component `X ⊆ M_r` containing `b, c`: `µ` exists iff
`X\{b}` and `X\{c}` are connected; `σ, τ` exist iff `X\{b,c}` is disconnected.

This is the unifying framework: the three axes are the three indices of the same phenomenon, and
the framework extends to `d` axis transforms for a hypersurface in `R^d`.

### 1.5 Pairing and meditations (Section 5)

Persistent homology pairs critical points by the elder rule; write `a = bth(b)`, `b = dth(a)`.
On a surface only three kinds of finite intervals exist: index (−1,0), (0,1), (1,2). Besides the
last maximum, `2·genus` saddles stay unpaired and represent `H_*(M)`.

For a Faustian interchange of saddles `b, c` with intervals `(a, b)` and `(c, d)` (Figure 5), the
interchange swaps the partners: afterwards `a = bth(c)`, `b = bth(d)`. Define

- **pre-meditation** `Pre_x(b,c) = fx(b) − fx(a) = r − ‖x − a‖`
- **post-meditation** `Post_x(b,c) = fx(d) − fx(c) = ‖x − d‖ − r`

with `a` the first point of the second component of `X\{b,c}` reached by the growing sphere and
`d` the last point of the first component of `M \ µ` reached by it. These quantify how robust the
interchange is and drive persistence pruning.

(Note: interchanging two saddles does **not** automatically make the interchange Faustian.)

### 1.6 Algorithm (Section 6)

Input: a triangulation `K` of `M` (each edge in exactly two triangles). For `x ∈ R³`, assign
`fx(u) = ‖u − x‖²` to each vertex and the **max over vertices** to each edge and triangle
(lower-star filtration). Sort by value, break ties by dimension → the *filter*. Compute the pairing
by boundary-matrix reduction. Vertices/edges/triangles play the roles of minima/saddles/maxima; a
transposition of two edges, one paired with a vertex and one with a triangle, is a Faustian
interchange if they replace each other in their pairs.

Only a measure-zero set of `x` catches an interchange in the act, so probe with **segments**:
run the **vineyard algorithm** (Cohen-Steiner–Edelsbrunner–Morozov) along the segment from `x′` to
`x′′`, maintaining filter and pairing through transpositions. This "amounts to running bubble sort
on the filter at `x′` using the filter at `x′′` as the target ordering".

Segments are edges of the **integer lattice `Z³`**. For the segment `(i,j,k) → (i+1,j,k)`, add the
axis-aligned square `(i + ½) × [j ± ½] × [k ± ½]` to the staircase approximation iff at least one
Faustian interchange occurs along it. Traversal: reduce from scratch at one point, then BFS across
the grid reusing the previous reduced matrix, sweeping each segment once.

**Counting.** Naively `O(g³n²)` interchanges on `[0,g]³` with `n` vertices. Better: a fixed pair of
vertices is interchanged along a segment only if the segment crosses their bisector plane, and
`O(g²)` segments cross a plane → `O(g²n²)` interchanges.

**The matrices.** Sparse column representation, `Z/2Z` (boolean) coefficients. Row and column
permutations `π_R`, `π_C` so swaps are `O(1)` at the price of an indirection on access. Columns are
sorted index lists; addition is a sparse xor merge. Profiling showed that finding the max row index
of a column by linear scan was the bottleneck (the permutation means it is not the last entry), so
the max row index is cached per column and maintained. The second vineyard matrix is stored
transposed so its row additions are column additions. Memory is the real constraint, so matrices
are dropped as early as possible — BFS wins over DFS because its front is much smaller.

**Pruning strategies** (Section 6, "Pruning strategies"):
- **Euclidean pruning** — Euclidean distance between the two interchanging simplices (midpoints for
  edges, barycenters for triangles) must exceed a threshold. Geodesic distance would likely be
  better. Used for all three axes.
- **Face pruning** — the two interchanging simplices must not share a common face. Applied to the
  mid-sphere and circum-sphere axes.
- **Coface pruning** — they must not share a common coface. Applied to the medial and mid-sphere
  axes.
- **Persistence pruning** — both pre- and post-meditation must exceed a threshold. "Indispensable"
  for the mid-sphere axis: it kills the many spurious loops formed by an edge and filled by a
  triangle at the same value. Used for all three axes.

Parallelism: segments are partitioned into a few sets processed in parallel.

Code availability: GitHub `medial-ax/medial-ax` plus a GitHub Pages live demo.

### 1.7 Figures

- Fig. 1 mid-sphere touching an ellipsoid at antipodal points (illustrating `µ`, `σ`, `τ`).
- Fig. 2 two coaxial elliptic cylinders → two sheets of the axis through one center.
- Fig. 3 `S ∩ M` for a flattened cylinder.
- Fig. 4 torus-with-a-nose: six sublevel sets + barcode.
- Fig. 5 pairing before/after a Faustian interchange of saddles.
- Fig. 6 pink medial / black mid-sphere / blue circum-sphere axes of an ellipsoid and a thickened
  (3,7)-torus knot.
- Fig. 7 hexagonal solid under increasing Euclidean pruning.
- Fig. 8 pruning matrix on a cube (+ a sphere and a "virus-like" shape).

### 1.8 Discussion (Section 7)

- Faustian interchanges give one framework for all three axes, in any dimension.
- The algorithm is a proof of concept. Promising: extend the **Voronoi heuristic** — Voronoi gives
  the medial axis, furthest-point Voronoi gives the circum-sphere axis, so the mid-sphere axis
  should come from "substructures from various **higher order** Voronoi tessellations". *(This is
  exactly what becomes the second algorithm of the journal version.)*
- Open: can the λ-medial axis of Chazal–Lieutier be extended to the mid-sphere axis?

### 1.9 Appendix A — pseudocode

`Initialize(v)`: order simplices by `f_v`, build and reduce the boundary matrix (`D = RU`).
`ProcessSegment(u,v)`: copy matrices, compute both orderings, take `BubbleInterchanges(π_u, π_v)`,
apply vineyard updates, record Faustian ones.
`Main(v₀)`: initialize, BFS over segments, eager matrix cleanup, then prune and output.

---

## 2. `new-paper.pdf` — "Mid-sphere Axes: Theory and Two Algorithms"

Edelsbrunner, **Fillmore**, Stephenson, Thoresen. 21 pages. Status: **incomplete draft** — several
sections are `[[bracketed notes to self]]`, Figures 6–11 are placeholders, and Appendix C is a
to-do list. This is the journal version.

### 2.1 Framing

The abstract reframes the whole family in one sentence: the mid-sphere axis consists of points
whose distance functions have **two or more critical points competing for a prominent position in
the filtration of sublevel sets**. The introduction builds the family from the minima formulation:

- two or more global **minima** → medial axis (equivalently, the *in-sphere axis*);
- two or more global **maxima** → circum-sphere axis;
- the saddle analogue → **mid-sphere axis**.

Main stated contribution: the mid-sphere axis itself, plus **two radically different algorithms**
for piecewise linear approximations.

- **Algorithm 1** (Section 3) — Faustian interchanges detected by vineyards while `x` moves along
  edges of the Delaunay mosaic of the **body-centered cubic (BCC) lattice**; output consists of
  faces of the dual Voronoi tessellation, limited to **seven** normal directions.
- **Algorithm 2** (Section 4) — selects faces of the **higher-order Voronoi tessellations** of the
  surface's vertices. No constant-direction limitation, but expensive where the axis branches along
  1-dimensional strata (curves) or 0-dimensional strata (points).

### 2.2 Section 2 — theory (largely carried over)

Definition 1 (mid-sphere axis transform), the Morse theory of `fx`, Definition 2 (Faustian
interchange), Theorem 2.1 (= old Theorem 1), the pairing, `Pre_x` and `Post_x` are all reproduced
essentially verbatim from the conference paper. Small changes:

- the Morse interval is **half-open** `(r, s]` rather than open `(r, s)`;
- barcode vocabulary is "gap, tunnel, void" rather than "gap, loop, closed surface";
- the typo "mid-sphere axis transform of F" in old Theorem 1 is fixed to "of M";
- the Figure-2 two-cylinders example, the polytope/Koebe footnote and the "hopelessly complicated
  object" paragraph have moved or been dropped from Section 2 (the last one now opens the
  Discussion).

### 2.3 Section 3 — First algorithm: honeycomb staircases from dual vineyards

This is the conference algorithm, generalized and given a much sharper justification.

**3.1 The mosaic of a lattice.** `Z³` restricts segments to three directions, so a very fine grid
is needed and alignment artifacts are a risk. Use instead the BCC lattice
`L = Z³ ∪ (Z³ + (½,½,½))`, whose Voronoi tessellation is a honeycomb of **truncated octahedra**
(six square + eight hexagonal faces). Fourteen neighbours → **seven** directions, so the staircase
is less biased. Define neighbours, and the **wall** `W_pq = V_p ∩ V_q`.

**3.2 Vineyards along segments.** (Partly a `[[placeholder]]`.) Triangulation `K` of `M` with
vertex set `X`; `fx(A) = ‖A − x‖²` on vertices, max over vertices on edges and triangles; sort by
value, ties by dimension then index → the filter; reduce the boundary matrix for the pairing.

The key new statement:

> An edge gives death iff its endpoints are not joined by a path of edges preceding it in the
> filter. So the death-giving edges are those chosen by **Kruskal's algorithm**: they form the
> **minimum spanning tree** of `K` with respect to the filter. A Faustian interchange of two edges
> is thus an **exchange in this tree**, one edge leaving and one entering.

Add the wall `W_pq` to the staircase when at least one Faustian interchange along `pq` survives
pruning.

**3.3 Computing Faustian interchanges.** (Header carries a `[[placeholder]]`, body is written.)

- Two vertices swap at most once along `pq`, at the bisector crossing. The vertex order determines
  the whole filter. But edges and triangles do **not** swap one pair at a time: one bisector
  crossing can move whole groups past each other, and two edges can swap twice.
- So instead of replaying the true order of events, **bubble-sort** the filter at `p` into the
  filter at `q`, swapping exactly once each pair whose order differs. Sort vertices, edges and
  triangles **separately**, since the pairing depends only on the within-dimension order.
- **Correctness of the substitution**: a transposition of two contiguous edges changes the global
  type of at most those two, and since the number of death-giving edges (= tree size) is fixed, it
  changes both or neither. An edge whose type differs at `p` and `q` therefore takes part in a
  Faustian interchange along *any* transposition sequence from `p` to `q`. Bubble sort can
  therefore only err on segments where **every** edge changes type an even number of times — e.g.
  where two sheets of the axis are closer together than the grid spacing.
- **Scheduling / memory**: reduce from scratch once per connected grid component, vineyard-update
  along every other segment, each segment once; BFS and discard matrices at a point once all its
  segments are done → a front of `O(g²)` points.
- **Counting**: `n = card X`, bounded genus so `O(n)` edges and triangles. Two simplices swap along
  `pq` only if `pq` crosses one of at most nine bisector planes of their vertices; a plane crosses
  `O(g²)` segments → `O(g²n²)` transpositions. At `O(n)` per update → **`O(g²n³)`**, against
  **`O(g³n³)`** for reducing from scratch at all `O(g³)` grid points.

**3.4 Pruning strategies.** Mostly a `[[placeholder]]`; the one written paragraph argues pruning is
essential, because unlike the critical points of a smooth function, most pairs of the filter have
zero or small persistence (an edge whose loop is immediately filled by a triangle of the same
value), so many Faustian interchanges of the filter have no smooth counterpart. **The four pruning
strategies of the conference paper are not yet written up here.**

**3.5 Alternative grids (BCC lattice).** `[[placeholder]]` — show the method is not limited to
affine transformations of `Z³`; a note suggests also considering **blue noise + Voronoi**, as done
in 2D in Stephenson's thesis.

### 2.4 Section 4 — Second algorithm: traversal of bisector arrangement

Entirely new (presumably Fillmore's work).

**Motivation.** For the medial axis, Amenta–Choi select Voronoi facets: a generic point on a
Voronoi facet centers a sphere through two sample points with all others outside, and given local
density relative to curvature there is a dichotomy — if the two points are close on the manifold,
the facet crosses the manifold; otherwise the facet is close to the medial axis. Chazal–Lieutier
prune using distances.

For the mid-sphere axis the analogue is harder: the sphere through the two contact points has
**other sample points inside it**. If `k − 1` points are inside, the facet belongs to the
**order-`k` Voronoi tessellation**, and `k` can change drastically from facet to facet. Building
all higher-order tessellations means an arrangement of `n` hyperplanes in `R⁴`, `O(n⁴)` cells, so
instead the arrangement is **explored locally**, limited to where a discrete Faustian interchange
can occur.

**4.1 Line arrangements and Voronoi tessellations.**
- **Bisector** `Π_AB` = zero set of `π_AB(x) = ‖x−A‖² − ‖x−B‖²` (which orients it).
- **Trisector** `Λ_ABC = Π_AB ∩ Π_BC ∩ Π_CA`, a line; inside `Π_AB` the trisectors over all
  `C ∈ X\{A,B}` form the **complete line arrangement**.
- **Quadsector** = intersection of two trisectors in the same plane.
- In general position: `n−2` trisectors, `C(n−2,2)` quadsectors/vertices, `(n−2)²` edges,
  `C(n−2,2) + (n−2) + 1` facets; total size `O(n²)`.
- For a facet `φ`, `In(φ) ⊆ X` is the set of points strictly inside `S(x,r)` for an interior
  `x ∈ φ` — well defined, constant over the facet. Crossing the trisector `Λ_ABC` into a
  neighbouring facet `ψ` either adds or removes exactly `C` from `In`.
- `Vor_k(X)`: cells correspond to `k`-subsets separable from the rest by a sphere. Neighbouring
  cells `η, ζ` have `In(η) = Y ∪ {A}`, `In(ζ) = Y ∪ {B}` with `|Y| = k−1`, and the separating facet
  is a facet of the line arrangement in `Π_AB` with `In(φ) = Y`.

> **Theorem 4.1.** For `X` in general position there is a bijection between the facets of the line
> arrangements in `Π_AB` over all `A,B ∈ X` and the facets of `Vor_k(X)` over all `1 ≤ k ≤ |X|`.
> Corresponding facets are equal, and `|In(φ)| = k − 1` means `φ` is a facet of `Vor_k(X)`.

*Remark*: lifting `X` to hyperplanes tangent to `x₄ = ‖x‖²` in `R⁴` gives a hyperplane arrangement
whose 2-dimensional sub-arrangement in `Π_A ∩ Π_B` projects to a **coarser** arrangement than the
complete line arrangement in `Π_AB`.

**4.2 Saddle and path conditions.** Now the edges `E` of the triangulation matter too;
`G = (X, E)`. For a facet `φ` in `Π_AB` with sphere `S(x,r)`:

- **Saddle Condition** — label the vertices of `Lk A` inside/outside `S(x,r)`; `A` is a *saddle
  w.r.t. `φ`* if the labels change **exactly four times** around the link (exactly 4 crossing
  edges). The same is required of `B`. Removing the crossing edges splits each link into four
  components, two inside and two outside. *(The draft asks `[[Why not allow six or more times?]]`
  — an open question, presumably about monkey saddles / higher-degree degeneracies.)*
- With the crossing edges removed, write `A₀, A₁` for the two inside components of `Lk A`,
  `B₀, B₁` likewise, and `G(φ) ⊆ G` for the subgraph induced by the points of `X` strictly inside
  `S(x,r)` (note `A, B ∉ G(φ)`).
- **Path Condition** — `A₀` and `A₁` lie in two different components of `G(φ)`, and so do `B₀` and
  `B₁`, and the two component pairs coincide. Equivalently (possibly after swapping `B₀`/`B₁`):
  there are paths `A₀ → B₀` and `A₁ → B₁` in `G(φ)`, and none `A₀ → B₁` or `A₁ → B₀`.

The saddle condition is local (neighbourhoods of the contact points); the path condition is global.
Together they are the discrete counterpart of conditions (ii)/(iii) of Definition 1.

**4.3 Computation.**

- *4.3.1 Saddle condition.* Only the neighbours of `A` and `B` matter, so build the **coarse line
  arrangement** in `Π_AB` from the trisectors `Λ_ABC` for `C` in the two links. Walking from facet
  `α` to a neighbour `β` flips exactly one vertex `C`; if `C` had `j ∈ {0,1,2}` crossing edges it
  now has `2 − j`, so the counts update in `O(1)` per step. With `m = |Lk A| + |Lk B|`, the
  arrangement has `O(m²)` facets and the whole test costs `O(m²)`.
- *4.3.2 Path condition.* A coarse facet `α` satisfying the saddle condition is a union of facets
  of the complete arrangement. Partition `X \ {A,B}` into `X_in` (inside every such sphere),
  `X_out` (outside every one), and `X_xing` (`C ∈ X_xing` iff `Λ_ABC` crosses `α`). Let `G_min`,
  `G_max` be induced by `X_in` and `X_in ∪ X_xing`; then `G_min ⊆ G(φ) ⊆ G_max` for every
  `φ ⊆ α`. Connectivity is monotone, so:
  - **Case 1** — `A₀,B₀` connected in `G_min` and `A₁,B₁` too, while `A₀,A₁` are in different
    components of `G_max`: **every** `φ ⊆ α` satisfies the path condition.
  - **Case 2** — `A₀,B₀` in different components of `G_max`, or `A₁,B₁` likewise, or `A₀,A₁` in the
    same component of `G_min`, or `B₀,B₁` likewise: **no** `φ ⊆ α` does.
  - **Case 3** — otherwise, pick `C ∈ X_xing`, split `α` by `Λ_ABC` into `α′, α″`, recompute the
    three sets, and **recurse**. The recursion bottoms out at the latest when `X_xing = ∅`, i.e. at
    a facet of the complete arrangement, where Cases 1 and 2 are exhaustive.
- *4.3.3 Searching the line arrangements.* **Empty — a stub.**

**4.4 Empirical scaling.** Implementation measured on five meshes: three icosasphere-based
ellipsoids (642 / 2,562 / 10,242 vertices; radii 0.66, 1.00, 1.66) and two smooth unions of four
tetrahedrally arranged triaxial ellipsoids, Tetra56 (15,802 vertices) and Tetra96 (47,354).
Protocol: eight worker processes, batches of eight contact pairs, one BLAS thread per process,
output threshold `λ = 0.2`. Times include worker startup, traversal, provenance construction and
area aggregation; they exclude input loading, seed selection, conformity cleanup, validation and
capture I/O.

| Example | n | m | processed pairs P | polygons F | area A | time (s) | peak RSS (GiB) |
|---|---|---|---|---|---|---|---|
| Ellipsoid small | 642 | 1,280 | 2,780 | 5,501 | 2.66618 | 7.76 | 1.981 |
| Ellipsoid medium | 2,562 | 5,120 | 10,031 | 21,626 | 2.65438 | 28.06 | 2.082 |
| Ellipsoid large | 10,242 | 20,480 | 36,653 | 86,806 | 2.65674 | 183.85 | 2.466 |
| Tetra56 | 15,802 | 31,600 | 51,340 | 116,620 | 19.87910 | 239.15 | 2.673 |
| Tetra96 | 47,354 | 94,704 | 140,820 | 329,525 | 21.49302 | 1325.22 | 4.000 |

`A` sums the areas of the emitted facets **separately**, not of their geometric union, which
preserves the multiplicity of sheets projecting to the same region.

Observations: across the ellipsoid series input grows ×15.95 while `P` grows ×13.18 and `F` ×15.78
(exponents ≈ 0.93 and 1.00 in `n`); areas differ by < 0.45 % and medium→large by 0.089 %, i.e.
**area converges**. For Tetra56→Tetra96, `n` ×3.00 but area grows 8.12 %, so **less evidence of
convergence**. Runtime exponents `α_T = log(T₂/T₁)/log(n₂/n₁)`: 0.93 small→medium, **1.36**
medium→large, 1.14 small→large (dominated by fixed startup — not asymptotic), **1.56** for the
tetrahedral pair. Memory exponents are small but RSS is sampled at 100 ms and includes worker
overhead, so they imply **no** sublinear space bound. Near-linear growth in `P` and `F` does not
mean near-linear scaling: branch checking still processes all input vertices for each prepared
polygon, and global vertex classifications grow ×16 for a ×4 vertex increase.

### 2.5 Section 5 — Discussion

One written paragraph (the symmetry set / ridges argument moved from the old introduction).
`5.1 Bottlenecks and Limitations`, `5.2 Code Availability` and `5.3 Figure Suggestions` are all
`[[placeholders]]`.

### 2.6 Appendices

- **A. Notation** — a complete symbol table.
- **B. Results and Definitions** — index of Definitions 1–2, Theorems 2.1 and 4.1.
- **C. To Do and Think About** — the authors' own list: add text about the two algorithms to the
  introduction; add introductory text about self-intersections to Section 2; **write Section 3**;
  write the path-condition and overall-search parts of Section 4; **write Section 5**.

### 2.7 Figures in the draft

Written: Fig. 1 (mid-sphere on an ellipsoid), Fig. 2 (torus-with-a-nose sublevel sets + barcode),
Fig. 3 (pairing across a Faustian interchange), Fig. 4 (BCC Delaunay mosaic + truncated-octahedron
Voronoi honeycomb), Fig. 5 (line arrangement inside a bisector).
Placeholders: Fig. 6 large ellipsoid mid-sphere (yellow) + medial (blue); Fig. 7 Tetra96 same;
Fig. 8 subdivision of the `AB` polygons by valid saddles; Fig. 9 ellipsoid output comparison;
Fig. 10 knot surface across algorithms; Fig. 11 tetrahedral-symmetry ellipsoid across algorithms.

---

## 3. What changed, and what is still open

### 3.1 Added in the journal version

1. **Christopher Fillmore** as an author, and Section 4 — a second, geometrically exact algorithm
   via higher-order Voronoi tessellations. This realizes the "extend the Voronoi heuristic" idea
   that the conference paper listed as future work.
2. **BCC lattice** in place of `Z³`: 7 wall directions instead of 3, truncated-octahedron
   honeycomb walls, less directional bias at the same resolution.
3. A real **justification for bubble sort**. The conference paper just said the vineyard sweep
   "amounts to running bubble sort"; the journal version proves bubble sort finds a Faustian
   interchange of edges iff the spanning trees at the two endpoints differ, and names the only
   failure mode (every edge changes type an even number of times).
4. The **Kruskal / minimum-spanning-tree characterization** of death-giving edges, and
   "Faustian interchange = tree exchange".
5. **Sharper complexity**: `O(g²n²)` transpositions, `O(g²n³)` total vs `O(g³n³)` from scratch,
   `O(g²)` memory front. The conference version only bounded the interchange count.
6. **Theorem 4.1** (line arrangements ↔ higher-order Voronoi facets), the saddle and path
   conditions, and the `G_min ⊆ G(φ) ⊆ G_max` monotonicity argument driving the recursive facet
   decomposition.
7. **Empirical scaling tables** for algorithm 2.

### 3.2 Dropped or not yet carried over

- All four **pruning strategies** (Euclidean / face / coface / persistence) — Section 3.4 is a stub
  with one paragraph of motivation.
- The **matrix implementation** notes (sparse columns, permutations, cached max row index,
  transposed second matrix, BFS for memory). Partly re-expressed as the scheduling paragraph in
  3.3, but the data-structure detail is gone.
- The **pseudocode appendix**.
- The **two-coaxial-cylinders figure** motivating non-injectivity of the projection, the polytope /
  Koebe–Andreev–Thurston footnote, and the λ-medial-axis open question.
- **Code availability** — now an open question in `5.2`.
- The conference paper's **pruning figures** (hexagonal solid, pink/black/blue cube matrix).

### 3.3 Open questions visible in the draft

- `[[Why not allow six or more times?]]` in the saddle condition (4.2) — what happens at monkey
  saddles and higher-order contacts.
- Blue noise + Voronoi probe points in 3D (3.5), done only in 2D in the thesis.
- Where the time goes, separately for the two algorithms (5.1).
- Whether to publish the code for both algorithms (5.2).
- Whether the Tetra area is converging at all (4.4).

### 3.4 Where the repo stands relative to the draft

- `mars-core/src/spanning_tree.rs` implements the tree characterization of §3.2 **as an algorithm**,
  not just as a proof device: Kruskal for the tree, union-find on the dual graph in reverse filter
  order for the cycle lifetimes, DFS times for the exchange test. On `examples/cylinder` it finds
  the same 7,092 unpruned and 136 pruned dim-1 walls as vineyards, in 42 ms instead of 2.1 s.
  **The draft does not mention this at all** — §3.3 still presents vineyards as the method.
- BCC lattice support and the tree code are on branch `treeture` (commits `697773f`, `8bb801f`,
  branched from `feature/add_bcc_lattice_and_voronoi`, pushed 2026-12-12). `master` and the web
  demo are still cubic-only, which matters for §5.2.
- Pruning in the code does not yet match the paper text: pre-meditation is never computed, and
  Euclidean pruning compares against the *squared* centroid distance.
- Only dimension 1 is covered by the tree code; dims 0 (medial) and 2 (circum-sphere) still run
  through vineyards. Dim 0 is verified in Python on the cylinder (the 4,241 vineyard walls are
  exactly the grid edges where the nearest vertex changes); dim 2 is untried.

Task-level versions: `tree_todos.md` (the checklist), `span_plan.md` (the spanning-tree method and
plan), `TODO.md` (longer notes and the November experiments).

---

## 4. Notes for the journal rewrite

Collected 2026-12-12 while reading the two papers against the code. Nothing here is decided; it is
the list of things the rewrite of Sections 3 and 5 has to deal with.

### 4.1 Section 3 should be built around the spanning-tree algorithm

The draft already proves the key fact in §3.2 — death-giving edges are the Kruskal tree, a Faustian
interchange of edges is a tree exchange — but uses it only to license bubble sort. The repo turns
the same fact into the algorithm, and vineyards drop out of dimension 1 entirely.

- **The complexity claim changes.** §3.3 currently advertises `O(g²n³)` for vineyards (`O(g²n²)`
  transpositions at `O(n)` per update) against `O(g³n³)` for reducing from scratch. Trees are
  `O(n log n)` per grid point plus a small exchange enumeration per segment, so `O(g³ n log n)`.
  That beats `O(g²n³)` unless `g > n²/log n`. At the `l/3` grid spacing the experiments use, `g`
  grows like `√n`, so the advantage grows with `n`.
- **The correctness caveat is unchanged.** The tree test fires exactly when the trees differ, which
  is precisely the condition §3.3 already proves bubble sort detects. The "every edge changes type
  an even number of times" failure mode is shared, not worsened.
- **Two claims the vineyard version cannot make.** There is no dependency between grid points, so
  the method is embarrassingly parallel (no BFS ordering, no matrices carried from point to point);
  and memory drops from an `O(g²)` front of reduced matrices to nothing, if the grid is walked in
  blocks.
- **Pruning needs a second idea, which should be stated as such.** The trees give the walls and
  `bth`; `dth` comes from a separate pass, union-find on the dual graph in reverse filter order.
  That is where the 2-manifold requirement comes from, and without it the method would find walls
  but could not prune them.
- **New citation needed.** The candidate-pair rule rests on the symmetric exchange property of
  matroid bases (Brualdi 1969): for every `b ∈ T_p \ T_q` there is a `c ∈ T_q \ T_p` with both
  exchanges valid, so "a candidate pair exists" ≡ "the trees differ". See `span_plan.md` §3.4.
- Vineyards should stay in the text as the fallback: non-manifold complexes, and dims 0 and 2 until
  those land.

### 4.2 The two algorithms are reading the same arrangement

The draft presents Sections 3 and 4 as "two radically different algorithms" and never says what
they have in common. They are both reading the arrangement of the `C(n,2)` bisector planes of `X`:

- §3.3 already observes that two simplices swap along `pq` only if `pq` crosses one of nine bisector
  planes of their vertices. So the decomposition of `R³` into cells where the MST is constant is a
  coarsening of the bisector arrangement.
- §4 traverses that same arrangement directly.

Algorithm 1 **samples** the arrangement with a grid; algorithm 2 **traverses** it. That sentence
belongs in the introduction.

The specialization by dimension is worth stating too, and is now checked:

| dimension | label at `x` | unpruned staircase is |
|---|---|---|
| 0 (medial) | the nearest vertex | the Voronoi diagram of `X` |
| 1 (mid-sphere) | the whole spanning tree | the MST-change decomposition, assembled from higher-order Voronoi facets by Theorem 4.1 |
| 2 (circum-sphere) | the last triangle | the farthest-point Voronoi diagram of `X` |

This also motivates §3.4 better than the current paragraph does: the unpruned dim-0 output is the
*whole* Voronoi diagram, and the medial axis is only a subset of it — exactly the Amenta–Choi
situation §4.1 already cites. The dim-1 analogue is the free-boundary argument in `span_plan.md`
§3.2: each grid point carries the label `T_x`, a wall separates two different labels, so around a
Voronoi edge the walls can never number exactly 1 except at the grid boundary. The real axis does
have boundary, so pruning is what must remove the walls that close it up.

### 4.3 Specific corrections and gaps

- **Units.** §2.2 defines `f_x` as the *squared* distance, but equations (1) and (2) write
  `Pre = r − ‖x − a‖` and `Post = ‖x − d‖ − r`, unsquared. The code is squared throughout
  (`span_plan.md`, Pitfalls). Decide which the paper means; it determines whether one `eps` can
  serve both meditations, and it is the same issue as the Euclidean-pruning fix where thresholds
  become their square roots.
- **`Pre` can be undefined.** `Pre_x(b,c) = f_x(b) − f_x(bth b)` has no value when `b` is essential.
  The Python emulation hit this on 3 of the cylinder's 7,092 wall segments. Tree pairs never do,
  because `b` is a tree edge at `p` and `c` is one at `q` by construction — worth saying explicitly
  as an advantage of the tree pairs.
- **`[[Why not allow six or more times?]]` (§4.2).** Four link crossings is a non-degenerate index-1
  saddle; two is a regular point, zero an extremum, and `2k` for `k ≥ 3` a monkey saddle — a
  degenerate critical point that Definition 1's "touches generically" already excludes in the smooth
  setting. The answer is presumably: non-generic, handled by symbolic perturbation.
- **Two uncited references.** `[10]` Edelsbrunner–Mücke, *Simulation of Simplicity*, and `[8]`
  Edelsbrunner, *Edge-skeletons in arrangements*, are in the bibliography but appear nowhere in the
  body. Presumably intended for the degeneracy question above and for the empty §4.3.3.
- **`λ = 0.2`** in §4.4 is called the "output threshold" and is never defined. If it is a pruning
  parameter, the pruning asymmetry between the two algorithms is smaller than it looks.
- **§3.5 can cover FCC nearly for free.** `blender_scripts/cubic_lattices.py` already builds FCC with
  its rhombic-dodecahedron Voronoi cells (12 faces, 6 normal directions, against BCC's 14 and 7).
- **Typos.** Appendix A and the §3.4 placeholder both spell it "medidation". Old Theorem 1's
  "mid-sphere axis transform of F" is already fixed to "of M" in the draft.

### 4.4 Comparing the two algorithms (content for §5.1 and Figures 9–11)

- **Area will not work as the comparison metric.** `A` converging across the ellipsoid series is good
  validation for algorithm 2 on its own, but a staircase's area does not converge to the true area —
  the staircase paradox — and seven normal directions improves the constant, not the convergence.
  Figures 9–11 should compare by Hausdorff or one-sided distance.
- **The pruning asymmetry is structural, not incidental.** Algorithm 1's spurious interchanges come
  from ties in the lower-star filter (an edge whose loop a same-valued triangle fills immediately);
  algorithm 2 sidesteps them by working on link combinatorics directly. Worth stating as a
  difference in kind.
- **Algorithm 2 has no complexity statement at all**, only measurements. The arrangement is `O(n⁴)`
  in the worst case and the measured growth is about `n^1.4`; an output-sensitive bound would
  strengthen the section considerably.
- **The `Z³`-vs-BCC figure substantiates §3.1.** The claim that seven directions make the staircase
  "less biased" is currently asserted without evidence. The planned figure (one shape, both grids,
  about the same number of grid edges) is the direct test and should probably outrank the
  grid-spacing sweep.
- **Figure 3 of the conference paper is already the worked example.** The flattened cylinder with
  `b` and `c` in dark blue is the elliptical tube written up in `mid-sphere-intuition.md`; it could
  carry an explanatory panel rather than just an illustration.
