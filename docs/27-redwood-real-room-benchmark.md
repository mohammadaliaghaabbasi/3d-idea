# External metric benchmark source: Redwood Indoor LiDAR-RGBD

Status: **selected for the first external benchmark; download/ingestion not yet executed**

## Why this dataset

The official Redwood Indoor LiDAR-RGBD dataset contains five complete real indoor scenes (Apartment, Bedroom, Boardroom, Lobby, Loft). Its ground-truth room scans were captured with a FARO Focus 3D X330 HDR terrestrial laser scanner, merged from multiple scan stations, and published as PLY. The same scenes also include RGB-D sequences and camera-pose files, enabling reconstruction output to be compared with an independent room-scale reference.

Official sources:
- Dataset overview: https://www.redwood-data.org/indoor_lidar_rgbd/
- Download table and technical format: https://www.redwood-data.org/indoor_lidar_rgbd/download.html
- License: https://redwood-data.org/indoor_lidar_rgbd/license.html
- Paper: Park, Zhou, Koltun, *Colored Point Cloud Registration Revisited*, ICCV 2017.

The dataset license page states the scans and reconstructions are public domain, with attribution and paper citation requested. This is a better first benchmark for Panodrome than ARKitScenes, whose Apple license is non-commercial, or Open3D's similarly named RedwoodIndoorLivingRoom1 sample, which is an augmented synthetic ICL-NUIM scene rather than the FARO-scanned real-room benchmark.

## Selected first scene: Bedroom

- Floor area reported by the dataset: 21.01 m².
- FARO merged & resampled LiDAR scan: approximately 0.2 GB.
- RGB-D sequence: approximately 3.9 GB.
- Dataset reconstruction mesh: approximately 80 MB.
- Camera poses: approximately 3.9 MB.

Start with the merged & resampled FARO PLY, the official RGB-D sequence and camera poses. The FARO PLY is the independent geometric reference; the RGB-D frames are reconstruction input. The dataset documents 640×480 registered RGB/depth frames, 16-bit PNG depth in millimetres, 30 Hz, and camera intrinsics fx=fy=525, cx=319.5, cy=239.5. The camera-pose asset is supplied in Open3D log or pose-graph JSON format.

## Important engineering distinction

The FARO scan is the reference geometry; it must not be passed to the panorama engine as if it were a camera depth image. The RGB-D sequence is the sensor input and must be transformed using the supplied intrinsics and camera poses into a common coordinate frame. Only after that should a metric ERP depth image be generated for the current layout fitter.

The engine previously treated every `.npy` or 16-bit depth image as `source.kind=measured` based solely on its file extension. That is unsafe. The engine now defaults ordinary depth-file input to `estimated`; an explicit `--depth-source measured` requires a non-empty `--depth-reference`, which is recorded in the room provenance. This guard is not a substitute for validation, but it prevents accidental promotion of arbitrary files.

Example for a genuinely metric depth map with a traceable sensor reference:

```bash
python skills/panodrome_engine.py build \
  --pano public/assets/panoramas/bedroom.jpg \
  --depth /path/to/metric_erp_depth.png \
  --depth-scale 1000 \
  --depth-source measured \
  --depth-reference "Redwood Bedroom RGB-D sequence; registered uint16 PNG depth in millimetres; FARO merged PLY used as independent reference" \
  --id redwood_bedroom
```

Do not use this command until the ERP conversion and metric reference alignment have been verified. A perspective 640×480 depth frame is not an ERP depth map.

## Acceptance measurements

Compare the generated geometry against the FARO reference after rigid alignment only (no unconstrained scale fitting for the final metric test):
- scale error and translation/rotation alignment;
- floor-plane height and normal error;
- wall-plane distances and room-outline intersection-over-union;
- symmetric point-to-surface distance (median, P95, P99);
- obstacle clearance and walkable-area precision/recall;
- camera-pose reprojection and depth consistency across held-out frames.

Report results in metres and degrees, include source hashes and software versions, and keep movement disabled unless every required geometry gate passes. Do not silently remove ceilings, doors or furniture from the reference to improve scores; any evaluation mask must be explicit.

## Next concrete work

1. Obtain the Bedroom assets from the official download page (start with the 0.2 GB merged/resampled FARO scan and 3.9 MB pose file; fetch the RGB-D sequence for input reconstruction).
2. Implement a converter for the official pose format and project registered RGB-D frames into one common ERP depth map.
3. Run the engine on that metric ERP map in a temporary database.
4. Compare the output to the FARO reference using the acceptance measurements above.
5. Load the resulting PSP in the public runtime and run scripted collision/navigation tests.


## Direct FARO point-cloud extraction results — 2026-12-15

The first point-cloud-native extraction is implemented in `scripts/extract_metric_room_geometry.py`. It applies the explicit FARO→RGB-D transform, uses the supplied camera-to-world trajectory for the room basis, estimates the floor from metric 3D points, and extracts RANSAC plane candidates directly from the gravity-aligned cloud. ERP raster dimensions are not an input to this path.

Benchmark run: https://github.com/mohammadaliaghaabbasi/3d-idea-gemini/actions/runs/49565981322

Measured diagnostics from 16,888,124 FARO points:
- Floor plane RMS: 0.012347 m; floor inlier count 2,039,216 (12.0749%).
- Ceiling height above fitted floor: 3.9388 m.
- Floor-support convex-hull area: 25.0492 m².
- Four dominant full-height wall planes: median vertical tilt 0.216°, maximum 0.4522°.
- Their pairwise intersections form a closed four-corner wall envelope of 25.0301 m².
- Difference between floor-support hull and wall-envelope area: 0.0763%.

The agreement between independently extracted floor support and wall intersections is a useful geometry consistency result. It is not a movement certification. The convex hull and wall envelope can conceal doorway openings or occlusions; obstacle volumes, wall openings, capsule clearance, collision behavior, navigation connectivity and real browser movement are not yet certified. The JSON report therefore keeps `navmesh_generated=false`, `collision_mesh_generated=false`, and `walkability_certified=false`.

A separate Golden Room run on the same branch passed the PSP contract checks, legacy adapter tests, Playwright setup, Chromium install, and browser regression:
https://github.com/mohammadaliaghaabbasi/3d-idea-gemini/actions/runs/49566029459


Follow-up verification run: https://github.com/mohammadaliaghaabbasi/3d-idea-gemini/actions/runs/49566010431
- Repeated the direct extraction with the wall-envelope tests included.
- Wall-envelope area: 25.0471 m²; floor-support hull vs wall-envelope area delta: 0.0084%.
- Four structural wall tilt: median 0.3295°, maximum 0.4529°.
- The report still explicitly disables NavMesh, collision mesh and walkability certification.


## Deterministic plane extraction and threshold calibration

The FARO extractor now seeds Open3D plane RANSAC and the floor RANSAC with `20261215`, and records the parameters in the report. The initial 8,000-inlier structural-wall cutoff omitted one genuine boundary wall (7,814 inliers), so the cutoff was calibrated to 7,000 and re-run.

Latest calibrated run: https://github.com/mohammadaliaghaabbasi/3d-idea-gemini/actions/runs/49567441835
- All four dominant full-height boundary walls were recovered.
- Structural wall tilt median: 0.3024°; maximum: 0.3987°.
- Wall-envelope area: 25.0828 m².
- Floor-support hull area: 25.0492 m².
- Area delta: 0.1341%.
- Floor RMS remained 0.012347 m; ceiling height was 3.9382 m.

The report still blocks navigation certification. These values establish a strong structural room-envelope baseline, not a finished collision or navigation mesh.
