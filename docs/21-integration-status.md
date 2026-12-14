# Panodrome integration status

This document tracks implementation against the integration blueprint. It is intentionally conservative: code presence is not runtime validation.

## Completed in this branch

- [x] Created an isolated branch from `main`.
- [x] Defined PSP 1.0.0 JSON Schema.
- [x] Added an example adapted from the existing `modern_3d_villa` record.
- [x] Added a schema + asset-path validator.
- [x] Added a loss-aware adapter from `data/rooms_db.json` to PSP.
- [x] Added regression tests for room count, lossless legacy metadata, provenance, and safe navigation defaults.
- [x] Added CI validation for the PSP example, all converted room assets, and adapter tests.
- [x] Documented provenance, navigation modes, Zero-Warp scope, and compatibility rules.

## Not yet completed

- [ ] Add adapter output to a reproducible build artifact or release package.
- [ ] Add geometry topology and coordinate-system validation.
- [ ] Select and freeze the Golden Room test fixture.
- [ ] Resolve the runtime movement contract across the Gemini snapshot and the public runtime.
- [ ] Add a runtime PSP loader.
- [ ] Verify on desktop and mobile devices.
- [ ] Publish a PSP package through the release pipeline.

## Important limits

The sample room is an authored GLB room, not a measured scan. The validator verifies schema and asset presence only. No runtime, browser, or device test is implied by this branch.
