# Reviewed Navigation Evidence Compiler

Status: **implemented; requires scan annotation and human review; does not auto-detect doors or infer empty space**.

This stage compiles two independent evidence reports for
`certify_metric_navigation.py`:

- `opening_validation.json`: measured doorway dimensions, both jambs, lintel,
  floor continuity and connection to the candidate walk region.
- `vertical_clearance.json`: per-walkable-cell standing clearance, bound to
  the exact grid and aligned FARO cloud.

## Why this is review-gated

A point cloud's missing points do not prove free space. A doorway-shaped gap
may be an occlusion, and an unobserved ceiling volume may contain an obstacle.
Therefore this tool accepts explicit annotations only after a reviewer has
verified them against the scan. It never fills missing cells with assumed
clearance.

Each annotation file must contain:

- `review_status: "verified"`
- the exact `reviewer` value passed on the command line
- `aligned_point_cloud_sha256` copied from the geometry report
- doorway support from at least two scan frames
- for every walkable grid cell: at least three independent free-space rays,
  two supporting frames, observed floor endpoint, reviewed free volume and
  resolved occlusion.

The clearance compiler requires a complete record for every exported walkable
cell. Missing or unresolved cells remain unknown; measured clearance below the
agent height is marked unsafe.

## Annotation input example

Doorway notes:

```json
{
  "review_status": "verified",
  "reviewer": "reviewer-1",
  "aligned_point_cloud_sha256": "<exact aligned cloud SHA-256>",
  "openings": [{
    "id": "door-01",
    "clear_width_m": 0.82,
    "clear_height_m": 2.05,
    "left_jamb_observed": true,
    "right_jamb_observed": true,
    "lintel_observed": true,
    "floor_path_connected": true,
    "connects_to_walk_region": true,
    "reviewed_geometry": true,
    "supporting_frame_ids": ["frame-01", "frame-02"]
  }]
}
```

Clearance notes contain one `cells` entry for every integer in
`navigation.grid.walkable_cell_indices`. Each entry includes
`cell_index`, `verified_clear_height_m`, `supporting_frame_ids`,
`independent_free_space_rays`, `floor_endpoint_observed`,
`free_volume_reviewed` and `occlusion_resolved`.

## Run

```bash
python scripts/build_reviewed_navigation_evidence.py \
  --geometry artifacts/redwood-metric/redwood_metric_geometry_report.json \
  --navigation artifacts/redwood-metric/redwood_navigation_candidate.json \
  --opening-notes artifacts/redwood-metric/doorway_review_notes.json \
  --clearance-notes artifacts/redwood-metric/clearance_review_notes.json \
  --reviewer reviewer-1 \
  --output-dir artifacts/redwood-metric/reviewed-evidence
```

The output reports are then passed to the certification gate. A successful
compile means the annotations satisfy this evidence contract; it is not a
substitute for an actual scan review or the browser collision regression.

## Current limitation

The Redwood dataset has not yet been annotated with doorway and per-cell
visibility evidence. Consequently this compiler can be unit-tested, but it
cannot honestly emit a verified Redwood report until those observations are
made. Browser collision evidence is also still required for the exact grid.
Zero-Warp remains unchanged.
