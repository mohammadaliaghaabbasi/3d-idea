# PSP sidecar in the Panodrome runtime

The current 21-room runtime database remains the source of rendering and interaction behavior. PSP is loaded as an additive metadata layer.

## Files

- `public/data/psp/schema.json`: the PSP 1.0.0 JSON Schema.
- `public/data/psp/rooms.json`: PSP packages generated from all 21 records in the current runtime database.
- `public/js/psp.js`: browser-side collection loader.
- `public/js/main.js`: startup integration.

## Runtime behavior

At startup, Panodrome loads the existing `rooms_db.json` and `unified_spaces.json` as before. It then attempts to load the PSP collection and attaches the matching package to each existing room as `room.psp`.

The loader deliberately does not replace:
- panorama or GLB paths;
- legacy room geometry;
- collision and walk budgets;
- camera spawn, controls, or movement mode;
- portal and unified-house data.

If the sidecar is missing or malformed, the app logs a warning and continues with the existing runtime database. This keeps PSP adoption reversible.

## Safety

- Every package is marked `EXPERIMENTAL`.
- No room is promoted to validated geometry.
- Panorama rooms declare a 0.08 m micro-parallax budget in the contract.
- True-3D GLB room navigation remains disabled in the PSP metadata until collision validation is represented in PSP.
- The current runtime movement behavior is not yet governed by PSP. In particular, this change does not claim that the current controls enforce the PSP camera-offset limit.

## Validation

The workflow `.github/workflows/panodrome-psp.yml` validates every package against the shared PSP 1.0.0 schema, checks exact room-ID parity with the runtime database, and checks all declared assets exist.

This is a metadata integration milestone, not a replacement of the runtime's geometry or navigation engines.


## Runtime navigation enforcement (2026-12-14)

The PSP sidecar now governs the camera/navigation mode in `WalkingControls.setRoom`:

- `micro-parallax` packages use the micro camera path, not the legacy unrestricted `splat` camera path.
- The effective camera offset is the smaller of the PSP room budget and the hard runtime ceiling of **0.08 m**. This corrects the former 0.18 m constant, which contradicted the documented Zero-Warp limit.
- `free-walk` is permitted only when PSP reports both `geometry.status = validated` and `collision_enabled = true`.
- `disabled` navigation locks camera translation while preserving look/inspection.
- Rooms without a PSP package retain the legacy true-3D/panorama mode split; panorama fallback uses micro-parallax.

The CI validator now checks these source-level safety gates and parses the changed JavaScript modules with Node. These checks do not replace browser/device regression tests or geometric ground-truth validation.


## Golden Room regression and movement safety

A browser regression harness is available at `public/qa/golden-room.html` and passes 7/7 checks in Playwright CI. It checks:

- The original 4096×2048 panorama is loaded as the source texture and the panorama sphere's vertex positions exactly match a pristine sphere (zero vertex displacement). CI stores a screenshot as review evidence.
- The Golden Room's floor polygon, walk polygon, edge count, and area agree.
- The collision world prevents crossing the measured polygon boundary and pushes the player out of a known obstacle.
- PSP proxy rooms with collision disabled cannot translate.
- A synthetic *test-only* validated package verifies the strict `radius_5pct_m` virtual movement limit and per-room camera offset limit.

The synthetic validated package is only a control-system test fixture. It does **not** change the real room's PSP status. `art_studio` remains `geometry.status=proxy`, inferred, confidence 0.62, and collision disabled. Its current geometry consistency test checks internal agreement between the runtime polygon and stored geometry; it is not an independent survey against physical ground truth. Therefore image-to-geometry alignment is not certified, and no production room is promoted to Free Walk.

To complete the physical image/geometry truth test, a measured room survey or LiDAR/known-dimension reference and a real mobile-device capture are still required.
