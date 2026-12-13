//! Pruning for the spanning-tree method: which candidate interchanges count.
//!
//! # Why pruning is needed
//!
//! A grid edge `pq` is a wall of the *unpruned* mid-sphere axis iff the spanning trees at `p` and
//! `q` differ. On a triangulated surface this happens almost everywhere: the trees change
//! whenever two nearby edges of the mesh change their order in the filter, and most of these
//! changes say something about the triangulation, not about the shape. On the squished cylinder
//! of `examples/`, 7,092 grid edges are unpruned walls and 136 of them remain after pruning.
//!
//! # What is pruned
//!
//! Pruning does not look at walls. It looks at the *candidate interchanges* of one grid edge
//! ([Interchange], from [SpanningTrees::interchanges]). Each candidate is a pair of edges of the
//! complex: `b`, which leaves the tree between `p` and `q`, and `c`, which enters it. Every rule
//! below is a test on one candidate. The grid edge is a wall of the pruned axis iff at least one
//! of its candidates passes all rules that are switched on.
//!
//! No rule looks at other candidates, at other grid edges, or at the grid at all. This is why
//! pruning can run inside the pipeline, grid edge by grid edge, and needs no stored state.
//!
//! # The rules
//!
//! The rules are tested in the order below. A candidate is *removed* by the first rule that it
//! fails, and *kept* if it fails none. The order does not change which candidates are kept; it
//! only decides which rule is named in the statistics ([PruneStats]).
//!
//! ## 1. Face: `b` and `c` share a vertex
//!
//! Removed if the two edges have a common vertex. Two edges at one vertex `v` are at nearly the
//! same distance from every point that is far from `v`, so their order changes easily, and the
//! interchange is an effect of the mesh. Switch: [Pruning::face].
//!
//! ## 2. Euclidean: `b` and `c` are close together
//!
//! Removed if the distance between the midpoints of the two edges is at most
//! [Pruning::euclidean]. The idea is the same as for the face rule, with a radius in place of
//! "next to each other": a real point of the mid-sphere axis has a sphere that touches the shape
//! at two points that are far apart.
//!
//! The threshold is a distance, in the units of the input. A good first value is a few edge
//! lengths of the mesh. `0` switches the rule off.
//!
//! *This is not the number that `mars-cli prune` takes.* That command compares its
//! `euclidean_distance` with the squared distance. A value `t` there is `sqrt(t)` here.
//!
//! ## 3. Post-meditation: the cycles are short-lived
//!
//! Removed if `max(post_p, post_q) <` [Pruning::post_meditation].
//!
//! At `p`, the edge `c` gives birth to a cycle, and `post_p` is the lifetime of that cycle: the
//! filter value of the triangle that fills it, minus the filter value of `c`. At `q`, the edge
//! `b` plays this role, with lifetime `post_q`. If both lifetimes are small, then on both sides of
//! the wall the cycle is filled again almost as soon as it appears. It is not a feature of the
//! shape.
//!
//! ## 4. Pre-meditation: the components are short-lived
//!
//! Removed if `max(pre_p, pre_q) <` [Pruning::pre_meditation].
//!
//! This is the mirror image of rule 3. At `p`, the edge `b` gives death: it joins two components
//! of the part of the complex that is already in the filter, and `pre_p` is the lifetime of the
//! younger of the two (the filter value of `b`, minus the filter value of the vertex that started
//! that component). At `q`, the edge `c` plays this role, with lifetime `pre_q`. If both are
//! small, the component that the interchange is about has only just appeared on both sides.
//!
//! ## Units of rules 3 and 4
//!
//! The filter is the *squared* distance to the grid point, so the meditations are differences of
//! squared distances, and so are the two thresholds. A threshold `eps` therefore does not mean
//! the same at all grid points: at distance `r` from the shape, a difference `eps` of squared
//! distances is a difference of about `eps / (2 r)` of distances. `0` switches a rule off, since
//! no meditation is negative.
//!
//! ## Why the maximum
//!
//! Rules 3 and 4 remove a candidate only if the feature is short-lived at *both* ends of the grid
//! edge. One long-lived side is enough to keep it. Together the two rules read:
//!
//! ```text
//! keep  iff  max(pre_p, pre_q) >= pre threshold  and  max(post_p, post_q) >= post threshold
//! ```
//!
//! # Differences from `mars-cli prune`
//!
//! - **Pre-meditations** (rule 4) are new. `mars-cli prune` has rule 3 only, because the slim
//!   state file stores two numbers per candidate. Set [Pruning::pre_meditation] to `0` to get the
//!   old rule.
//! - **Euclidean distance** is unsquared here; see rule 2.
//! - **No coface rule.** `mars-cli prune` can also remove a pair that lies on a common triangle.
//!   For edges this adds nothing to the face rule: two edges of one triangle always share a
//!   vertex. (The coface rule matters for dimension 0, which this method does not compute.)
//!
//! With the same settings (pre-meditation `0`, Euclidean threshold `sqrt(t)`), the two give the
//! same walls; `mars-trees` was checked against `mars-cli run --trees` followed by
//! `mars-cli prune --slim` on the cylinder example.
//!
//! # A caution about the candidates
//!
//! The unpruned walls of the spanning-tree method are exactly the unpruned walls of vineyards.
//! The candidates are not: vineyards report the pairs that bubble sort happens to transpose, the
//! trees report every symmetric exchange. Both are valid choices of "which `b` goes with which
//! `c`", and on the shapes tried so far they give the same pruned walls, but there is no proof
//! that they always do.

