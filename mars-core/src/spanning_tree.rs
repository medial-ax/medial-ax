//! The spanning-tree wall test for dimension 1, a cheaper alternative to vineyards.
//!
//! At a point `x`, the death-giving edges of the lower-star filtration of `|. - x|^2` form the
//! minimum spanning tree of the complex. A grid edge `(p, q)` carries a Faustian interchange of
//! edges iff the trees at `p` and `q` differ.
//!
//! For pruning, each grid edge reports its candidate interchanges: the pairs `(b, c)`, `b` leaving
//! the tree and `c` entering, for which both `T_p - b + c` and `T_q - c + b` are trees (a symmetric
//! exchange). Each comes with four numbers, the meditations (see [Interchange]):
//!
//! - the post-meditations, the lifetime of the cycle born at `c` at `p` and at `b` at `q`. They
//!   come from union-find on the dual graph (the triangles) in reverse filter order, which needs a
//!   2-manifold, possibly with boundary.
//! - the pre-meditations, the lifetime of the component that `b` kills at `p` and that `c` kills
//!   at `q`. They come from the elder rule in Kruskal's algorithm.
//!
//! [pruning] decides which candidate interchanges count, and so which grid edges are walls.

pub mod pruning;

use crate::{
    complex::{Complex, Pos},
    compute_permutations,
    sneaky_matrix::CI,
    Swap,
};

/// The complex, with the one or two triangles of every edge.
pub struct SpanningTrees<'a> {
    complex: &'a Complex,
    /// The two adjacent triangles for an edge. The marker `#triangles` (e.g. 10, if the number of
    /// triangles in the complex is 10) means the outside of a boundary edge.
    edge_to_triangles: Vec<[usize; 2]>,
}

/// What the wall test needs at one point.
pub struct SpanningTreeResult {
    /// Whether each edge is in the spanning tree (gives death).
    is_in_spanning_tree: Vec<bool>,
    /// For each tree (death-giving) edge, the lifetime of the component that it kills, in squared
    /// distances: `f(edge) - f(a)`, where `a` is the vertex that gave birth to that component.
    /// NaN for the other edges.
    pre_meditation: Vec<f64>,
    /// For each non-tree (birth-giving) edge, the lifetime of its cycle in squared distances, as
    /// [crate::Reduction::persistence] gives it (infinite for an essential cycle): `f(d) - f(edge)`,
    /// where `d` is the triangle that kills the cycle. Infinite also for the tree edges.
    post_meditation: Vec<f64>,
    /// For every vertex, the time at which the depth-first search of the tree entered it and
    /// the time at which it left it; see [Self::is_in_subtree]. The tree is a forest if the
    /// complex is not connected.
    entry_time: Vec<u32>,
    exit_time: Vec<u32>,
    /// For every vertex, the tree edge to its parent ([NO_PARENT] at a root).
    edge_to_parent: Vec<usize>,
}

impl SpanningTreeResult {
    /// Whether `vertex` is in the subtree of the spanning tree below `top`: `vertex` is `top`
    /// itself or a descendant of it.
    ///
    /// The depth-first search enters a subtree at its top vertex and leaves that vertex only after
    /// everything below it, so the subtree is the set of vertices entered between those two times.
    ///
    /// This is a O(1) operation.
    fn is_in_subtree(&self, top: usize, vertex: usize) -> bool {
        self.entry_time[top] <= self.entry_time[vertex]
            && self.entry_time[vertex] < self.exit_time[top]
    }
}

/// `entry_time` of a vertex that the depth-first search has not reached yet.
const NOT_VISITED: u32 = u32::MAX;
/// `edge_to_parent` of the root of a tree.
const NO_PARENT: usize = usize::MAX;

/// Disjoint sets over `0..n`. Every set has one root, which stands for the set.
struct UnionFind {
    parent: Vec<usize>,
}

impl UnionFind {
    /// `n` sets of one element each.
    fn new(n: usize) -> Self {
        Self {
            parent: (0..n).collect(),
        }
    }

    /// The root of the set that contains `a`.
    fn find(&mut self, mut a: usize) -> usize {
        while self.parent[a] != a {
            self.parent[a] = self.parent[self.parent[a]];
            a = self.parent[a];
        }
        a
    }

