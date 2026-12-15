# Panodrome Walkable Product v1 — Execution Plan

Status: **approved execution baseline; implementation in progress**
Owner: Panodrome
Canonical repository: `mohammadaliaghaabbasi/3d-idea-gemini`
Product target: a deployable browser product that turns supported captures into a navigable spatial experience, with honest limits and reproducible assets.

## Product promise

A user can upload a supported capture, receive a processed room, inspect its quality and provenance, then navigate within the validated spatial region. We do not promise unrestricted walking from a single photograph or panorama. We distinguish measured, inferred, authored and synthetic geometry in both UI and package metadata.

## Existing assets and code discovered

- `skills/panodrome_engine.py`, `walkable_layout_fit.py`, `walkable_layout_selftest.py`: metric room-layout fitting and geometry gates.
- `public/js/collider.js`: polygon/OBB collision and sliding runtime.
- `docs/15-walkable-truth-engine.md`, `docs/16-engine.md`, `docs/17-engine-decision.md`: existing technical decisions.
- PSP 1.0.0 schema, example, validator, legacy adapter and runtime loader.
- Golden Room browser regression and current integration dashboard.
- Existing panorama fixtures include `cabin.jpg`, `art_studio.jpg`, and `ballroom.jpg`.

Important known gap: the geometry self-test is not proof of reconstruction quality on a real capture. Existing integration documentation also says physical-device validation and geometry-topology validation are incomplete. The first release must close those gaps rather than create another parallel prototype.

## Frozen architecture

1. **Capture/input** — validate file type, dimensions, orientation, capture type and rights/consent metadata.
2. **Reconstruction providers** — provider interface with Atlas as an optional hosted provider and local/open-source providers (metric-depth and multi-view/SfM) behind the same contract. Provider failure must not break the product.
3. **Truth geometry** — metric scale, floor polygon, wall/ceiling planes, openings, obstacles, confidence, provenance and walk budget. No translation permission without passing geometry gates.
4. **Appearance** — original zero-warp panorama, Gaussian splat, or authored GLB. Appearance never supplies collision truth.
5. **Runtime** — capsule movement, collision, floor/ceiling constraints, navigation limits and quality-aware refusal at unknown boundaries.
6. **Product/publishing** — upload, processing status, room preview, quality report, save/share and versioned PSP export.

## Current implementation update — 2026-12-15