use super::{Interchange, SpanningTrees};

/// The parameters of the pruning rules. See the [module documentation](self) for what the rules
/// mean and why they are there.
#[derive(Clone, Debug, PartialEq)]
pub struct Pruning {
    /// Rule 1: remove a candidate if its two edges share a vertex.
    pub face: bool,
    /// Rule 2: remove a candidate if the midpoints of its two edges are at most this far apart
    /// (a distance, not squared). `0` switches the rule off.
    pub euclidean: f64,
    /// Rule 3: remove a candidate if both post-meditations are below this (a difference of
    /// squared distances). `0` switches the rule off.
    pub post_meditation: f64,
    /// Rule 4: remove a candidate if both pre-meditations are below this (a difference of
    /// squared distances). `0` switches the rule off.
    pub pre_meditation: f64,
}

impl Default for Pruning {
    /// The dim-1 defaults of `mars-cli print-prune`, with the Euclidean threshold converted to an
    /// unsquared distance and the persistence threshold used for both meditations.
    fn default() -> Self {
        Self {
            face: true,
            euclidean: 0.1,
            post_meditation: 0.01,
            pre_meditation: 0.01,
        }
    }
}

/// A pruning rule, numbered as in the [module documentation](self).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Rule {
    Face,
    Euclidean,
    PostMeditation,
    PreMeditation,
}

impl Rule {
    pub const ALL: [Rule; 4] = [
        Rule::Face,
        Rule::Euclidean,
        Rule::PostMeditation,
        Rule::PreMeditation,
    ];
}

impl Pruning {
    /// No pruning: every candidate is kept, and the walls are those of the unpruned axis.
    pub fn none() -> Self {
        Self {
            face: false,
            euclidean: 0.0,
            post_meditation: 0.0,
            pre_meditation: 0.0,
        }
    }

    /// The first rule that removes the candidate `x`, or `None` if it is kept.
    pub fn removed_by(&self, trees: &SpanningTrees, x: &Interchange) -> Option<Rule> {
        if self.face {
            let [b0, b1] = trees.ends(x.b);
            let [c0, c1] = trees.ends(x.c);
            if b0 == c0 || b0 == c1 || b1 == c0 || b1 == c1 {
                return Some(Rule::Face);
            }
        }

        // The cheap comparison with 0 first, so that a rule that is off costs nothing.
        if self.euclidean > 0.0 {
            let edges = &trees.complex.simplices_per_dim[1];
            let mid_b = edges[x.b].center_point(trees.complex);
            let mid_c = edges[x.c].center_point(trees.complex);
            if mid_b.dist(&mid_c) <= self.euclidean {
                return Some(Rule::Euclidean);
            }
        }

        if x.post_p.max(x.post_q) < self.post_meditation {
            return Some(Rule::PostMeditation);
        }

        if x.pre_p.max(x.pre_q) < self.pre_meditation {
            return Some(Rule::PreMeditation);
        }

        None
    }

    /// The candidates of one grid edge that are kept, with the counts for that grid edge.
    /// The grid edge is a wall of the pruned axis iff the returned list is not empty.
    pub fn prune(
        &self,
        trees: &SpanningTrees,
        mut candidates: Vec<Interchange>,
    ) -> (Vec<Interchange>, PruneStats) {
        let mut stats = PruneStats {
            grid_edges: 1,
            unpruned_walls: !candidates.is_empty() as usize,
            candidates: candidates.len(),
            ..PruneStats::default()
        };
        candidates.retain(|x| match self.removed_by(trees, x) {
            Some(rule) => {
                stats.removed[rule as usize] += 1;
                false
            }
            None => true,
        });
        stats.kept = candidates.len();
        stats.walls = !candidates.is_empty() as usize;
        (candidates, stats)
    }
}

/// What pruning did, summed over grid edges. Add the counts of several grid edges with `+`.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct PruneStats {
    /// Grid edges looked at.
    pub grid_edges: usize,
    /// Grid edges with at least one candidate: the walls of the unpruned axis.
    pub unpruned_walls: usize,
    /// Grid edges with at least one kept candidate: the walls of the pruned axis.
    pub walls: usize,
    /// Candidate interchanges before pruning.
    pub candidates: usize,
    /// Candidates removed, by the first rule that removed them; indexed by `Rule as usize`.
    pub removed: [usize; 4],
    /// Candidates that passed every rule.
    pub kept: usize,
}

