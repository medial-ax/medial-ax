# Pruning with the spanning-tree method: options

Written 2026-12-12. Status: ideas only. Nothing here is implemented and nothing is decided.

This note is about *where* pruning runs, not about which pruning rules to use. For the rules and
the changes already decided (pre-meditations, unsquared Euclidean distance), see `tree_todos.md`,
"Pruning changes already decided". For the spanning-tree method itself, see `span_plan.md`.

## 1. How it works today

Pruning is a separate step after the run:

```sh
mars-cli run   complex.obj -m grid.obj --trees -o out.bin     # all candidate pairs, unpruned
mars-cli prune -s out.bin -o pruned.bin -p prune_settings.txt # filter the pairs
mars-cli obj   -s pruned.bin -a axis.obj                      # write the walls
```

- `run --trees` writes, for every grid edge, all candidate pairs `(b, c)` with two lifetimes each
  (the post-meditations), in the slim format.
- `prune --slim` reads the file back and filters the pairs (`mod prune` in `mars-core/src/lib.rs`).
  A wall is kept iff at least one of its pairs survives.

This split was made for vineyards. There the run was slow, so it was worth storing everything and
trying pruning parameters afterwards without a rerun.

## 2. Why the split no longer pays

Numbers from `examples/cylinder` (`tree_todos.md`):

| Step | Time |
| --- | --- |
| `run --trees`, trees and walls | 42 ms |
| `prune --slim` on the result | 2.5 s |

- A rerun of the trees is now about 60 times faster than the pruning step it was meant to avoid.
- Most of the pruning time is avoidable (`prune_common_face` and `prune_coboundary` rebuild a hash
  map over all simplices for every grid edge), but even after that fix the step still writes and
  re-reads every candidate pair.
- The decided pruning rule needs the pre-meditations. The slim record holds two numbers per pair,
  so the two-phase design forces a new file format. Inside the run, the pre-meditations can be read
  directly from the per-point records.

## 3. Why pruning can move inside the run

Every pruning rule is a test on one pair `(b, c)`:

| Rule | Test | Needs |
| --- | --- | --- |
| Euclidean | distance between the midpoints of `b` and `c` | the complex |
| Face | `b` and `c` share a vertex | the complex |
| Coface | `b` and `c` lie on a common triangle | the complex |
| Persistence | the meditations of the pair against a threshold | the two per-point records |

No rule looks at other pairs or at other grid edges. So pruning is a filter that can run inside the
pair loop of `SpanningTrees::swaps` (`mars-core/src/spanning_tree.rs`), where `b`, `c` and both
per-point records are already available.

If a later rule does need neighbouring walls (for example, removing isolated walls), it can run as
a second pass on the list of walls. It does not need the pairs.

## 4. Options

| | What it does | Gains | Costs |
| --- | --- | --- | --- |
| **A. Keep two phases** | Fix the hash-map rebuild in `prune --slim`; widen the slim record for the pre-meditations | Least change; the same path serves vineyards | A new file format; still writes and re-reads every pair |
| **B. Filter inside `swaps`** | `swaps` takes the pruning parameters and returns only the surviving pairs; `run --trees` writes the pruned walls, or the `.obj`, directly | No format change for the pre-meditations; small output; one command | To try other parameters, the trees are run again |
| **C. B with early exit** | Stop at the first surviving pair; return only "wall or no wall" | Fastest; the cheap tests can run before `exchangeable` | No pair lists, so no statistics on what was pruned |
| **D. Keep the per-point records, redo only the per-edge step** | A library object holds the results of `at(x)`; `walls(params)` can be called many times | Parameter sweeps and sliders in the web demo redo only the cheap half | Memory: about 14 KB per grid point on the cylinder (n = 350), growing like (grid points) × n |

## 5. Proposal

**B, built on one shared per-pair test**, for example `keeps(b, c, meditations) -> bool`.

- `swaps` calls it inline. `prune --slim` calls the same function.
- `prune --slim` must stay for now: the vineyard path still produces slim files for dimensions 0
  and 2 and for non-manifold complexes.
- The slow pruning is fixed as a side effect. All four tests are direct lookups on the complex, so
  the per-call hash maps are not needed.
- Keep a flag that writes the unpruned pairs in today's slim format.
  `experiments/spanning_tree/compare_slim.py` needs it to compare with vineyards.

**D later**, when the web demo gets the trees. Interactive pruning there needs exactly this.

**C only if needed.** It is a small step from B. With a median of 14 candidate pairs per grid edge
on the cylinder, the pair loop will not show up in a profile for now.

## 6. Observations

- **For dimension 1, coface pruning is redundant when face pruning is on.** Two edges on a common
  triangle always share a vertex. So every pair that coface pruning removes is already removed by
  face pruning. This settles the open item "Coface pruning" in `tree_todos.md` as far as the output
  is concerned: turning it on for the mid-sphere axis changes nothing. What remains is only what the
  paper text says. (This holds for dimension 1 only. In dimension 0, coface pruning is the only one
  of the two that applies.)
- **The pre-meditations are missing in every option.** They need the elder rule in the Kruskal pass
  of `at()`: keep the earliest vertex as the root of each component, and record it for every tree
  edge (`span_plan.md`, section 3.6). `UnionFind::union_elder` already exists for the dual pass, so
  this is a small change.
- **Units.** The Euclidean threshold is compared with the squared distance today, and the lifetimes
  are differences of squared distances. Moving the tests into one shared function is a good moment
  to make the decided change to unsquared Euclidean distance (`tree_todos.md`).
- **The pairs are a choice.** The walls of the tree method equal the vineyard walls exactly, but
  the candidate pairs need not equal the bubble-sort pairs (`span_plan.md`, section 3.4). Pruned
  output can therefore differ between the two methods on shapes not yet tried. Inline pruning does
  not change this, but the unpruned dump is what makes it testable.

## 7. Open questions

- Is "run again to change the parameters" acceptable for the CLI, or should one run be able to
  produce several parameter settings (option D from the start)?
- What does `run --trees` write when it prunes inline: the pruned pairs in the slim format (so that
  `obj --slim` reads it unchanged), a plain list of walls, or the `.obj` directly?
- Should the pruned output keep the surviving pairs at all? They are useful for statistics (for
  example, the share of interchanges removed by face pruning, which the grid-spacing experiment in
  `tree_todos.md` asks for), but they are not needed to draw the walls.
- Where does the shared test live: in `mod prune`, or next to the tree code?
