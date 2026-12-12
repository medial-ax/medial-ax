//! The spanning-tree wall test for dimension 1, a cheaper alternative to vineyards.
//!
//! At a point `x`, the death-giving edges of the lower-star filtration of `|. - x|^2` form the
//! minimum spanning tree of the complex (Kruskal).  A grid edge `(p, q)` carries a Faustian
//! interchange of edges iff the trees at `p` and `q` differ, so the unpruned dim-1 walls are
//! exactly the grid edges whose trees differ.
//!
//! For pruning, each grid edge reports the pairs `(c, b)`, `b` leaving the tree and `c`
//! entering, for which both `T_p - b + c` and `T_q - c + b` are trees (a symmetric exchange),
//! together with the lifetime of the cycle born at `c` at `p` and at `b` at `q`.  Those lifetimes
//! come from union-find on the dual graph (the triangles) in reverse filter order, which needs a
//! 2-manifold, possibly with boundary.
//!
//! The output has the format of [crate::Mars::run_slim], so the slim pruning and export apply
//! unchanged.  Python prototype and results: `experiments/spanning_tree/` and `TODO.md`.

use crate::{
    complex::{Complex, Pos},
    compute_permutations,
    sneaky_matrix::CI,
    Swap,
};

/// The complex, with the one or two triangles of every edge.
pub struct SpanningTrees<'a> {
    complex: &'a Complex,
    /// Triangles of each edge; the index `#triangles` stands for the outside of a boundary edge.
    edge_tris: Vec<[usize; 2]>,
}

/// What the wall test needs at one point.
pub struct PointTrees {
    /// Whether each edge is in the spanning tree (gives death).
    tree: Vec<bool>,
    /// For each birth-giving edge, the lifetime of its cycle in squared distances, as
    /// [crate::Reduction::persistence] gives it (infinite for an essential cycle).
    lifetime: Vec<f64>,
    /// DFS entry and exit times of every vertex in the tree (a forest if the complex is not
    /// connected), and the edge to its parent (`usize::MAX` at roots).
    tin: Vec<u32>,
    tout: Vec<u32>,
    parent_edge: Vec<usize>,
}

fn find(parent: &mut [usize], mut a: usize) -> usize {
    while parent[a] != a {
        parent[a] = parent[parent[a]];
        a = parent[a];
    }
    a
}

impl<'a> SpanningTrees<'a> {
    /// Fails unless every edge is in one or two triangles.
    pub fn new(complex: &'a Complex) -> Result<Self, String> {
        let nt = complex.simplices_per_dim[2].len();
        let mut tris = vec![Vec::new(); complex.simplices_per_dim[1].len()];
        for (t, s) in complex.simplices_per_dim[2].iter().enumerate() {
            for &e in &s.boundary {
                tris[e as usize].push(t);
            }
        }
        let edge_tris = tris
            .iter()
            .enumerate()
            .map(|(e, ts)| match ts[..] {
                [a] => Ok([a, nt]),
                [a, b] => Ok([a, b]),
                _ => Err(format!(
                    "edge {e} is in {} triangles; the spanning-tree test needs a 2-manifold",
                    ts.len()
                )),
            })
            .collect::<Result<_, _>>()?;
        Ok(Self { complex, edge_tris })
    }

    fn ends(&self, e: usize) -> [usize; 2] {
        let b = &self.complex.simplices_per_dim[1][e].boundary;
        [b[0] as usize, b[1] as usize]
    }

    /// The spanning tree, the lifetimes and the tree's DFS times at the point `x`.
    pub fn at(&self, x: Pos) -> PointTrees {
        let (vd, ed, td) = self.complex.distances_to(x);
        let (_, e_perm, t_perm) = compute_permutations(self.complex, x);
        let (nv, ne, nt) = (vd.len(), ed.len(), td.len());
        let edges_in_order = (0..ne as CI).map(|k| e_perm.map(k) as usize);

        // Kruskal: an edge gives death iff it joins two components.
        let mut parent: Vec<usize> = (0..nv).collect();
        let mut tree = vec![false; ne];
        for e in edges_in_order.clone() {
            let [a, b] = self.ends(e).map(|v| find(&mut parent, v));
            if a != b {
                parent[a] = b;
                tree[e] = true;
            }
        }

        // Dual graph in reverse order, elder rule: a root is the oldest triangle of its component
        // (the latest in filter order; the outside is older than all), and an edge joining two
        // components is killed by the root of the younger one.
        let age = |t: usize| {
            if t == nt {
                CI::MAX
            } else {
                t_perm.inv(t as CI)
            }
        };
        let mut parent: Vec<usize> = (0..=nt).collect();
        let mut lifetime = vec![f64::INFINITY; ne];
        for e in edges_in_order.rev() {
            let [a, b] = self.edge_tris[e].map(|t| find(&mut parent, t));
            if a != b {
                let (old, young) = if age(a) > age(b) { (a, b) } else { (b, a) };
                parent[young] = old;
                lifetime[e] = td[young] - ed[e];
            }
        }

        // DFS times, for "is edge x on the tree path between u and v".
        let mut adj = vec![Vec::new(); nv];
        for e in (0..ne).filter(|&e| tree[e]) {
            let [a, b] = self.ends(e);
            adj[a].push((b, e));
            adj[b].push((a, e));
        }
        let (mut tin, mut tout, mut parent_edge) =
            (vec![u32::MAX; nv], vec![0; nv], vec![usize::MAX; nv]);
        let mut clock = 0;
        for root in 0..nv {
            if tin[root] != u32::MAX {
                continue;
            }
            tin[root] = clock;
            clock += 1;
            let mut stack = vec![(root, 0)];
            while let Some(&(v, i)) = stack.last() {
                match adj[v].get(i) {
                    Some(&(w, e)) => {
                        stack.last_mut().unwrap().1 += 1;
                        if e != parent_edge[v] {
                            (tin[w], parent_edge[w]) = (clock, e);
                            clock += 1;
                            stack.push((w, 0));
                        }
                    }
                    None => {
                        tout[v] = clock;
                        stack.pop();
                    }
                }
            }
        }

        PointTrees {
            tree,
            lifetime,
            tin,
            tout,
            parent_edge,
        }
    }