impl PruneStats {
    /// The number of candidates for which `rule` was the first rule that removed them.
    pub fn removed_by(&self, rule: Rule) -> usize {
        self.removed[rule as usize]
    }
}

impl std::ops::Add for PruneStats {
    type Output = Self;
    fn add(self, o: Self) -> Self {
        Self {
            grid_edges: self.grid_edges + o.grid_edges,
            unpruned_walls: self.unpruned_walls + o.unpruned_walls,
            walls: self.walls + o.walls,
            candidates: self.candidates + o.candidates,
            removed: std::array::from_fn(|k| self.removed[k] + o.removed[k]),
            kept: self.kept + o.kept,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        complex::Pos,
        grid::VineyardsGridMesh,
        test::{block_to_obj, lattice_block, test_complex_cube, Lattice, ObjOptions},
    };

    /// All candidates of a BCC grid around the cube.
    fn cube_candidates() -> Vec<Interchange> {
        let complex = test_complex_cube();
        let block = lattice_block(
            Lattice::Bcc,
            [4, 4, 4],
            0.4123,
            Pos([0.0137, -0.0129, 0.0071]),
        );
        let obj = block_to_obj(&block, &ObjOptions::default());
        let grid = VineyardsGridMesh::read_from_obj_string(&obj).unwrap();
        let trees = SpanningTrees::new(&complex).unwrap();
        let points: Vec<_> = grid.points.iter().map(|&x| trees.at(x)).collect();
        grid.edges()
            .flat_map(|(a, b)| trees.interchanges(&points[a], &points[b]))
            .collect()
    }

    #[test]
    fn no_pruning_keeps_everything() {
        let complex = test_complex_cube();
        let trees = SpanningTrees::new(&complex).unwrap();
        let candidates = cube_candidates();
        assert!(!candidates.is_empty());
        let (kept, stats) = Pruning::none().prune(&trees, candidates.clone());
        assert_eq!(kept, candidates);
        assert_eq!(stats.kept, stats.candidates);
        assert_eq!(stats.removed, [0; 4]);
    }

    /// Each rule alone removes exactly the candidates that its definition names, checked against
    /// a direct computation from the vertices of the complex.
    #[test]
    fn each_rule_alone_matches_its_definition() {
        let complex = test_complex_cube();
        let trees = SpanningTrees::new(&complex).unwrap();
        let candidates = cube_candidates();

        let vertices = |e: usize| {
            let boundary = &complex.simplices_per_dim[1][e].boundary;
            [boundary[0] as usize, boundary[1] as usize]
        };
        let coords = |v: usize| complex.simplices_per_dim[0][v].coords.unwrap();
        let midpoint = |e: usize| {
            let [u, v] = vertices(e);
            (coords(u) + coords(v)) / 2.0
        };

        let (dist, post, pre) = (0.9, 0.3, 0.3);
        let cases: [(Rule, Pruning, Box<dyn Fn(&Interchange) -> bool>); 4] = [
            (
                Rule::Face,
                Pruning {
                    face: true,
                    ..Pruning::none()
                },
                Box::new(|x| vertices(x.b).iter().any(|v| vertices(x.c).contains(v))),
            ),
            (
                Rule::Euclidean,
                Pruning {
                    euclidean: dist,
                    ..Pruning::none()
                },
                Box::new(|x| midpoint(x.b).dist2(&midpoint(x.c)).sqrt() <= dist),
            ),
            (
                Rule::PostMeditation,
                Pruning {
                    post_meditation: post,
                    ..Pruning::none()
                },
                Box::new(|x| x.post_p < post && x.post_q < post),
            ),
            (
                Rule::PreMeditation,
                Pruning {
                    pre_meditation: pre,
                    ..Pruning::none()
                },
                Box::new(|x| x.pre_p < pre && x.pre_q < pre),
            ),
        ];

        for (rule, pruning, should_remove) in &cases {
            let mut removed = 0;
            for x in &candidates {
                let expected = should_remove(x).then_some(*rule);
                assert_eq!(pruning.removed_by(&trees, x), expected, "{rule:?} on {x:?}");
                removed += expected.is_some() as usize;
            }
            // The thresholds are chosen so that every rule both removes and keeps something.
            assert!(
                0 < removed && removed < candidates.len(),
                "{rule:?}: {removed}"
            );
            let (_, stats) = pruning.prune(&trees, candidates.clone());
            assert_eq!(stats.removed_by(*rule), removed);
            assert_eq!(stats.kept, candidates.len() - removed);
        }
    }

    /// Pre-meditations are finite and not negative; post-meditations are not negative. So a
    /// threshold of 0 switches a meditation rule off.
    #[test]
    fn meditations_are_not_negative() {
        for x in cube_candidates() {
            assert!(x.pre_p >= 0.0 && x.pre_p.is_finite(), "{x:?}");
            assert!(x.pre_q >= 0.0 && x.pre_q.is_finite(), "{x:?}");
            assert!(x.post_p >= 0.0 && x.post_q >= 0.0, "{x:?}");
        }
    }
}
