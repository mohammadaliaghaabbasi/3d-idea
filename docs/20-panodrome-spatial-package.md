# Panodrome Spatial Package (PSP) — v1.0.0

Status: **initial contract / experimental integration**  
Schema: [contracts/psp/1.0.0/schema.json](../contracts/psp/1.0.0/schema.json)  
Example: [Modern 3D Villa](../contracts/psp/1.0.0/examples/modern-3d-villa/room.json)

## Purpose

PSP is the versioned interchange contract between reconstruction tools, renderers, geometry systems, navigation, and publishing. It describes one room without requiring consumers to understand the producer's internal database.

A PSP package distinguishes visual assets from collision/navigation geometry. A panorama is not geometry, and a depth estimate is not a measured floor plan.

## Required invariants

1. Every package declares `schema`, `room_id`, coordinate system, and units.
2. Every visual and geometry source declares provenance. Allowed geometry provenance: `measured`, `inferred`, `authored`, `synthetic`, or `unknown`.
3. `confidence` is a producer-supplied score in [0, 1], not a claim of metric accuracy.
4. Asset paths are repository/package-relative and must not escape the package root in consumers.
5. Free Walk requires collision to be enabled. Product admission additionally requires geometry validation; JSON Schema alone cannot prove geometric correctness.
6. `zero_warp` describes the visual pipeline only. It must not be used to imply that projective rendering or a reconstructed mesh is pixel-identical to the source photograph.
7. Engine and contract versions are separate. A producer may use a different engine version while emitting PSP 1.0.0.

## Navigation modes

- `disabled`: no positional movement.
- `micro-parallax`: small camera offset around the capture origin; requires a declared `max_camera_offset_m`.
- `step-glide`: virtual movement through a separately defined collision world while the capture camera remains constrained.
- `free-walk`: movement in validated 3D geometry with collision enabled.

A runtime must not silently promote a room to a more permissive mode than its package declares.

## Example provenance

The included Modern 3D Villa example is sourced from the existing `data/rooms_db.json` record and existing GLB/preview paths. It is explicitly marked **authored**, not measured. Its current room bounds and obstacle metadata are retained as legacy metadata; this example does not certify the GLB's internal mesh, collision fidelity, or navigation safety.

## Validation

From the repository root:

```bash
python -m pip install -r requirements-psp.txt
python scripts/validate_psp.py contracts/psp/1.0.0/examples/modern-3d-villa/room.json --check-assets
```

The validator checks JSON Schema conformance and, optionally, declared asset existence. It does not yet validate polygon topology, mesh scale, coordinate transforms, collision clearance, or visual reconstruction quality.

## Compatibility policy

- Do not rewrite `data/rooms_db.json` in-place as part of PSP adoption.
- Build adapters from legacy room records to PSP; retain original records and provenance.
- Additive optional fields may be introduced in a minor schema revision only with documented compatibility.
- Breaking changes require a new major contract version.
- Runtime integration is gated on Golden Room regression tests and device validation.
