//! `mars-trees`: the mid-sphere axis (dimension 1) with the spanning-tree method, in one step.
//!
//! Reads a complex and a grid, like `mars-cli run`, finds the walls, prunes them, and writes the
//! axis as an `.obj`. There is no state file between the steps and no separate `prune` command:
//! to try other pruning parameters, run again. The run is fast enough for that.
//!
//! The pruning rules are documented in [mars_core::spanning_tree::pruning].

use anyhow::{anyhow, Context, Result};
use clap::Parser;
use mars_cli::load_grid;
use mars_core::{
    complex::Complex,
    grid::{write_face, Index},
    spanning_tree::{
        pruning::{PruneStats, Pruning, Rule},
        SpanningTrees,
    },
    Grid, Mars, Swap,
};
use rayon::prelude::*;
use std::{
    io::{BufWriter, Write},
    path::PathBuf,
    time::Instant,
};
use tracing::{info, warn, Level};
use tracing_subscriber::FmtSubscriber;

#[derive(Parser, Debug)]
#[command(
    version,
    about = "Compute the mid-sphere axis (dimension 1) with the spanning-tree method, pruned, in one step.",
    long_about = "Compute the mid-sphere axis (dimension 1) with the spanning-tree method, pruned, in one step.

A grid edge is a wall of the unpruned axis iff the spanning trees at its two ends differ. Each \
such grid edge has a list of candidate interchanges: pairs of edges of the complex, (b, c), where \
b leaves the tree and c enters it. Pruning tests every candidate on its own, and the grid edge is \
a wall of the output iff at least one candidate passes all the rules:

  1. face         removed if b and c share a vertex            (--no-face)
  2. euclidean    removed if the midpoints of b and c are at
                  most D apart                                 (--euclidean D)
  3. post         removed if the cycles born at the two edges
                  live shorter than EPS at both ends           (--persistence EPS)
  4. pre          removed if the components killed by the two
                  edges lived shorter than EPS at both ends    (--pre-persistence EPS)

D is a distance. EPS is a difference of squared distances, because the filter is the squared \
distance to the grid point. A threshold of 0 switches its rule off.

Compared with `mars-cli prune`: D is not squared here (use the square root of the old value), \
rule 4 is new (use --pre-persistence 0 for the old behaviour), and there is no coface rule \
(for edges it removes nothing that the face rule does not remove).

The complex must be a 2-manifold, possibly with boundary."
)]
struct Args {
    #[arg(
        value_name = "complex.obj",
        help = "Path to the .obj file for the input complex."
    )]
    obj_path: PathBuf,

    #[arg(
        short,
        long,
        help = "Path to the .obj file for a grid mesh, optionally with its dual as a second object.",
        value_name = "mesh.obj"
    )]
    mesh_path: PathBuf,

    #[arg(
        short = 'd',
        long,
        help = "Path to an .obj file with the dual (Voronoi) faces of the grid, if they are not in the grid file.",
        value_name = "dual.obj"
    )]
    dual_path: Option<PathBuf>,

    #[arg(
        short,
        long,
        help = "Number of threads to run in parallel. Default: all cores."
    )]
    threads: Option<usize>,

    #[arg(
        short,
        long,
        help = "Path to the output .obj with the walls of the axis, as object `ma-dim-1`. Default: stdout.",
        value_name = "axis.obj"
    )]
    output_path: Option<PathBuf>,

    #[arg(
        long,
        help = "Also write the kept candidates as a --slim state file, readable by `mars-cli obj --slim`. Dimensions 0 and 2 are empty, and the pre-meditations are not stored.",
        value_name = "STATE"
    )]
    state: Option<PathBuf>,

    #[arg(
        long,
        help = "Rule 1 off: keep candidates whose two edges share a vertex."
    )]
    no_face: bool,

    #[arg(
        long,
        value_name = "D",
        default_value_t = Pruning::default().euclidean,
        help = "Rule 2: remove candidates whose edge midpoints are at most D apart (a distance, not squared). 0 = off."
    )]
    euclidean: f64,

    #[arg(
        long,
        value_name = "EPS",
        default_value_t = Pruning::default().post_meditation,
        help = "Rule 3: remove candidates whose post-meditations are both below EPS (a difference of squared distances). 0 = off."
    )]
    persistence: f64,

    #[arg(
        long,
        value_name = "EPS",
        help = "Rule 4: remove candidates whose pre-meditations are both below EPS. 0 = off. Default: the value of --persistence."
    )]
    pre_persistence: Option<f64>,

    #[arg(
        long,
        help = "No pruning at all: write the unpruned axis. Overrides the other pruning options."
    )]
    no_prune: bool,
}

impl Args {
    fn pruning(&self) -> Pruning {
        if self.no_prune {
            return Pruning::none();
        }
        Pruning {
            face: !self.no_face,
            euclidean: self.euclidean,
            post_meditation: self.persistence,
            pre_meditation: self.pre_persistence.unwrap_or(self.persistence),
        }
    }
}

/// `part` as a percentage of `whole`, for the log.
fn percent(part: usize, whole: usize) -> f64 {
    if whole == 0 {
        0.0
    } else {
        100.0 * part as f64 / whole as f64
    }
}