- Added `scripts/extract_metric_room_geometry.py` and a Redwood FARO Actions workflow. This path reads the metric point cloud, applies the explicit FARO→RGB-D transform and camera trajectory, estimates the floor in 3D, extracts plane candidates, and exports a gravity-aligned PLY plus provenance report.
- Added deterministic tests for metric floor-support hull orientation, area, duplicate/non-finite samples, and degenerate support.
- This is a diagnostic geometry stage only. The support convex hull is not yet a safe movement boundary; wall openings, unseen/occluded floor, obstacle volumes, NavMesh connectivity, and collision clearance remain unverified. The output must not be loaded as a certified walkable room.
- CI run: [Extract Redwood Metric Geometry from FARO Points](https://github.com/mohammadaliaghaabbasi/3d-idea-gemini/actions/runs/49564853759). Its final result and uploaded geometry report must be reviewed before marking this stage complete.

## Delivery sequence and acceptance gates

### P0 — Baseline and release safety
- Record current canonical commit and mirror parity.
- Run Golden Room browser and Python tests.
- Confirm build/deploy and all three repository sync workflows.
- Preserve a reproducible fixture and artifact manifest.
**Exit:** clean baseline report; no silent drift between mirrors.

### P1 — One real Golden Room, end-to-end
- Use the already frozen `art_studio` Golden Room fixture first; it is currently an inferred proxy (confidence 0.62), not physically certified. The audit is recorded in `docs/26-art-studio-golden-room-audit.md`: its 192×96 depth mask is generated from SPZ point positions, with hole filling, and has no independent metric calibration. `scripts/inspect_splat_depth.py` now validates this format and refuses to export metres without an external calibration reference. Keep `cabin.jpg` as a secondary fixture.
- Use the public-domain Redwood Indoor LiDAR-RGBD benchmark as the first external room reference (Bedroom, 21.01 m²): its FARO Focus 3D X330 HDR scan is independent ground truth, with RGB-D sequence and camera poses available. See `docs/27-redwood-real-room-benchmark.md`. Do not substitute Open3D's similarly named synthetic ICL-NUIM sample. Do not treat procedural box-prior depth or splat-derived depth masks as measured truth.
- Run `panodrome_engine.py build`, inspect geometry, verify gates, and write PSP.
- Connect the resulting PSP to the deployed runtime.
- Store source hashes, provider/version, units, confidence and all gate results.
**Exit:** one actual capture loads through the production path and has a traceable, validated movement boundary.

### P2 — Provider adapter and Atlas integration
- Define a stable provider input/output contract; keep secrets server-side.
- Implement Atlas task orchestration for posed images/depth, splat generation and optional splat-to-mesh.
- Persist provider job IDs, input/output manifests, errors, cost and provenance.
- Convert provider outputs into PSP; do not let Atlas-authored unseen surfaces become measured collision truth.
- Add timeout, retry, cancellation and provider fallback.
**Exit:** Atlas can be enabled/disabled without changing the runtime or PSP contract.

### P3 — Reconstruction alternatives
- Add a local/open-source multi-view route using camera pose/SfM plus depth fusion.
- Keep single-panorama, multi-image/video and authored-GLB input tiers explicit.
- Add capture guidance and coverage checks.
**Exit:** at least two interchangeable reconstruction paths; unsupported input gets an honest limited mode rather than a fabricated full room.

### P4 — Walkable truth and runtime hardening
- Validate polygon topology, winding, self-intersections, scale, floor/ceiling, openings and obstacle clearances.
- Add navigation mesh or equivalent validated walk-region representation; collision alone is not navigation.
- Implement walk-budget/unknown-region policy and clear UI labels.
- Test doorway passage, corners, concave rooms, stairs/thresholds, mirrors/glass and incomplete coverage.
**Exit:** automated geometry/runtime regression passes with no wall crossing, obstacle penetration or unauthorized movement.

### P5 — Product UX and reliability
- Build upload → processing → preview → quality report → publish flow.
- Show provenance, confidence, estimated scale, walkable area and limitations.
- Add retry/resume, job status, error messages and asset cleanup.
- Add performance budgets, LOD and mobile fallback.
**Exit:** a new user can process and share a room without developer intervention.

### P6 — Release candidate
- Test on physical desktop and at least one mobile device.
- Verify keyboard, touch and low-memory behavior.
- Run security review for uploads, API secrets, CORS, file size/type and public asset access.
- Produce a versioned PSP example, demo room, release notes and rollback procedure.
**Exit:** all release gates green; only then call it v1.

## Non-negotiable release gates

- Never call estimated or synthetic geometry “measured”.
- Never allow free-walk without validated geometry and collision.
- Never deform the source panorama to fake translation.
- A single view cannot certify unseen space; cap movement or label generated completion.
- Every published room records provenance, units, source hashes, engine/provider versions and QA results.
- The app must degrade gracefully if Atlas or another remote provider is unavailable.

## Immediate implementation order

1. Produce a baseline report from current CI and mirror markers.
2. Audit the selected Golden Room's actual panorama, depth inputs and PSP/legacy records.
3. Close the real-capture depth-to-PSP-to-runtime path before adding new AI features.
4. Add Atlas behind the provider adapter.
5. Add multi-view fallback and then product UX.

This plan supersedes ad-hoc feature work for the v1 release. Existing technical decision documents remain historical/design references; implementation status must be updated only when a test or deployed artifact proves completion.


### Current measured-geometry and navigation evidence — 2026-12-15

The point-cloud-native Redwood pipeline now completes end-to-end from the independent FARO scan through a conservative grid-navigation candidate. Latest complete diagnostic run: [49571618719](https://github.com/mohammadaliaghaabbasi/3d-idea-gemini/actions/runs/49571618719).

Measured FARO extraction:
- 16,888,124 source points; floor support 2,021,897 points.
- Floor plane RMS 0.012347 m; floor-support hull 25.0492 m².
- Ceiling height 3.9382 m.
- Four structural wall planes; median tilt 0.3024°, maximum 0.3987°.
- Closed wall envelope 25.0828 m²; floor-support/envelope area delta approximately 0.134%.

Navigation candidate (8 cm diagnostic output):
- Room polygon: 3,917 cells.
- Measured floor coverage alone: 75.63%. This is not treated as missing-space proof because furniture can occlude the floor.
- Measured surface evidence (floor OR measured obstacle occupancy): 3,650/3,917 cells = 93.18%, above the 90% evidence-coverage threshold.
- Unknown cells: 267.
- Blocked obstacle cells: 1,681.
- Largest connected capsule-clear walk region: 4.499 m² for player radius 0.30 m.
- Fine grid sweep on the same FARO cloud: 4 cm = 4.818 m²; 6 cm = 4.630 m²; 8 cm = 4.499 m². Relative spread 6.89%, below the 25% stability tolerance.
- The benchmark workflow now uses 6 cm as the default candidate grid resolution.

The candidate remains diagnostic-only (walkability_certified=false). It does not yet model door/opening semantics, prove full-height vertical clearance, establish watertight collision geometry, or pass browser capsule movement against this specific Redwood navigation asset. The 93.18% evidence gate and 6.89% resolution spread are necessary checks, not sufficient certification.

The latest 6 cm default candidate completed successfully in [run 49572415310](https://github.com/mohammadaliaghaabbasi/3d-idea-gemini/actions/runs/49572415310); its metric grid includes explicit walkable cell indices for the runtime. Continue with:
1. Validate opening/doorway topology and vertical clearance from the FARO cloud.
2. Build collision geometry that preserves obstacle height and wall openings.
3. Connect the grid/mesh to PSP as separate navigation and geometry assets, keeping navigation disabled until certified.
4. Run scripted capsule trajectories against the Redwood asset in the browser, including wall, obstacle, doorway and unknown-region cases.
5. Repeat on an independent iPhone LiDAR/multi-view room before enabling product free-walk.


### Runtime integration status — 2026-12-15

- `WalkWorld` now accepts an optional measured navigation grid (`origin_xz_m`, `cell_size_m`, dimensions and walkable cell indices). In grid mode it treats all non-listed cells as blocked/unknown and restores the last valid capsule position rather than allowing movement through them.
- The PSP sidecar loader can attach a navigation JSON asset only when the room geometry is `validated`, collision is enabled, and the navigation asset itself declares `walkability_certified: true`. Diagnostic candidates are rejected for Free Walk.
- Golden Room browser regression now exercises a synthetic measured grid: known cell admission, blocked-cell rejection, capsule rollback, certified PSP grid attachment and rejection of an uncertified candidate.
- Latest browser regression: [49572976709](https://github.com/mohammadaliaghaabbasi/3d-idea-gemini/actions/runs/49572976709), passed. The Python suite ran 53 tests and passed. PSP sidecar validation: [49572976434](https://github.com/mohammadaliaghaabbasi/3d-idea-gemini/actions/runs/49572976434), passed.
- Redwood's actual grid remains uncertified, so it is not attached to any production room and does not enable Free Walk. The runtime capability is implemented and tested with a synthetic certified fixture; actual Redwood asset browser integration is still blocked on geometry/opening/clearance certification.
