# Redwood Vertical Capsule Clearance — First Measured Result

Status: **diagnostic only; not a walkability certificate**.

## Source and reproducibility

- Dataset: Redwood Indoor LiDAR-RGBD Bedroom (21,931 RGB frames and 21,931 registered depth frames).
- Independent geometry reference: FARO Focus 3D X330 HDR merged/resampled point cloud.
- Coordinate frame: FARO gravity-aligned metric room frame.
- FARO source SHA-256: `af4ebb4c54d134040ac83c8270547f61a7f69b99234bf02bb54846e711a42dbb`
- Transform SHA-256: `e8aef0279e7239caad3c006b7d39ee5c04b3ba34b11b466421696adc98d0785f`
- Trajectory SHA-256: `97ad1eb4e8bb31afc3a1dd60f5e696579e85ad0042158cb1e8ee60c1c60a6de6`
- Navigation grid SHA-256: `2d9d3846cca9d3e9b7b8c990cb4b8e5c4acea384dff15caea4a3a657d903190c`
- Sampling: frame stride 8, pixel stride 12, 0.12 m voxels.
- Agent: 1.85 m high, 0.30 m radius; tested vertical interval 0.12–1.85 m.

## Baseline result

| Metric | Result |
|---|---:|
| Sampled frames | 2,742 |
| Measured depth rays | 4,911,565 |
| Walkable candidate cells tested | 1,286 |
| Clear cells | 52 |
| Unsafe cells | 488 |
| Unknown cells | 746 |
| Clear-cell coverage | 4.04% |
| Observed-free voxels | 21,816 |
| Occupied voxels | 7,748 |
| Unknown voxels | 25,617 |

Unobserved voxels remain unknown. The low coverage is not promoted to free space, and the navigation grid remains diagnostic.

## Doorway candidate

The independent FARO wall raster found one possible opening on wall 2:

- Estimated opening: 1.75 m wide × 2.50 m high.
- Left jamb, right jamb and lintel observation ratios: 1.00 each.
- Wall surface observation ratio: 0.755.
- Status: `review_required`; `human_reviewed=false`.

This is a candidate, not proof of a doorway. An unobserved wall patch can also be an occlusion or scan hole. A human must inspect the source scan and explicitly approve the opening before it can enter the certification gate.

## Density experiment — measured comparison

Both runs used the exact same FARO source, transform, trajectory, 0.12 m voxel size, 1.85 m agent height, 0.30 m radius, and navigation-grid hash. Only RGB-D sampling density changed.

| Metric | Baseline (8 / 12) | Dense (4 / 8) |
|---|---:|---:|
| Sampled frames | 2,742 | 5,483 |
| Measured depth rays | 4,911,565 | 22,538,870 |
| Candidate cells | 1,286 | 1,286 |
| Clear cells | 52 (4.04%) | 34 (2.64%) |
| Unsafe cells | 488 (37.95%) | 513 (39.89%) |
| Unknown cells | 746 (58.01%) | 739 (57.46%) |
| Observed-free voxels | 21,816 | 22,413 |
| Occupied voxels | 7,748 | 8,566 |
| Unknown voxels | 25,617 | 24,997 |

The dense run sampled 4.59× as many rays, but clear-cell coverage did not improve: it fell from 4.04% to 2.64%. Unknown cells fell by only 7 (0.55 percentage points), while unsafe cells rose by 25. This is consistent with denser sampling revealing additional occupied evidence rather than resolving the large unobserved vertical regions. It does **not** justify relaxing unknown/unsafe classifications or marking cells free.

## Next engineering step

Stop spending compute on uniform resampling of the same capture. The next useful input is targeted, viewpoint-diverse vertical evidence: additional RGB-D/LiDAR views that directly observe the 0.12–1.85 m capsule volume over candidate walking cells, especially regions currently unknown, plus overhead/ceiling views where the sensor geometry permits. Preserve the current conservative classifier and exact-grid hash binding. Re-run the same baseline/dense comparison only after new source frames and their provenance are available.

## Certification boundary

Redwood is **not walkability-certified**. Promotion still requires verified doorway topology, full-height capsule clearance for every exported walkable cell, and browser collision evidence bound to the exact navigation-grid hash. Zero-Warp remains unchanged: panorama pixels are not warped or reprojected.