fn log_stats(pruning: &Pruning, stats: &PruneStats) {
    let n = stats.candidates;
    info!("pruning: {n} candidate interchanges");
    let rules = [
        (Rule::Face, format!("on = {}", pruning.face)),
        (Rule::Euclidean, format!("D = {}", pruning.euclidean)),
        (
            Rule::PostMeditation,
            format!("EPS = {}", pruning.post_meditation),
        ),
        (
            Rule::PreMeditation,
            format!("EPS = {}", pruning.pre_meditation),
        ),
    ];
    for (k, (rule, setting)) in rules.iter().enumerate() {
        let removed = stats.removed_by(*rule);
        info!(
            "  rule {} {:<15} {:<12} removed {:>9} ({:5.1}%)",
            k + 1,
            format!("{rule:?}"),
            setting,
            removed,
            percent(removed, n)
        );
    }
    info!(
        "  kept {:>9} ({:5.1}%). A candidate counts for the first rule that removes it.",
        stats.kept,
        percent(stats.kept, n)
    );
    info!(
        "walls: {} of {} grid edges before pruning, {} after",
        stats.unpruned_walls, stats.grid_edges, stats.walls
    );
}

fn main() -> Result<()> {
    let subscriber = FmtSubscriber::builder()
        .with_max_level(Level::DEBUG)
        .with_writer(std::io::stderr)
        .finish();
    tracing::subscriber::set_global_default(subscriber)
        .expect("set global default subscriber failed");

    let args = Args::parse();
    let pruning = args.pruning();
    if let Some(threads) = args.threads {
        rayon::ThreadPoolBuilder::new()
            .num_threads(threads)
            .build_global()
            .context("set the number of threads")?;
    }

    let complex = Complex::read_from_obj_path(&args.obj_path)
        .map_err(|e| anyhow!(e))
        .context("failed to read complex")?;
    let (grid, _report) = load_grid(&args.mesh_path, args.dual_path.as_deref())?;
    let trees = SpanningTrees::new(&complex).map_err(|e| anyhow!(e))?;

    // Step 1, per grid point: the spanning tree and the meditations of every edge.
    let start = Instant::now();
    let points: Vec<_> = grid.points.par_iter().map(|&x| trees.at(x)).collect();
    info!(
        "spanning trees at {} grid points in {:.3?}",
        points.len(),
        start.elapsed()
    );

    // Step 2, per grid edge: the candidate interchanges, pruned at once. Only the kept ones
    // leave the closure.
    let step = Instant::now();
    let edges: Vec<_> = grid.edges().collect();
    let (walls, stats) = edges
        .par_iter()
        .map(|&(a, b)| {
            let candidates = trees.interchanges(&points[a], &points[b]);
            let (kept, stats) = pruning.prune(&trees, candidates);
            let wall = (!kept.is_empty()).then_some((a, b, kept));
            (wall.into_iter().collect::<Vec<_>>(), stats)
        })
        .reduce(
            || (Vec::new(), PruneStats::default()),
            |(mut walls, stats), (more, more_stats)| {
                walls.extend(more);
                (walls, stats + more_stats)
            },
        );
    info!(
        "walls and pruning on {} grid edges in {:.3?}",
        edges.len(),
        step.elapsed()
    );
    log_stats(&pruning, &stats);

    // Step 3: one dual face per wall.
    let mut out: BufWriter<Box<dyn Write>> = BufWriter::new(match &args.output_path {
        Some(path) => Box::new(std::fs::File::create(path).context("create output file")?),
        None => Box::new(std::io::stdout()),
    });
    writeln!(out, "o ma-dim-1")?;
    let (mut vertex_count, mut skipped) = (0, 0);
    for &(a, b, _) in &walls {
        let face = grid.dual_face_points(Index::fake(a as isize), Index::fake(b as isize));
        if !write_face(&mut out, &face, &mut vertex_count)? {
            skipped += 1;
        }
    }
    out.flush()?;
    drop(out);
    if skipped > 0 {
        warn!("{skipped} walls had no dual face and were not written");
    }
    match &args.output_path {
        Some(path) => info!("Wrote the axis to {}", path.display()),
        None => info!("Wrote the axis to stdout"),
    }

    if let Some(path) = &args.state {
        type Slim = Vec<(Index, Index, Vec<(Swap, f64, f64)>)>;
        let dim1: Slim = walls
            .iter()
            .map(|(a, b, kept)| {
                let swaps = kept.iter().map(|x| x.to_slim()).collect();
                (Index::fake(*a as isize), Index::fake(*b as isize), swaps)
            })
            .collect();
        let mars = Mars {
            complex: Some(complex),
            grid: Some(Grid::Mesh(grid)),
        };
        let state: ([Slim; 3], Mars) = ([Vec::new(), dim1, Vec::new()], mars);
        std::fs::write(path, rmp_serde::to_vec(&state)?).context("write state file")?;
        info!("Wrote the state to {}", path.display());
    }

    info!("done in {:.3?}", start.elapsed());
    Ok(())
}