    /// Joins the sets of `a` and `b` by the elder rule: the root with the larger `age` stays the
    /// root of the joined set. Returns the root that lost, or `None` if `a` and `b` were already
    /// in the same set.
    fn union_elder<A: PartialOrd>(
        &mut self,
        a: usize,
        b: usize,
        age: impl Fn(usize) -> A,
    ) -> Option<usize> {
        let a = self.find(a);
        let b = self.find(b);
        if a == b {
            return None;
        }
        let (young, old) = if age(b) < age(a) { (b, a) } else { (a, b) };
        self.parent[young] = old;
        Some(young)
    }
}

impl<'a> SpanningTrees<'a> {
    /// Fails unless every edge is in one or two triangles.
    pub fn new(complex: &'a Complex) -> Result<Self, String> {
        let triangles = &complex.simplices_per_dim[2];
        let outer_face_marker = triangles.len(); // Now even boundary edges have two adjacent faces.
        let num_edges = complex.simplices_per_dim[1].len();

        let mut edge_to_triangles = vec![Vec::new(); num_edges];
        for (t, s) in triangles.iter().enumerate() {
            for &e in &s.boundary {
                edge_to_triangles[e as usize].push(t);
            }
        }

        let edge_tris = edge_to_triangles
            .iter()
            .enumerate()
            .map(|(e, ts)| match ts[..] {
                // Boundary edges gets the outer_face_marker as its other adjacent.
                [a] => Ok([a, outer_face_marker]),
                [a, b] => Ok([a, b]),
                _ => Err(format!(
                    "edge {e} is in {} triangles; the spanning-tree test needs a 2-manifold",
                    ts.len()
                )),
            })
            .collect::<Result<_, _>>()?;

        Ok(Self {
            complex,
            edge_to_triangles: edge_tris,
        })
    }

    /// Get the two indices of the vertex ends of an edge simplex.
    fn ends(&self, e: usize) -> [usize; 2] {
        let b = &self.complex.simplices_per_dim[1][e].boundary;
        [b[0] as usize, b[1] as usize]
    }

