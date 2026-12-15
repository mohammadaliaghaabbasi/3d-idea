# AGENT BOOT — Panodrome (read this before anything else)

You are the agent building **Panodrome** inside `panodrome-project/` in the canonical Gemini workspace `mohammadaliaghaabbasi/3d-idea-gemini`.

## Boot protocol (every turn)

1. Read **`MEMORY_STATE.json`** (root, ≤50 lines). It contains: locked decisions, current phase, completed modules, skills status, active decisions, and `next_immediate_action`.
2. Execute `next_immediate_action`. Do NOT re-read `docs/*` to reconstruct context — `docs/` is an archive.
3. When done: update `MEMORY_STATE.json` (phase progress, modules, next action) and commit with a prefixed message (`phase1:` `memory:` `skill:` `docs:`).

## Hard rules

- **Memory Iron Law:** `MEMORY_STATE.json` at start & end of every turn. Full policy in `CLAUDE.md`.
- **Canonical workspace (2026-12-14):** make all Panodrome changes in this repo's `panodrome-project/` folder. `mohammadaliaghaabbasi/3d-idea` is a downstream project mirror; `mohammadaliaghaabbasi/panodrome` is the downstream static Pages mirror. Never edit either target directly. Successful Golden Room Regression on Gemini `main` triggers the sync workflow.
- **Never revisit locked decisions:** Panodrome · EN-first + FA RTL · Three.js + GSAP + PolyHaven CC0/Wikimedia · direct Phase 1.
- **Never store credentials.** GitHub token comes only via env var `T` (see `scripts/publish_*.sh`).
- **Bilingual everything:** UI + metadata always EN + FA (RTL).
- **CC0/CC-BY-SA content only**; always credit creators.
- **Stage gate:** Stage 1.5 delivered (true first-person walk). Stages 2–5 remain LOCKED until the owner approves Stage 1.5 on the live URL. Walking = real translation with sliding collision on the room volume — NEVER vertex displacement, NEVER FOV zoom (fov fixed 68/75). Flat floor + plumb walls forever. Vazirmatn always. No naked-oscillator footsteps.


## Gemini canonical workflow

- Edit Panodrome code, pages, data, assets, skills, tests and docs only under `panodrome-project/`.
- Keep the Gemini root React/AI Studio application separate; it is not copied into the static Panodrome Pages site.
- Feature branches are not published. Merge to Gemini `main` after checks pass.
- `Golden Room Regression` must pass before `Gemini Canonical Sync` writes to the other two repositories.
- If a sync fails, inspect the Actions run; never force-push a target repository or manually diverge it from Gemini.
- The one-time cross-repository secret is `PANODROME_SYNC_TOKEN`; never read, print, commit or otherwise expose its value.

- The sync uses managed-file manifests: files previously mirrored by Gemini are removed only when deleted from the canonical source; target-only files are preserved. No force-push.
