//! Code shared by the binaries of this crate: `mars-cli` (`main.rs`) and `mars-trees`
//! (`bin/mars-trees.rs`).

use anyhow::{anyhow, bail, Context, Result};
use mars_core::grid::{GridReport, VineyardsGridMesh};
use std::path::Path;
use tracing::{debug, error, warn};

/// Read the grid mesh, and its dual from the same file or from `dual_path`, and check the report.
pub fn load_grid(
    mesh_path: &Path,
    dual_path: Option<&Path>,
) -> Result<(VineyardsGridMesh, GridReport)> {
    let obj_string = std::fs::read_to_string(mesh_path)
        .with_context(|| format!("failed to read grid path: {:?}", mesh_path))?;
    let (mut grid, mut report) = VineyardsGridMesh::read_from_obj_string_with_report(&obj_string)
        .map_err(|e| anyhow!(e))
        .context("failed to read grid")?;

    if let Some(dual_path) = dual_path {
        let dual_string = std::fs::read_to_string(dual_path)
            .with_context(|| format!("failed to read dual path: {:?}", dual_path))?;
        report = grid
            .merge_dual_from_obj_string(&dual_string)
            .map_err(|e| anyhow!(e))
            .context("failed to read dual")?;
    }

    for line in report.to_string().lines() {
        debug!("{}", line);
    }
    if report.has_dual() && report.faces_matched == 0 {
        bail!(
            "none of the {} dual faces could be linked to a grid edge; are the grid and its dual in the same coordinate system?",
            report.faces_total
        );
    }
    if report.has_dual() && report.faces_matched < report.faces_total / 2 {
        error!(
            "only {} of {} dual faces could be linked to a grid edge. Culled grids legitimately \
             have many outer walls, but this also happens when the dual was exported with other \
             axes than the grid, belongs to another lattice, or when objects were hidden during \
             export. Check with `mars-cli grid-check` before spending time on a run.",
            report.faces_matched, report.faces_total
        );
    }
    if report.edges_without_face > 0 {
        let msg = format!(
            "{} of {} grid edges have no dual face; swaps found along them will not appear in the output",
            report.edges_without_face, report.edges
        );
        if report.edges_without_face > report.edges / 2 {
            error!("{}. Is the dual the Voronoi tessellation of this lattice?", msg);
        } else {
            warn!("{}", msg);
        }
    }
    Ok((grid, report))
}