    /// The spanning tree, the lifetimes and the tree's DFS times at the point `x`.
    pub fn at(&self, x: Pos) -> SpanningTreeResult {
        let (vert_dist, edge_dist, tria_dist) = self.complex.distances_to(x);
        let (v_perm, e_perm, t_perm) = compute_permutations(self.complex, x);
        let (n_vert, n_edge, n_tria) = (vert_dist.len(), edge_dist.len(), tria_dist.len());
        let edges_in_order = (0..n_edge as CI).map(|k| e_perm.map(k) as usize);

        // Kruskal: an edge is in the tree iff it joins two components. It then gives death.
        //
        // The root of a component is its earliest vertex in the filter, the one that gave birth
        // to it. When an edge joins two components, the one whose root comes later dies (the
        // elder rule), and the pre-meditation of the edge is the lifetime of that component.
        // `union_elder` keeps the root with the larger age, so the age of a vertex is its filter
        // position, reversed.
        let age = |v: usize| std::cmp::Reverse(v_perm.inv(v as CI));
        let mut components = UnionFind::new(n_vert);
        let mut is_in_spanning_tree = vec![false; n_edge];
        let mut pre_meditation = vec![f64::NAN; n_edge];
        for e in edges_in_order.clone() {
            let [u, v] = self.ends(e);
            if let Some(killed) = components.union_elder(u, v, age) {
                is_in_spanning_tree[e] = true;
                pre_meditation[e] = edge_dist[e] - vert_dist[killed];
            }
        }

        // Union-find on the dual graph, edges in reverse filter order. The sets are the patches
        // of uncovered triangles (plus the outside, index `n_tria`). The root of a patch is its
        // latest triangle in the filter; the outside counts as later than every triangle. When
        // an edge joins two patches, the patch whose root comes earlier was filled first, and
        // that root is the triangle that kills the cycle born at the edge.
        let filter_position = |t: usize| {
            if t == n_tria {
                CI::MAX
            } else {
                t_perm.inv(t as CI)
            }
        };
        let mut patches = UnionFind::new(n_tria + 1);
        let mut post_meditation = vec![f64::INFINITY; n_edge];
        for e in edges_in_order.rev() {
            let [s, t] = self.edge_to_triangles[e];
            if let Some(killer) = patches.union_elder(s, t, filter_position) {
                post_meditation[e] = tria_dist[killer] - edge_dist[e];
            }
        }

        // Root the spanning tree and number its vertices by a depth-first search, so that
        // `exchangeable` can test in constant time whether a vertex is below a tree edge.
        //
        // Every vertex gets an entry time (when the search first reaches it) and an exit time
        // (when the search has finished everything below it); see
        // `SpanningTreeResult::is_in_subtree`.

        // The tree as adjacency lists: for each vertex, its `(neighbour, edge)` pairs.
        let mut tree_neighbours = vec![Vec::new(); n_vert];
        for edge in (0..n_edge).filter(|&e| is_in_spanning_tree[e]) {
            let [u, v] = self.ends(edge);
            tree_neighbours[u].push((v, edge));
            tree_neighbours[v].push((u, edge));
        }

        let mut entry_time = vec![NOT_VISITED; n_vert];
        let mut exit_time = vec![0; n_vert];
        // `edge_to_parent[v] == e` if `e` is the edge going from `u` down to `v` in the tree.
        let mut edge_to_parent = vec![NO_PARENT; n_vert];
        let mut clock = 0u32;

        // Ensure all vertices are visited; the tree might not be connected.
        for root in 0..n_vert {
            if entry_time[root] != NOT_VISITED {
                continue;
            }
            entry_time[root] = clock;
            clock += 1;

            // Stack-based DFS. `path` holds the vertices from the root down to the current vertex,
            // each with the index of its next neighbour to look at. Since the vertex degree of the
            // tree is arbitrary, the index goes up until we've visited all neighbors.
            let mut path = vec![(root, 0)];
            while let Some(current) = path.last_mut() {
                let (vertex, neighbour_index) = *current;
                current.1 += 1; // We've visited this one, mark it and continue.

                let Some(&(child, edge)) = tree_neighbours[vertex].get(neighbour_index) else {
                    // All neighbours are done: leave `vertex`.
                    exit_time[vertex] = clock;
                    path.pop();
                    continue;
                };

                if edge == edge_to_parent[vertex] {
                    // This 'neighbor' is actually our parent in the tree. Ignore this. When we've
                    // visited all neighbors, we'll go back up to our parent through the None path.
                } else {
                    entry_time[child] = clock;
                    clock += 1;
                    edge_to_parent[child] = edge;
                    path.push((child, 0));
                }
            }
        }

        SpanningTreeResult {
            is_in_spanning_tree,
            pre_meditation,
            post_meditation,
            entry_time,
            exit_time,
            edge_to_parent,
        }
    }

    /// The lower end of `tree_edge` in the rooted spanning tree at `p`: the end that is farther
    /// from the root. It is the vertex that has `tree_edge` as the edge to its parent, and the
    /// subtree below it is what the tree loses if `tree_edge` is removed.
    ///
    /// `tree_edge` must be in the spanning tree at `p`.
    fn lower_end(&self, p: &SpanningTreeResult, tree_edge: usize) -> usize {
        debug_assert!(p.is_in_spanning_tree[tree_edge]);
        let [a, b] = self.ends(tree_edge);
        if p.edge_to_parent[a] == tree_edge {
            a
        } else {
            b
        }
    }

    /// Whether `T_p - e + f` is a tree, for a tree edge `e` of `p`.
    ///
    /// Removing `e` cuts the tree into the subtree below `e` and the rest. Adding `f` joins the
    /// two parts again iff exactly one end of `f` is in that subtree. This is the same as: `e` is
    /// on the tree path between the ends of `f`.
    fn exchangeable(&self, p: &SpanningTreeResult, e: usize, f: usize) -> bool {
        let lower_end = self.lower_end(p, e);
        let [u, v] = self.ends(f);
        p.is_in_subtree(lower_end, u) != p.is_in_subtree(lower_end, v)
    }

