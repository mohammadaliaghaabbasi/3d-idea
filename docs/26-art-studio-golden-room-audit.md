# Golden Room audit — art_studio

Date: 2026-12-15
Repository: `mohammadaliaghaabbasi/3d-idea-gemini`
Audit target: `art_studio` / Painter's Studio
Status: **audited as a visual fixture and inferred spatial proxy; not certified for free-walk**

## Verified source facts

- The source panorama is `public/assets/panoramas/art_studio.jpg`, 4096×2048, 1,829,608 bytes.
- The room record attributes it to Oliksiy Yakovlyev / PolyHaven under CC0.
- The source database's `measured` block records scale 5.614, camera height 1.038 m, ceiling height 2.439 m and consistency 0.62. Its method string is `dav2-small + guided edge-align + multi-start measured shell v1.6`.
- This is an algorithmic monocular depth/layout estimate, not a physical survey. The PSP adapter correctly classifies it as `geometry_source: inferred`, preserves confidence 0.62, and explicitly notes that inferred shell measurements are not survey measurements.
- Available visual/depth-related artifacts include:
  - `public/assets/splats/art_studio_lod0.spz` — 1,112,249 bytes.
  - `public/assets/splats/art_studio_lod1.spz` — 576,153 bytes.
  - `public/data/art_studio_depth.bin` — 73,732 bytes.
  - `public/labs/engine-v1/assets/art_studio_splat.spz` — 1,115,575 bytes.
- The custom binary format is now confirmed: two little-endian uint16 values (width=192, height=96), followed by 192×96 little-endian float32 samples. The observed range is approximately 1.253–18.635 in the stored coordinate units.
- The producer is also confirmed: `scripts/bake_real_rooms.mjs → analyzeSpzGeometry()` bins the SPZ point positions into an ERP depth grid, averages nearby cells to fill holes, substitutes 4.0 for any remaining empty cells, and writes the custom binary. This is a derived splat depth mask, not an independent sensor depth map. The SPZ coordinate scale has no independent metric calibration in this source record.

## Current contract/runtime discrepancy

The source `rooms_db.json` contains a virtual walk AABB and authored/vision-labelled obstacle proxies. The preserved legacy metadata also contains an L-shaped polygon, L2 appearance metadata and a walk-budget record.

However, the generated PSP 1.0.0 package makes the safe decision:
- `geometry.status = proxy`, `geometry.source = inferred`, no geometry assets.
- `navigation.mode = micro-parallax`.
- `navigation.collision_enabled = false`.
- `navigation.max_camera_offset_m = 0.08`.
- `engine.status = EXPERIMENTAL`.

The public legacy collider can consume `walk.bounds` and obstacles, but that only provides a virtual navigation proxy; it does not certify the room's metric scale, wall topology, obstacle clearances or unseen geometry. The PSP contract and the legacy runtime must not be described as equivalent capabilities.

## Engine input compatibility

`skills/panodrome_engine.py` accepts:
- `.npy` 2D float depth, or
- 16-bit PNG/TIFF with an explicit `--depth-scale`.

It does not accept the existing `art_studio_depth.bin` as a documented input format. The engine's metric geometry gates therefore have not been demonstrated on this binary artifact.

## Reproduce the depth-mask inspection

From `panodrome-project/`:

```bash
python scripts/inspect_splat_depth.py public/data/art_studio_depth.bin
python -m unittest tests.test_inspect_splat_depth -v
```

The inspector reports the file hash, dimensions and stored-value distribution. It intentionally reports unknown units and refuses metric NPY export unless both a conversion factor and an independent calibration reference are supplied. Even after scaling, the output remains an externally scaled estimate, not a physical survey.

## Audit conclusion

1. Keep art_studio as the Golden Room visual/regression fixture.
2. Keep its physical geometry status at **inferred/proxy** and its certified free-walk status **off**.
3. Do not promote the existing 0.62 estimate, L-shaped legacy polygon, splat or depth binary to measured truth.
4. Do not feed this derived splat mask to the metric engine as measured depth. The exact format/producer is now known, but its coordinate scale is not independently certified. A deterministic inspector/importer should preserve this as inferred data and require an external calibration reference before any metre conversion.
5. Obtain an independent metric reference (LiDAR scan, measured floor plan plus camera height, or calibrated multi-view capture). Compare the inferred floor/walls/obstacles against that reference.
6. Generate a new PSP only after topology, scale, floor/ceiling, obstacle clearance and provenance gates pass. Until then, the browser regression proves loading/rendering only, not physical walkability.

## Next implementation gate

Build and run a small deterministic import/validation tool that:
- inspects the depth artifact header/encoding and rejects unknown formats;
- records SHA-256, dimensions, dtype, units, scale, producer and calibration source;
- converts only verified metric depth into the engine's `.npy`/16-bit image input;
- runs `panodrome_engine.py build` against a temporary database first;
- emits a machine-readable audit report and never writes a shippable room when metric provenance is missing.
