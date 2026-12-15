# PANODROME — Agent Core Memory (Auto-Load)

> ⚡ This file + `MEMORY_STATE.json` are the ONLY context needed at turn start.
> 🚫 NEVER re-read `docs/00-source-chat-gemini.md` or bulk `docs/*` files on startup — they are archived reference material.

## Identity

**Panodrome** — the "Spatial & Living Architecture Pinterest". Canonical project workspace: `3d-idea-gemini/panodrome-project/`.

Transform 360° equirectangular panoramas of curated interiors into a **true
first-person walkable spatial experience** (Stage 1.5: metric room-volume
projection — flat floor, plumb walls — real multi-metre walking with sliding
furniture collision, FIXED FOV), connected by **VLM-verified doorway waypoints
with routing modes** (Architect / Style / Room Type / Random — walk into the
ring to travel). Warm low-passed acoustic footsteps + room air. EN/FA (RTL,
Vazirmatn) from Day 1.

## Locked Decisions (do not revisit)

| Topic | Decision |
|---|---|
| Name | **Panodrome** (Issue #1 ✅ approved by owner 2026-11-01; `panodrome.com`/`.io` free at research time) |
| Language | **English-first** (global default) + **full RTL Persian** (`fa`) built in from Day 1 |
| Stack | **Three.js + GSAP (free) + WebGL displaced sphere + PolyHaven CC0** seed content |
| Phase plan | Skip static mockups → build **Phase 1 core walkable engine + first 10 rooms** directly |

## 5-Stage Gated Pipeline (SYSTEM RESET — 2026-11-02)

The previous Phase 2.5/3/4 build **failed architectural quality standards** (vertex-displacement warped straight lines, oscillator "dug-dug" fake footsteps, overflowing mobile cards, Tahoma fallback for Persian, random inaccurate pins, non-interior spaces). A strict gated pipeline now governs all work:

| Stage | Scope | Status |
|---|---|---|
| **1** | Zero-Distortion Spatial Core: pristine sphere, optical walk, 6 curated interiors, Vazirmatn invisible-UI, 1 VLM-verified doorway ring + optical warp, silent | **INSPECTED by owner 2026-11-02** — typography/layout approved; movement judged "camera zooming, not walking" → owner ordered Stage 1.5 |
| **1.5** | TRUE first-person game physics: metric room-volume projection (flat floor y=0, plumb walls, filleted corners), real multi-metre walking (FOV FIXED 68/75 — never zoom), sliding collision vs room bounds (0.6 m inset) + furniture colliders, walk-into-doorway portals (<1.1 m) with restored routing modes, warm low-passed footsteps every 0.65 m + ambience + 🔊/🔇, 10 curated rooms, floor grid + walk ring FX | **DELIVERED — awaiting owner inspection on live URL** |
| 2 | Full portal/waypoint & navigation system (beyond the Stage-1.5 preview) | 🔒 LOCKED |
| 3 | Real spatial audio beyond Stage 1.5's soft engine (per-owner direction) | 🔒 LOCKED |
| 4 | TBD by owner | 🔒 LOCKED |
| 5 | TBD by owner | 🔒 LOCKED |

**IRON RULE: Stages 2–5 are FORBIDDEN until the owner explicitly inspects and approves Stage 1.5 on the live URL.** Stripped modules (commerce/hotspots/moodboard/narrator/upload_studio) are recoverable from git history commit `3203ae2`.

**Architectural integrity law (permanent, Stage 1.5 revision):** a 360° architectural render must keep 100 % plumb-straight verticals and a perfectly flat floor at all times. Walking = real camera translation across the room-volume floor, resolved by sliding collision — NEVER vertex displacement, NEVER FOV zoom (fov is fixed at 68° desktop / 75° touch). Persian UI text always renders in Vazirmatn (never system Arabic/Tahoma fallback). No naked-oscillator footsteps ever — steps are filtered noise bodies (<180 Hz) + quiet sub support.

## Repository Topology (Gemini Canonical Workspace — 2026-12-14)

| Repo | Role |
|---|---|
| `mohammadaliaghaabbasi/3d-idea-gemini` (private) | **Canonical workspace.** All Panodrome edits happen under `panodrome-project/`. The root React/AI Studio app is separate from the static Panodrome runtime. |
| `mohammadaliaghaabbasi/3d-idea` (public) | Downstream project mirror of Gemini's `panodrome-project/`; preserve target-only assets but do not edit the mirror directly. |
| `mohammadaliaghaabbasi/panodrome` (public) | Downstream static Pages mirror of Gemini's `panodrome-project/public/`; never hand-edit it. |

**Hard rules:**
- Make all Panodrome changes in Gemini `panodrome-project/`, including pages, JS, CSS, data, assets, scripts, skills, tests and docs.
- The automated flow is one-way and manifest-based: Gemini `panodrome-project/ → 3d-idea/` and Gemini `panodrome-project/public/ → panodrome/`. It removes only previously managed files deleted from Gemini and preserves target-only assets.
- Changes on a Gemini feature branch are not published until merged to Gemini `main`.
- `Golden Room Regression` must pass before `Gemini Canonical Sync` runs.
- The sync uses `PANODROME_SYNC_TOKEN` from GitHub Actions secrets. Never read, print, store or commit its value.
- If a target push conflicts, stop and reconcile with Gemini; never force-push.
- The Gemini root React/AI Studio application is not copied to the static Pages deployment.

## Memory Iron Law

1. **Turn start** → read `MEMORY_STATE.json` (≤50 lines). Nothing else.
2. **Turn end** → update `MEMORY_STATE.json` (`current_phase`, `completed_modules`, `active_decisions`, `next_immediate_action`) in the same commit.
3. `docs/` = archive. Open a doc ONLY when a task explicitly targets that doc's topic.
4. Never re-derive decisions already listed under "Locked Decisions" above.

## Smart Model Router Law (locked 2026-11-02 — owner mission)

**ALL AI calls in this repo go through `skills/ai_router.py`** — never call Gemini or `z-ai` directly in new code. Zero wasted tokens.

| Tier | Task type | Primary backend | Fallback chain (auto: 429/quota/geo/timeout/5xx) |
|---|---|---|---|
| **0** | ANY repeated prompt + image (content-SHA-256 keyed) | local disk cache `.cache/ai_responses/` (git-ignored) | — checked BEFORE any API; a hit spends **0 tokens** |
| **1** | Heavy Spatial Architect: 3D room-layout math, precise 2D/3D furniture bounding boxes & segmentation masks, complex WebGL shader design | `gemini-3.1-pro-preview` ¹ | `gemini-3.8-flash` → `z-ai chat` |
| **2** | Persian Architecture & Vision QA: fluent Iranian-architect Persian copy, material hotspot analysis, doorway crop verification | `gemini-3.8-flash` ¹ | `z-ai vision` |
| **3** | Bulk / smoke: simple JSON checks, E2E screenshot sanity, routine tasks | `gemini-3.5-flash-lite` ¹ | `gemini-flash-latest` → `z-ai chat` |

¹ Measured 2026-11-02: the Gemini 2.5/2.0 family returns 404 "no longer available to new users"; official successors: 2.5-pro→`gemini-3.1-pro-preview`, 2.5-flash→`gemini-3.8-flash`, 2.5-flash-lite→`gemini-3.5-flash-lite`, 2.0-flash→`gemini-3.8-flash`.

**Router laws:**
- `GOOGLE_API_KEY` lives ONLY in `.env` (git-ignored, chmod 600) or the env var — NEVER in tracked files, cache entries, or logs.
- Key verified VALID 2026-11-02 (differential proof: garbage key → 401 "API key not valid"; our key passes auth). From this sandbox egress (Hong Kong) Google flash models are geo-blocked (`400 FAILED_PRECONDITION`) and pro-preview free-tier quota = 0 → router auto-falls to `z-ai` (glm-4-plus / glm-5v-turbo); tiers stay armed for supported regions.
- `x-goog-api-key` header and `?key=` param are the valid auth methods; `Authorization: Bearer` is NOT (401 — OAuth-only).
- Cache key = SHA-256(tier, task, system, prompt, **image content hashes**, json/temp/maxtok) — model-agnostic by design.
- Geo-block disables the Google backends for the rest of the process (no retry storms); 429/403/5xx walk down the chain immediately (one same-model retry only for transient 5xx/network).
- `thinkingBudget: 0` is never sent cross-model (`gemini-3.5-flash-lite` 400-rejects it); only an explicit `--thinking-budget N` (N≥1) sends the knob.
- CLI: `python3 skills/ai_router.py --probe` (key/model/egress audit) · `--tier N -p "..." [-i img] [--json-out]` · `--cache-stats`.

## Repo Map

| Path | Role |
|---|---|
| `MEMORY_STATE.json` | Active brain — phase, modules, skills status, next action |
| `panodrome-project/skills/` | Ingestion / processing skill scripts (`ingest_polyhaven.py` = first skill) |
| `panodrome-project/data/rooms_db.json` | Canonical rooms database (inside `panodrome-project/`) |
| `panodrome-project/public/` | Panodrome static runtime (`panodrome-project/public/`); deployed downstream to `panodrome` |
| `panodrome-project/scripts/` | GitHub publish/issue automation (token passed via env `T`, never stored) |
| `panodrome-project/docs/` | Archived research & decisions (00 source chat … 11 naming) |

## Conventions

- Commit message prefix: `phase1:` / `memory:` / `docs:` …; always update `MEMORY_STATE.json` with meaningful commits.
- Every UI string ships in **EN + FA** (`public/js/i18n.js`); FA runs fully RTL (`dir="rtl"`).
- Content license: **CC0 only** (PolyHaven) — always credit creators anyway.
- Depth v1 = procedural box-room ray prior (seamless, offline). DA2/PanDA = drop-in upgrade (`--depth-backend replicate-da2`).
- Portals v1 = curated coordinates in `rooms_db.json`; AI door detection = future skill.
