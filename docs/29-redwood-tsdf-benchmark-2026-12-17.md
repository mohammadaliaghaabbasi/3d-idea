# Redwood TSDF Benchmark — 2026-12-17

Status: **completed reconstruction; diagnostic only; not walkability-certified**.

## Reproducible run

- GitHub Actions run: [50015356285](https://github.com/mohammadaliaghaabbasi/3d-idea-gemini/actions/runs/50015356285)
- Commit: `3d9392fd9f860d86f0b1ce830691e76c79a86315`
- Dataset: Open3D Redwood Indoor LiDAR-RGBD Bedroom, Asus Xtion Live.
- RGB-D frames: 21,931; integrated frames: 7,311 (stride 3).
- TSDF voxel: 15 mm; SDF truncation: 45 mm; depth truncation: 8 m.
- Output mesh: 963,145 vertices; 1,796,770 triangles; 72,478,732 bytes.
- Mesh SHA-256: `b9adbd12fb4bcd7e3db6d0d94e44a775b04308b66b5ef7234b403162d86ed62b`.
- Source trajectory SHA-256: `97ad1eb4e8bb31afc3a1dd60f5e696579e85ad0042158cb1e8ee60c1c60a6de6`.

## Rendering and engine results

| Metric | 1024×512 ERP | 512×256 ERP |
|---|---:|---:|
| ERP ray-hit fraction | not recorded in the 1024 report | 67.5491% |
| Engine surface coverage | 33.23% | 34.45% |
| Estimated room area | 24.063 m² | 24.811 m² |
| Estimated ceiling height | 2.6113 m | 4.0292 m |
| Estimated wall plumb error | 11.744° | 12.36° |
| Floor-plane RMS from mesh | 11.4 mm | 6.1 mm |
| Engine promotion gate | failed | failed |

The 512 and 1024 outputs disagree materially on ceiling height (about 1.42 m) and both fail the engine's wall-plumb and coverage gates. The 512 mesh-derived floor RMS is lower than the independent FARO report's 12.347 mm, but this is not a full surface-to-surface parity comparison and must not be interpreted as proof that TSDF matches FARO.

## Interpretation

1. The real RGB-D TSDF pipeline runs end-to-end and produces a substantial textured triangle mesh.
2. The mesh-to-ERP projection has incomplete ray coverage; missing pixels remain missing.
3. Panodrome's walkable-layout engine rejects both ERP variants. The forced JSON files are diagnostic only.
4. This mesh is reconstructed from Redwood RGB-D using estimated camera poses. It is **not** the independent FARO scan and is not ground truth.
5. This run does **not** establish free-walk, doorway topology, vertical capsule clearance, or walkability certification. Do not promote these rooms into production free-walk.

## Next engineering action

Do not tune thresholds to force acceptance. Improve coordinate-frame consistency and mesh-to-ERP sampling, then compare the TSDF surface against the independent FARO cloud using a documented bidirectional distance metric and coverage masks. For FARO doorway and vertical-clearance evidence, retain the original scan plus its sensor-origin/trajectory and FARO-to-RGB-D transform in the evidence artifact. Without those visibility inputs, unobserved space must remain unknown.
