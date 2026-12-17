# Metric Navigation Certification Gate

Status: **implemented as a fail-closed promotion gate; not yet satisfied by the Redwood room**.

This gate sits after the FARO point-cloud extractor and conservative grid builder:

`extract_metric_room_geometry.py` → `build_metric_navmesh.py` → `certify_metric_navigation.py` → PSP navigation asset.

The geometry and grid stages remain diagnostic. The new script is the only promotion step allowed to set `walkability_certified=true`. It never invents evidence and it does not change the source panorama.

## Required inputs

- `geometry`: output of the independent FARO point-cloud extractor, including source hashes, floor RMS, ceiling estimate, four structural wall planes and closed wall envelope.
- `navigation`: output of `build_metric_navmesh.py`, including the exact metric grid, measured-surface coverage and resolution sweep.
- `openings`: `panodrome.opening_validation/0.1`; each doorway must be independently measured and reviewed, with observed jambs/lintel, clear width ≥0.70 m, clear height ≥1.95 m, and a continuous floor path into the walk region.
- `clearance`: `panodrome.vertical_clearance/0.1`; must cover every exported walkable cell for an agent at least 1.85 m tall, with no unsafe or unknown cells.
- `browser`: `panodrome.collision_regression/0.1`; must test every exported cell against the exact navigation grid SHA-256, with zero wall crossings, obstacle penetrations, unknown-cell entries or out-of-bounds positions.

## Numeric gates

- FARO source, transform and trajectory hashes are required.
- Floor-plane RMS ≤2 cm; ceiling 2.2–6.0 m.
- At least four structural boundary wall planes; maximum wall tilt ≤1.5°; closed wall envelope.
- Floor-support and wall-envelope area delta ≤5%.
- Measured surface evidence ≥90%; unknown room cells ≤10%.
- Non-empty triangulated navigation candidate and resolution-sweep spread ≤25%.
- Doorway, vertical-clearance and browser evidence must all pass.

## Usage

```bash
python scripts/certify_metric_navigation.py \
  --geometry artifacts/redwood-metric/redwood_metric_geometry_report.json \
  --navigation artifacts/redwood-metric/redwood_navigation_candidate.json \
  --openings artifacts/redwood-metric/opening_validation.json \
  --clearance artifacts/redwood-metric/vertical_clearance.json \
  --browser artifacts/redwood-metric/collision_regression.json \
  --output artifacts/redwood-metric/redwood_navigation_certified.json
```

Add `--require-certified` in a release workflow to fail CI until every proof is present. Without it, the tool emits a machine-readable diagnostic report and exits successfully even when certification is blocked. This makes "not yet proven" a reproducible state, not a pipeline crash.

## Current Redwood status

The latest FARO extraction and 6 cm grid are useful metric candidates, not a walkability certificate. Doorway topology, full-height capsule clearance and browser collision tests against the Redwood grid are not yet supplied. Running the gate without those reports must remain diagnostic-only. Do not attach this grid to a free-walk PSP until those reports exist and pass.

## Safety boundary

This gate checks evidence contracts; it does not itself discover doors or measure hidden free space. Opening and clearance reports must come from measured scan evidence and reviewed extraction, not hand-written guesses or missing-point assumptions. A browser pass must be bound to the exact grid hash. Zero-Warp remains unchanged: the panorama is not displaced, reprojected or texture-painted by this pipeline.