    /// The candidate dim-1 interchanges along the grid edge from `p` to `q`, before any pruning.
    /// Empty iff the trees agree, that is, iff the grid edge is not a wall of the unpruned axis.
    pub fn interchanges(&self, p: &SpanningTreeResult, q: &SpanningTreeResult) -> Vec<Interchange> {
        // The edges on which the two trees differ: `leaving` are in the tree at `p` but not at
        // `q`, and `entering` are in the tree at `q` but not at `p`.
        let mut leaving = Vec::new();
        let mut entering = Vec::new();
        let in_p_and_q = p.is_in_spanning_tree.iter().zip(&q.is_in_spanning_tree);
        for (edge, in_tree) in in_p_and_q.enumerate() {
            match in_tree {
                (true, false) => leaving.push(edge),
                (false, true) => entering.push(edge),
                _ => {}
            }
        }

        let mut interchanges = Vec::new();
        for &b in &leaving {
            for &c in &entering {
                if self.exchangeable(p, b, c) && self.exchangeable(q, c, b) {
                    interchanges.push(Interchange {
                        b,
                        c,
                        pre_p: p.pre_meditation[b],
                        pre_q: q.pre_meditation[c],
                        post_p: p.post_meditation[c],
                        post_q: q.post_meditation[b],
                    });
                }
            }
        }
        interchanges
    }

    /// [Self::interchanges] in the format of [crate::Mars::run_slim]:
    /// `(Swap { i: c, j: b }, lifetime of c at p, lifetime of b at q)`.
    pub fn swaps(&self, p: &SpanningTreeResult, q: &SpanningTreeResult) -> Vec<(Swap, f64, f64)> {
        let interchanges = self.interchanges(p, q);
        interchanges.iter().map(Interchange::to_slim).collect()
    }
}

/// A candidate Faustian interchange of two edges of the complex along a grid edge from `p` to `q`.
///
/// `b` gives death at `p` and birth at `q`; `c` gives birth at `p` and death at `q`. The four
/// meditations say how long-lived the features are that the two edges are paired with, in squared
/// distances (the units of the filter `f_x = |. - x|^2`):
///
/// | | at `p` | at `q` |
/// | --- | --- | --- |
/// | pre: lifetime of the component that the edge kills | `pre_p = f_p(b) - f_p(bth b)` | `pre_q = f_q(c) - f_q(bth c)` |
/// | post: lifetime of the cycle born at the edge | `post_p = f_p(dth c) - f_p(c)` | `post_q = f_q(dth b) - f_q(b)` |
///
/// The pre-meditations are finite. A post-meditation is infinite if the cycle is never filled.
#[derive(Clone, Debug, PartialEq)]
pub struct Interchange {
    /// The edge of the complex that leaves the spanning tree.
    pub b: usize,
    /// The edge of the complex that enters the spanning tree.
    pub c: usize,
    pub pre_p: f64,
    pub pre_q: f64,
    pub post_p: f64,
    pub post_q: f64,
}

impl Interchange {
    /// The record of a `--slim` state file. It has no room for the pre-meditations.
    pub fn to_slim(&self) -> (Swap, f64, f64) {
        let swap = Swap {
            dim: 1,
            i: self.c as CI,
            j: self.b as CI,
        };
        (swap, self.post_p, self.post_q)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        grid::VineyardsGridMesh,
        reduce_from_scratch,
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
                    points[a].post_meditation[s.i as usize],
                    points[b].post_meditation[s.j as usize],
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

    /// The pre-meditation of every tree edge equals the lifetime that the matrix reduction gives
    /// to the vertex that the edge kills.
    #[test]
    fn pre_meditations_match_reduction_on_cube() {
        let complex = test_complex_cube();
        let st = SpanningTrees::new(&complex).unwrap();
        for x in [Pos([0.0137, -0.0129, 0.0071]), Pos([0.41, 0.23, -0.37])] {
            let point = st.at(x);
            let reduction = reduce_from_scratch(&complex, x, false);
            let mut checked = 0;
            // One bar for every vertex but the first in the filter, whose component never dies.
            for pair in reduction.barcode(&complex, 0) {
                let killer = pair.death.expect("every other component dies").1 as usize;
                assert!(point.is_in_spanning_tree[killer]);
                assert_eq!(point.pre_meditation[killer], pair.lifetime());
                checked += 1;
            }
            let tree_edges = point.is_in_spanning_tree.iter().filter(|&&t| t).count();
            assert_eq!(checked, tree_edges);
        }
    }
}
