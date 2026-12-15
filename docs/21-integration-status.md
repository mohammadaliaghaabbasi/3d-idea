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
- [x] Select and freeze `art_studio` as the Golden Room test fixture (inferred proxy; not physically certified).
- [x] Resolve the runtime movement contract in the Gemini canonical runtime; positional movement now requires validated geometry and collision.
- [x] Add a runtime PSP loader and attach room packages at startup.
- [ ] Verify on a physical desktop and mobile device (not yet performed).
- [ ] Publish a PSP package through the release pipeline.

## Important limits

The sample room is an authored GLB room, not a measured scan. The validator verifies schema and asset presence only. No runtime, browser, or device test is implied by this branch.


## Runtime integration update (2026-12-14)

- PSP now controls translation permission, Free Walk gating, the 0.08 m absolute camera cap, per-room camera offset, and the strict 5% virtual movement radius.
- Rooms whose PSP geometry is still a proxy or whose collision flag is false remain inspectable but cannot translate.
- A Playwright Golden Room browser regression now checks zero vertex displacement, source panorama dimensions, polygon/area consistency, collision response, movement budget, and camera constraints. CI also stores screenshot evidence.
- The Golden Room's geometry remains inferred (confidence 0.62); internal agreement is not physical ground-truth validation.
- Cross-repository synchronization is defined with Gemini as canonical. Automatic writes to the other two repositories require the one-time `PANODROME_SYNC_TOKEN` secret and merge to Gemini `main`.