    /// Whether `T_p - e + f` is a tree, for a tree edge `e` of `p`: whether `e` is on the tree path
    /// between the ends of `f`.
    fn exchangeable(&self, p: &PointTrees, e: usize, f: usize) -> bool {
        let [a, b] = self.ends(e);
        let child = if p.parent_edge[a] == e { a } else { b };
        let below = |w: usize| p.tin[child] <= p.tin[w] && p.tin[w] < p.tout[child];
        let [u, v] = self.ends(f);
        below(u) != below(v)
    }

    /// The candidate dim-1 interchanges along the grid edge from `p` to `q`, as
    /// `(Swap { i: c, j: b }, lifetime of c at p, lifetime of b at q)`, like [crate::Mars::run_slim].
    /// Empty iff the trees agree.
    pub fn swaps(&self, p: &PointTrees, q: &PointTrees) -> Vec<(Swap, f64, f64)> {
        let leaving = |p: &PointTrees, q: &PointTrees| {
            (0..p.tree.len())
                .filter(|&e| p.tree[e] && !q.tree[e])
                .collect::<Vec<_>>()
        };
        let (out, inn) = (leaving(p, q), leaving(q, p));
        let mut swaps = Vec::new();
        for &b in &out {
            for &c in &inn {
                if self.exchangeable(p, b, c) && self.exchangeable(q, c, b) {
                    let swap = Swap {
                        dim: 1,
                        i: c as CI,
                        j: b as CI,
                    };
                    swaps.push((swap, p.lifetime[c], q.lifetime[b]));
                }
            }
        }
        swaps
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        grid::VineyardsGridMesh,
        test::{block_to_obj, lattice_block, test_complex_cube, Lattice, ObjOptions},
        Grid, Mars,
    };
    use std::collections::BTreeSet;

    /// On the cube with a BCC grid in generic position, the trees find exactly the grid edges on
    /// which vineyards report a dim-1 Faustian interchange, and every lifetime vineyards store
    /// equals the one from the dual union-find.
    #[test]
    fn trees_match_vineyards_on_cube() {
        let complex = test_complex_cube();
        let block = lattice_block(
            Lattice::Bcc,
            [4, 4, 4],
            0.4123,
            Pos([0.0137, -0.0129, 0.0071]),
        );
        let obj = block_to_obj(&block, &ObjOptions::default());
        let grid = VineyardsGridMesh::read_from_obj_string(&obj).unwrap();
        let st = SpanningTrees::new(&complex).unwrap();
        let points: Vec<_> = grid.points.iter().map(|&x| st.at(x)).collect();
        let mars = Mars {
            complex: Some(complex.clone()),
            grid: Some(Grid::Mesh(grid)),
        };
        let vineyards = mars.run_slim(|_, _| {}).unwrap();

        let (mut lifetimes, mut walls_v, mut walls_t) = (0, BTreeSet::new(), BTreeSet::new());
        for (a, b, swaps) in &vineyards[1] {
            let (a, b) = (a.0[0] as usize, b.0[0] as usize);
            for (s, from, to) in swaps {
                let got = (
                    points[a].lifetime[s.i as usize],
                    points[b].lifetime[s.j as usize],
                );
                assert_eq!(got, (*from, *to), "{s:?} on grid edge ({a}, {b})");
                lifetimes += 1;
            }
            if !swaps.is_empty() {
                walls_v.insert((a.min(b), a.max(b)));
            }
            if !st.swaps(&points[a], &points[b]).is_empty() {
                walls_t.insert((a.min(b), a.max(b)));
            }
        }
        assert!(lifetimes > 0 && !walls_v.is_empty());
        assert_eq!(walls_t, walls_v);
    }
}
