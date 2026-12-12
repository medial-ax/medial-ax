# Spanning-tree wall test: Python prototype

Recovered on 2026-12-12 from the Claude Code transcripts of 2026-11-13 and 2026-11-26 (the
scratchpads they were written in had been cleared). Results are in `TODO.md` at the repo root.

## Check against the Rust output (the main script)

```sh
cd examples
../target/release/mars-cli run cylinder.obj -m cylinder_grid.obj -s -o ../experiments/spanning_tree/cyl_out.bin
../target/release/mars-cli prune -s ../experiments/spanning_tree/cyl_out.bin -o ../experiments/spanning_tree/cyl_pruned.bin -p prune_cylinder.txt
cd ../experiments/spanning_tree && python3 vs_rust.py
```

Expected (re-run 2026-12-12): unpruned dim-1 walls 7092 = 7092, pruned 136 = 136,
stored lifetimes 119635/119635.
`survives()` in `vs_rust.py` hard-codes the cylinder's dim-1 settings with the *current* code's
rules (squared Euclidean distance, 0.09 = 0.3^2; keep if either post lifetime >= 0.001).

## Files

| File | What it does |
|---|---|
| `vs_rust.py` | Per grid point: Kruskal tree, `bth` by the elder rule, `dth` by union-find on the dual graph in reverse order. Per segment: tree difference and candidate pairs. Compares walls and lifetimes with `mars-cli` output. |
| `mp.py` | Minimal MessagePack decoder for `mars-cli -s` output. |
| `pairing.py`, `meshes.py`, `test_duality.py` | Z2 reduction vs union-find pairing on sphere, torus and the open cylinder (`python3 test_duality.py ../../examples/cylinder.obj`). |
| `cylinder_sim.py` | Python bubble sort vs trees on cylinder segments: exchanges, candidate pairs, the paper's pre/post meditation rule (`python3 cylinder_sim.py <complex.obj> <grid.obj> <n_samples>`). |
| `inversions.py` | Vertex-order inversions per segment (swap counts). |
| `kruskal_tree_check.py`, `rotation_count.py` | Kruskal (merge) tree: LCA = path max; kinetic version along segments (not worth it). |
| `nov13/` | 2026-11-13: `bubble_mst.py` (bubble sort has a Faustian interchange iff the MSTs differ, random graphs), `kruskal_tree.py`, `swaps_per_segment.py` (cost model). |
| `patch_example.py`, `double_cross.py`, `figures/` | Figures for the "Spanning-Tree Speedup" page. Run `patch_example.py` here first; it writes `patch.json`, which `figures/gen_where.py` reads. |
