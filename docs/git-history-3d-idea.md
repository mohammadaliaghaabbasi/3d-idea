# تاریخچه‌ی کامیت‌های مخزن اصلی 3d-idea

> این فایل پیش از حذف `.git` تودرتو برای سازگاری با همگام‌سازی مستقیم GitHub در AI Studio ذخیره شده است.

```
03e4bd3 splat: re-bake the demo at the measured 0.7 footprint and fix the ceiling mask
 MEMORY_STATE.json                                  | 284 ++++++++++----------
 docs/agent-work/2026-11-12-rd-loop/README.md       |  37 +++
 .../2026-11-12-rd-loop/footprint_bench.json        | 297 +++++++++++++++++++++
 docs/agent-work/2026-11-12-rd-loop/verification.md |  37 +++
 public/assets/panoramas/demo_splat.jpg             | Bin 37840 -> 47382 bytes
 public/assets/splats/demo_splat.ply                | Bin 35652000 -> 35652000 bytes
 public/assets/splats/demo_splat_lod0.spz           | Bin 4209356 -> 4210446 bytes
 public/assets/splats/demo_splat_lod1.spz           | Bin 2139613 -> 2140480 bytes
 public/assets/splats/demo_splat_lod2.spz           | Bin 1083756 -> 1084168 bytes
 public/assets/splats/demo_splat_lod3.spz           | Bin 549271 -> 549918 bytes
 public/assets/splats/demo_splat_lods.json          |  18 +-
 public/data/engine_lab.json                        |  18 +-
 public/engine-lab.html                             |   2 +-
 skills/bake_splat.py                               |  16 +-
 skills/footprint_bench.py                          | 176 ++++++++++++
 skills/make_demo_splat.py                          |   6 +-
 16 files changed, 725 insertions(+), 166 deletions(-)
2c25e11 rd-loop: calibrate the splat scorer, then search it to convergence
 docs/agent-work/2026-11-12-rd-loop/README.md       |  98 +++++
 docs/agent-work/2026-11-12-rd-loop/rd_results.json | 361 +++++++++++++++++
 docs/agent-work/2026-11-12-rd-loop/verification.md |  57 +++
 scripts/rd_converge.sh                             |  61 +++
 skills/bake_splat.py                               |   9 +-
 skills/rd_loop.py                                  | 434 +++++++++++++++++++++
 6 files changed, 1018 insertions(+), 2 deletions(-)
7901b41 sweep: measure the engine on 10 moradi scenes, 10 house rooms and the villa
 .../2026-11-12-engine-sweep/INVENTORY.md           |   40 +
 docs/agent-work/2026-11-12-engine-sweep/README.md  |   92 ++
 .../2026-11-12-engine-sweep/results.json           | 1169 ++++++++++++++++++++
 .../2026-11-12-engine-sweep/verification.md        |  102 ++
 docs/agent-work/README.md                          |    1 +
 skills/collision_probe.py                          |  204 ++++
 skills/engine_sweep.py                             |  411 +++++++
 7 files changed, 2019 insertions(+)
142331d docs: per-agent work log for the splat-parity session
 .../2026-11-12-splat-parity/INVENTORY.md           | 56 ++++++++++++++
 docs/agent-work/2026-11-12-splat-parity/README.md  | 61 +++++++++++++++
 .../2026-11-12-splat-parity/measurements.json      | 62 ++++++++++++++++
 .../agent-work/2026-11-12-splat-parity/research.md | 86 ++++++++++++++++++++++
 .../2026-11-12-splat-parity/verification.md        | 72 ++++++++++++++++++
 docs/agent-work/README.md                          | 35 +++++++++
 6 files changed, 372 insertions(+)
e76c20b lab: version the manifest fetch so a deploy cannot pair a new page with an old config
 public/engine-lab.html | 5 ++++-
 1 file changed, 4 insertions(+), 1 deletion(-)
98dc63f splat: ship the SPZ container and four LOD tiers
 MEMORY_STATE.json                         |   3 +-
 artifacts/spz-lod3-photo.png              | Bin 0 -> 2190651 bytes
 artifacts/spz-lod3-splatonly.png          | Bin 0 -> 2306472 bytes
 docs/19_reconstruction_parity.md          |  15 ++
 public/assets/splats/demo_splat_lod0.spz  | Bin 0 -> 4209356 bytes
 public/assets/splats/demo_splat_lod1.spz  | Bin 0 -> 2139613 bytes
 public/assets/splats/demo_splat_lod2.spz  | Bin 0 -> 1083756 bytes
 public/assets/splats/demo_splat_lod3.spz  | Bin 0 -> 549271 bytes
 public/assets/splats/demo_splat_lods.json |  58 +++++++
 public/data/engine_lab.json               |  33 +++-
 public/engine-lab.html                    |  33 +++-
 public/js/splat.js                        |   4 +
 public/js/spz.js                          | 112 +++++++++++++
 skills/spz_lod.py                         | 252 ++++++++++++++++++++++++++++++
 14 files changed, 505 insertions(+), 5 deletions(-)
b035d50 splat: bake at photographic density and publish the sharpness number
 data/selftest_rooms_db.json         |   2 +-
 docs/19_reconstruction_parity.md    |  98 ++++++++++++++++++++++++++++++++++++
 public/assets/splats/demo_splat.ply | Bin 17826208 -> 35652000 bytes
 public/data/engine_lab.json         |   3 +-
 skills/bake_splat.py                |  21 +++++++-
 skills/make_demo_splat.py           |   5 +-
 6 files changed, 125 insertions(+), 4 deletions(-)
11827a4 labs/vq11: the photograph stays authoritative inside the measured walk budget
 artifacts/live-engine-lab.png     | Bin 0 -> 2419208 bytes
 public/labs/engine-v1/app.js      | 206 ++++++++++++
 public/labs/engine-v1/index.html  |  54 ++++
 public/labs/engine-v1/moradi.html | 647 ++++++++++++++++++++++++++++++++++++++
 public/labs/engine-v1/vq11.html   |  92 ++++++
 public/labs/engine-v1/vq11.js     | 493 +++++++++++++++++++++++++++++
 6 files changed, 1492 insertions(+)
e610778 lab: fix the panorama path and guard it, so mode 1 renders the photo sharply
 artifacts/holefill-at1m2.png  | Bin 0 -> 2588293 bytes
 artifacts/holefill-photo.png  | Bin 0 -> 66106 bytes
 artifacts/holefill-photo2.png | Bin 0 -> 2419208 bytes
 public/engine-lab.html        |  16 ++++++++++++----
 4 files changed, 12 insertions(+), 4 deletions(-)
8e25c11 engine: hole-fill composite — the photo stays sharp, splats fill only the holes
 MEMORY_STATE.json                |   7 +-
 artifacts/holefill-at0.png       | Bin 0 -> 147625 bytes
 public/data/demo_splat_depth.bin | Bin 0 -> 294916 bytes
 public/engine-lab.html           | 175 +++++++++++++++++++++++++++------------
 public/js/holefill.js            | 108 ++++++++++++++++++++++++
 public/js/splat.js               |  26 +++++-
 skills/make_demo_splat.py        |  11 +++
 7 files changed, 269 insertions(+), 58 deletions(-)
279dd32 deploy: additive mirror publish (never wipe labs/ or the owner's captured assets)
 MEMORY_STATE.json          |   5 +-
 scripts/deploy_gh_pages.sh | 141 ++++++++++++++++++++++++++++++---------------
 2 files changed, 97 insertions(+), 49 deletions(-)
af3635f engine: real EWA splat renderer with counting-sort ordering
 MEMORY_STATE.json                      |   5 +-
 artifacts/engine-lab-ewa1.png          | Bin 0 -> 2511883 bytes
 artifacts/engine-lab-ewa2.png          | Bin 0 -> 5210893 bytes
 artifacts/engine-lab-ewa3.png          | Bin 0 -> 4192966 bytes
 artifacts/engine-lab-ewa4.png          | Bin 0 -> 2927091 bytes
 public/assets/panoramas/demo_splat.jpg | Bin 229593 -> 37840 bytes
 public/assets/splats/demo_splat.ply    | Bin 17826208 -> 17826208 bytes
 public/engine-lab.html                 |  12 +-
 public/js/splat.js                     | 280 ++++++++++++++++++++++++++-------
 skills/bake_splat.py                   |   7 +-
 skills/make_demo_splat.py              |  40 ++++-
 11 files changed, 274 insertions(+), 70 deletions(-)
4378721 engine: engine-lab page to test splat + metric collision, solid-disc splats
 artifacts/engine-lab-splat.png  | Bin 0 -> 4501056 bytes
 artifacts/engine-lab-splat2.png | Bin 0 -> 4501056 bytes
 artifacts/engine-lab-splat3.png | Bin 0 -> 4051907 bytes
 artifacts/engine-lab-splat4.png | Bin 0 -> 838302 bytes
 public/data/engine_lab.json     | 173 ++++++++++++++++++++++++++++++++++++
 public/engine-lab.html          | 191 ++++++++++++++++++++++++++++++++++++++++
 public/js/splat.js              |  11 ++-
 7 files changed, 372 insertions(+), 3 deletions(-)
8fc9e2e engine: Marble-parity bake — 3DGS splat, walk budget, splat viewer
 MEMORY_STATE.json                      |    5 +-
 data/depth/demo_splat.npy              |  Bin 0 -> 4194432 bytes
 data/engine.json                       |    2 +-
 data/selftest_rooms_db.json            | 1786 ++++++++++++++++++++++++++++++++
 docs/18-marble-parity.md               |   96 ++
 public/assets/panoramas/demo_splat.jpg |  Bin 0 -> 229593 bytes
 public/assets/splats/demo_splat.ply    |  Bin 0 -> 17826208 bytes
 public/js/main.js                      |    7 +-
 public/js/room.js                      |   38 +
 public/js/splat.js                     |  124 +++
 skills/bake_splat.py                   |  259 +++++
 skills/make_demo_splat.py              |  136 +++
 skills/panodrome_engine.py             |    7 +
 skills/walk_budget.py                  |  175 ++++
 14 files changed, 2631 insertions(+), 4 deletions(-)
84a5356 docs: engine decision — two outputs, three lanes, capability ladder, walk budget
 MEMORY_STATE.json          |   7 +-
 docs/17-engine-decision.md | 178 +++++++++++++++++++++++++++++++++++++++++++++
 2 files changed, 182 insertions(+), 3 deletions(-)
66e95f3 engine: one entry point (walkable-truth/1.0.0) + polygon collision in the runtime
 MEMORY_STATE.json          |   5 +-
 README.md                  |  17 ++
 data/engine.json           |  15 ++
 docs/16-engine.md          | 166 ++++++++++++++
 public/js/collider.js      |  94 +++++++-
 skills/panodrome_engine.py | 523 +++++++++++++++++++++++++++++++++++++++++++++
 6 files changed, 810 insertions(+), 10 deletions(-)
1676975 engine: walkable truth engine v1 — metric ERP depth measured into a collidable room layout
 MEMORY_STATE.json                  | 269 +++++------
 docs/15-walkable-truth-engine.md   | 264 +++++++++++
 skills/walkable_layout_fit.py      | 946 +++++++++++++++++++++++++++++++++++++
 skills/walkable_layout_selftest.py | 266 +++++++++++
 4 files changed, 1611 insertions(+), 134 deletions(-)
80aa158 purge: cartoon GLBs removed from site + clean zero-warp 0eba439 baseline restored + radar ported from 6b1b51e (hidden-radar bug fixed: now visible in showHud) — smoke 20/20 ALL GREEN
 MEMORY_STATE.json                                  |    6 +-
 data/rooms_db.json                                 | 1472 ++++----------------
 docs/14-github-opensource-360-3d-survey.md         |    9 +-
 docs/rd-artifacts/survey/qa_radar_villa.jpg        |  Bin 0 -> 874172 bytes
 docs/rd-artifacts/truewalk/qa21_ballroom_door.jpg  |  Bin 1077777 -> 0 bytes
 docs/rd-artifacts/truewalk/qa21_cabin_bed.jpg      |  Bin 832045 -> 0 bytes
 docs/rd-artifacts/truewalk/qa21_cabin_ceiling.jpg  |  Bin 758860 -> 0 bytes
 .../rd-artifacts/truewalk/qa21_cabin_dollhouse.jpg |  Bin 965959 -> 0 bytes
 docs/rd-artifacts/truewalk/qa21_cabin_seam.jpg     |  Bin 782075 -> 0 bytes
 docs/rd-artifacts/truewalk/qa21_cabin_seam_ref.jpg |  Bin 785820 -> 0 bytes
 .../truewalk/qa_dollhouse_anniversary_lounge.jpg   |  Bin 977426 -> 0 bytes
 .../truewalk/qa_dollhouse_ballroom.jpg             |  Bin 886891 -> 0 bytes
 docs/rd-artifacts/truewalk/qa_dollhouse_cabin.jpg  |  Bin 1174028 -> 0 bytes
 .../truewalk/qa_dollhouse_modern_3d_villa.jpg      |  Bin 812441 -> 0 bytes
 .../truewalk/qa_walk_anniversary_lounge.jpg        |  Bin 890659 -> 0 bytes
 docs/rd-artifacts/truewalk/qa_walk_ballroom.jpg    |  Bin 1126603 -> 0 bytes
 docs/rd-artifacts/truewalk/qa_walk_cabin.jpg       |  Bin 815227 -> 0 bytes
 .../truewalk/qa_walk_modern_3d_villa.jpg           |  Bin 880316 -> 0 bytes
 docs/rd-artifacts/truewalk/vlm_qa21_cabin_bed.json |    6 -
 .../truewalk/vlm_qa21_cabin_dollhouse.json         |    6 -
 .../vlm_qa_dollhouse_anniversary_lounge.json       |    6 -
 .../truewalk/vlm_qa_dollhouse_ballroom.json        |    6 -
 .../truewalk/vlm_qa_dollhouse_cabin.json           |    6 -
 .../truewalk/vlm_qa_dollhouse_modern_3d_villa.json |    6 -
 .../truewalk/vlm_qa_walk_anniversary_lounge.json   |    6 -
 .../truewalk/vlm_qa_walk_ballroom.json             |    6 -
 docs/rd-artifacts/truewalk/vlm_qa_walk_cabin.json  |    6 -
 .../truewalk/vlm_qa_walk_modern_3d_villa.json      |    6 -
 public/assets/preview/modern_3d_villa.jpg          |  Bin 124219 -> 128525 bytes
 public/assets/true3d/anniversary_lounge.glb        |  Bin 128644 -> 0 bytes
 public/assets/true3d/art_studio.glb                |  Bin 53684 -> 0 bytes
 public/assets/true3d/ballroom.glb                  |  Bin 150384 -> 0 bytes
 public/assets/true3d/cabin.glb                     |  Bin 65044 -> 0 bytes
 public/assets/true3d/castle_zavelstein_cellar.glb  |  Bin 126412 -> 0 bytes
 public/assets/true3d/comfy_cafe.glb                |  Bin 114800 -> 0 bytes
 public/assets/true3d/large_corridor.glb            |  Bin 45808 -> 0 bytes
 public/assets/true3d/leipzig_festsaal.glb          |  Bin 133004 -> 0 bytes
 public/assets/true3d/mats/art_classic1.jpg         |  Bin 10536 -> 0 bytes
 public/assets/true3d/mats/art_classic2.jpg         |  Bin 5675 -> 0 bytes
 public/assets/true3d/mats/art_field.jpg            |  Bin 18369 -> 0 bytes
 public/assets/true3d/mats/art_landscape.jpg        |  Bin 13775 -> 0 bytes
 public/assets/true3d/mats/art_line.jpg             |  Bin 21204 -> 0 bytes
 public/assets/true3d/mats/boucle.jpg               |  Bin 25957 -> 0 bytes
 public/assets/true3d/mats/boucleL.jpg              |  Bin 25916 -> 0 bytes
 public/assets/true3d/mats/brick.jpg                |  Bin 42732 -> 0 bytes
 public/assets/true3d/mats/calacatta.jpg            |  Bin 35881 -> 0 bytes
 public/assets/true3d/mats/cream_gold.jpg           |  Bin 18578 -> 0 bytes
 public/assets/true3d/mats/curtain.jpg              |  Bin 17389 -> 0 bytes
 public/assets/true3d/mats/duvet.jpg                |  Bin 20474 -> 0 bytes
 public/assets/true3d/mats/fabric_ochre.jpg         |  Bin 37730 -> 0 bytes
 public/assets/true3d/mats/foliage.jpg              |  Bin 35746 -> 0 bytes
 public/assets/true3d/mats/grass.jpg                |  Bin 35459 -> 0 bytes
 public/assets/true3d/mats/gravel.jpg               |  Bin 29945 -> 0 bytes
 public/assets/true3d/mats/hedge.jpg                |  Bin 39202 -> 0 bytes
 public/assets/true3d/mats/herringbone.jpg          |  Bin 46698 -> 0 bytes
 public/assets/true3d/mats/marble_black.jpg         |  Bin 30907 -> 0 bytes
 public/assets/true3d/mats/microcement.jpg          |  Bin 18687 -> 0 bytes
 public/assets/true3d/mats/oak.jpg                  |  Bin 35557 -> 0 bytes
 public/assets/true3d/mats/palette.json             |  397 ------
 public/assets/true3d/mats/parquet_dark.jpg         |  Bin 33097 -> 0 bytes
 public/assets/true3d/mats/plaster.jpg              |  Bin 18695 -> 0 bytes
 public/assets/true3d/mats/plaster_warm.jpg         |  Bin 18638 -> 0 bytes
 public/assets/true3d/mats/rug_classic.jpg          |  Bin 49454 -> 0 bytes
 public/assets/true3d/mats/rug_villa.jpg            |  Bin 34206 -> 0 bytes
 public/assets/true3d/mats/stonefloor.jpg           |  Bin 24116 -> 0 bytes
 public/assets/true3d/mats/terrazzo.jpg             |  Bin 26597 -> 0 bytes
 public/assets/true3d/mats/tiles_stove.jpg          |  Bin 44134 -> 0 bytes
 public/assets/true3d/mats/timber.jpg               |  Bin 33906 -> 0 bytes
 public/assets/true3d/mats/travertine.jpg           |  Bin 28691 -> 0 bytes
 public/assets/true3d/mats/velvet_green.jpg         |  Bin 36181 -> 0 bytes
 public/assets/true3d/mats/walnut.jpg               |  Bin 31520 -> 0 bytes
 public/assets/true3d/modern_3d_villa.glb           |  Bin 103896 -> 3433952 bytes
 public/assets/true3d/quadrangle_sunny.glb          |  Bin 59028 -> 0 bytes
 public/assets/true3d/school_hall.glb               |  Bin 97316 -> 0 bytes
 public/css/style.css                               |   32 +-
 public/data/rooms_db.json                          | 1472 ++++----------------
 public/index.html                                  |   13 +-
 public/js/collider.js                              |   23 +-
 public/js/controls.js                              |  284 ++--
 public/js/dollhouse.js                             |  226 ---
 public/js/hud.js                                   |   50 +-
 public/js/i18n.js                                  |   33 +-
 public/js/main.js                                  |  621 +++------
 public/js/materials.js                             |  167 ---
 public/js/room.js                                  |  185 ++-
 scripts/master_e2e.sh                              |  704 ----------
 scripts/purge_smoke.sh                             |   17 +
 skills/build_all_3d_rooms.py                       |  835 -----------
 skills/true3d_lib.py                               |  992 -------------
 89 files changed, 1013 insertions(+), 6585 deletions(-)
b981619 survey: cartoon purge LIVE-VERIFIED (14/14 smoke, cartoon GLBs 404) + docs/14 open-source 360-3D survey (GitHub/HF/Marble) with live CPU engine test (DAV2->3DGS 6.35s) + spz 30x compression proof
 MEMORY_STATE.json                                  |   30 +-
 docs/14-github-opensource-360-3d-survey.md         |  195 +++
 docs/rd-artifacts/survey/cabin_center.jpg          |  Bin 0 -> 303229 bytes
 docs/rd-artifacts/survey/cabin_offset_1p3m.jpg     |  Bin 0 -> 274415 bytes
 docs/rd-artifacts/survey/cabin_splat.ply           |  Bin 0 -> 32824083 bytes
 docs/rd-artifacts/survey/cpu_splat_test.json       |   23 +
 docs/rd-artifacts/survey/github_repos.json         | 1597 ++++++++++++++++++++
 docs/rd-artifacts/survey/github_round2.json        | 1236 +++++++++++++++
 docs/rd-artifacts/survey/hf_spaces.json            |  892 +++++++++++
 .../raw/apple-aiml-research_ml-sharp_main_LICENSE  |   47 +
 ...apple-aiml-research_ml-sharp_main_LICENSE_MODEL |   88 ++
 .../survey/raw/cedarconnor_SPAG4d_main_LICENSE     |    1 +
 .../mkkellogg_GaussianSplats3D_main_package.json   |   78 +
 ..._three.js_dev_examples_jsm_loaders_SPZLoader.js |  563 +++++++
 docs/rd-artifacts/survey/raw/sharp_pyproject.toml  |   69 +
 docs/rd-artifacts/survey/raw/sharp_req.txt         |  172 +++
 docs/rd-artifacts/survey/raw/spark_npm.json        |    1 +
 .../survey/raw/sparkjsdev_spark_main_package.json  |   76 +
 docs/rd-artifacts/survey/space_probes.json         |   29 +
 docs/rd-artifacts/survey/space_probes2.json        |   24 +
 docs/rd-artifacts/survey/space_probes3.json        |   11 +
 docs/rd-artifacts/survey/space_probes4.json        |    4 +
 scripts/purge_smoke.sh                             |   91 ++
 scripts/rd_pano_to_splat.py                        |  147 ++
 scripts/rd_probe_spaces.py                         |   84 +
 scripts/rd_probe_spaces2.py                        |   71 +
 scripts/rd_probe_spaces3.py                        |   72 +
 scripts/rd_survey_github.py                        |  179 +++
 scripts/rd_survey_github2.py                       |  121 ++
 scripts/rd_survey_hf.py                            |   93 ++
 30 files changed, 5981 insertions(+), 13 deletions(-)
6b1b51e stage2.1 TRUE-WALK EVERYWHERE (owner master upgrade: kill the fake FOV zoom) — ALL 134 E2E CHECKS GREEN
 .cursorrules                                       |    56 +
 .gitignore                                         |    12 +
 AGENT_BOOT.md                                      |    19 +
 CLAUDE.md                                          |   102 +
 MEMORY_STATE.json                                  |   132 +
 README.md                                          |    85 +
 data/rooms_db.json                                 |  2501 +
 data/sources.csv                                   |    81 +
 data/vision_overrides.json                         |    68 +
 docs/00-source-chat-gemini.md                      |   570 +
 docs/01-vision.md                                  |    47 +
 docs/02-pillars.md                                 |    57 +
 docs/03-ux-ui.md                                   |    36 +
 docs/04-monetization.md                            |    24 +
 docs/05-agent-architecture.md                      |    92 +
 docs/06-roadmap.md                                 |    44 +
 docs/07-tech-notes.md                              |    47 +
 docs/08-prototype-prompt.md                        |    78 +
 docs/09-open-questions.md                          |    25 +
 docs/10-content-sources.md                         |   131 +
 docs/11-naming-and-domain.md                       |    89 +
 docs/12-ai-360-to-3d-rd.md                         |   275 +
 docs/13-gemini-3d-engine-v2.md                     |   129 +
 docs/rd-artifacts/ai_router_probe.json             |   153 +
 docs/rd-artifacts/depth_vis.png                    |   Bin 0 -> 418516 bytes
 docs/rd-artifacts/hunyuan_sofa_render.png          |   Bin 0 -> 882995 bytes
 docs/rd-artifacts/layered_metrics.json             |    93 +
 docs/rd-artifacts/persp_sofa_left.jpg              |   Bin 0 -> 80026 bytes
 docs/rd-artifacts/render_offset_layered.png        |   Bin 0 -> 793530 bytes
 docs/rd-artifacts/render_offset_naive.png          |   Bin 0 -> 783649 bytes
 docs/rd-artifacts/render_origin_layered.png        |   Bin 0 -> 742938 bytes
 docs/rd-artifacts/render_pano_reference.png        |   Bin 0 -> 650535 bytes
 docs/rd-artifacts/stage16/stage16_mobile.jpg       |   Bin 0 -> 48838 bytes
 .../rd-artifacts/stage16/stage16_spawn_desktop.jpg |   Bin 0 -> 123680 bytes
 .../stage16/stage16_vlm_clean_viewB.jpg            |   Bin 0 -> 122878 bytes
 .../stage16/stage16_vlm_volume3d_viewA.jpg         |   Bin 0 -> 126598 bytes
 docs/rd-artifacts/stage161/furniture_volumes.json  |   126 +
 docs/rd-artifacts/stage161/gemini_consult.json     |    47 +
 docs/rd-artifacts/stage161/qa_anniv_spawn.jpg      |   Bin 0 -> 378388 bytes
 docs/rd-artifacts/stage161/qa_anniv_spawn.json     |    11 +
 docs/rd-artifacts/stage161/qa_anniv_walked.jpg     |   Bin 0 -> 403089 bytes
 docs/rd-artifacts/stage161/qa_anniv_walked.json    |    11 +
 docs/rd-artifacts/stage161/qa_ballroom_door.jpg    |   Bin 0 -> 917697 bytes
 docs/rd-artifacts/stage161/qa_ballroom_door.json   |    12 +
 .../stage161/qa_ballroom_door_identity.jpg         |   Bin 0 -> 1064568 bytes
 docs/rd-artifacts/stage161/qa_cabin_spawn.jpg      |   Bin 0 -> 321105 bytes
 docs/rd-artifacts/stage161/qa_cabin_spawn.json     |    11 +
 docs/rd-artifacts/stage161/qa_cabin_walked.jpg     |   Bin 0 -> 314854 bytes
 docs/rd-artifacts/stage161/qa_cabin_walked.json    |    11 +
 docs/rd-artifacts/stage161/relief_sanity.png       |   Bin 0 -> 142272 bytes
 docs/rd-artifacts/stage161_relief_report.json      |   209 +
 docs/rd-artifacts/stage162_collider_audit.json     |   257 +
 docs/rd-artifacts/stage162_deshear_report.json     |   411 +
 docs/rd-artifacts/stage162_stitch_report.json      |   111 +
 docs/rd-artifacts/stage16_convert_report.json      |   931 +
 docs/rd-artifacts/true3d/textures/art_field.png    |   Bin 0 -> 421993 bytes
 docs/rd-artifacts/true3d/textures/art_line.png     |   Bin 0 -> 379450 bytes
 docs/rd-artifacts/true3d/textures/boucle.png       |   Bin 0 -> 227617 bytes
 docs/rd-artifacts/true3d/textures/boucle_light.png |   Bin 0 -> 227122 bytes
 docs/rd-artifacts/true3d/textures/oak_dark.png     |   Bin 0 -> 248435 bytes
 docs/rd-artifacts/true3d/textures/oak_planks.png   |   Bin 0 -> 917987 bytes
 docs/rd-artifacts/true3d/textures/plaster.png      |   Bin 0 -> 209972 bytes
 docs/rd-artifacts/true3d/textures/rug.png          |   Bin 0 -> 454196 bytes
 docs/rd-artifacts/true3d/textures/travertine.png   |   Bin 0 -> 242157 bytes
 docs/rd-artifacts/true3d/villa_room.json           |   209 +
 docs/rd-artifacts/truewalk/qa21_ballroom_door.jpg  |   Bin 0 -> 1077777 bytes
 docs/rd-artifacts/truewalk/qa21_cabin_bed.jpg      |   Bin 0 -> 832045 bytes
 docs/rd-artifacts/truewalk/qa21_cabin_ceiling.jpg  |   Bin 0 -> 758860 bytes
 .../rd-artifacts/truewalk/qa21_cabin_dollhouse.jpg |   Bin 0 -> 965959 bytes
 docs/rd-artifacts/truewalk/qa21_cabin_seam.jpg     |   Bin 0 -> 782075 bytes
 docs/rd-artifacts/truewalk/qa21_cabin_seam_ref.jpg |   Bin 0 -> 785820 bytes
 .../truewalk/qa_dollhouse_anniversary_lounge.jpg   |   Bin 0 -> 977426 bytes
 .../truewalk/qa_dollhouse_ballroom.jpg             |   Bin 0 -> 886891 bytes
 docs/rd-artifacts/truewalk/qa_dollhouse_cabin.jpg  |   Bin 0 -> 1174028 bytes
 .../truewalk/qa_dollhouse_modern_3d_villa.jpg      |   Bin 0 -> 812441 bytes
 .../truewalk/qa_walk_anniversary_lounge.jpg        |   Bin 0 -> 890659 bytes
 docs/rd-artifacts/truewalk/qa_walk_ballroom.jpg    |   Bin 0 -> 1126603 bytes
 docs/rd-artifacts/truewalk/qa_walk_cabin.jpg       |   Bin 0 -> 815227 bytes
 .../truewalk/qa_walk_modern_3d_villa.jpg           |   Bin 0 -> 880316 bytes
 docs/rd-artifacts/truewalk/vlm_qa21_cabin_bed.json |     6 +
 .../truewalk/vlm_qa21_cabin_dollhouse.json         |     6 +
 .../vlm_qa_dollhouse_anniversary_lounge.json       |     6 +
 .../truewalk/vlm_qa_dollhouse_ballroom.json        |     6 +
 .../truewalk/vlm_qa_dollhouse_cabin.json           |     6 +
 .../truewalk/vlm_qa_dollhouse_modern_3d_villa.json |     6 +
 .../truewalk/vlm_qa_walk_anniversary_lounge.json   |     6 +
 .../truewalk/vlm_qa_walk_ballroom.json             |     6 +
 docs/rd-artifacts/truewalk/vlm_qa_walk_cabin.json  |     6 +
 .../truewalk/vlm_qa_walk_modern_3d_villa.json      |     6 +
 .../zerowarp/LIVE_ballroom_door_mobile.jpg         |   Bin 0 -> 1011710 bytes
 .../zerowarp/LIVE_cabin_bed_mobile.jpg             |   Bin 0 -> 783034 bytes
 .../zerowarp/LIVE_cabin_ceiling_mobile.jpg         |   Bin 0 -> 696529 bytes
 docs/rd-artifacts/zerowarp/LIVE_villa_mobile.jpg   |   Bin 0 -> 967446 bytes
 .../zerowarp/LIVE_villa_walk_mobile.jpg            |   Bin 0 -> 1033597 bytes
 docs/rd-artifacts/zerowarp/qa_ballroom_door.jpg    |   Bin 0 -> 1019250 bytes
 docs/rd-artifacts/zerowarp/qa_cabin_bed.jpg        |   Bin 0 -> 792972 bytes
 docs/rd-artifacts/zerowarp/qa_cabin_ceiling.jpg    |   Bin 0 -> 711848 bytes
 docs/rd-artifacts/zerowarp/qa_cabin_seam.jpg       |   Bin 0 -> 748964 bytes
 docs/rd-artifacts/zerowarp/qa_cabin_seam_ref.jpg   |   Bin 0 -> 752109 bytes
 docs/rd-artifacts/zerowarp/qa_villa_spawn.jpg      |   Bin 0 -> 978800 bytes
 docs/rd-artifacts/zerowarp/qa_villa_walk.jpg       |   Bin 0 -> 564967 bytes
 .../zerowarp/vlm_qa_ballroom_door.json             |     7 +
 docs/rd-artifacts/zerowarp/vlm_qa_cabin_bed.json   |     7 +
 .../zerowarp/vlm_qa_cabin_ceiling.json             |     7 +
 docs/rd-artifacts/zerowarp/vlm_qa_villa_walk.json  |     7 +
 public/assets/panoramas/anniversary_lounge.jpg     |   Bin 0 -> 1471630 bytes
 public/assets/panoramas/art_studio.jpg             |   Bin 0 -> 1829608 bytes
 public/assets/panoramas/ballroom.jpg               |   Bin 0 -> 1685041 bytes
 public/assets/panoramas/cabin.jpg                  |   Bin 0 -> 967909 bytes
 .../assets/panoramas/castle_zavelstein_cellar.jpg  |   Bin 0 -> 2246879 bytes
 public/assets/panoramas/comfy_cafe.jpg             |   Bin 0 -> 1018252 bytes
 public/assets/panoramas/large_corridor.jpg         |   Bin 0 -> 1448942 bytes
 public/assets/panoramas/leipzig_festsaal.jpg       |   Bin 0 -> 1790431 bytes
 public/assets/panoramas/quadrangle_sunny.jpg       |   Bin 0 -> 2193108 bytes
 public/assets/panoramas/school_hall.jpg            |   Bin 0 -> 1539521 bytes
 public/assets/preview/anniversary_lounge.jpg       |   Bin 0 -> 64289 bytes
 public/assets/preview/art_studio.jpg               |   Bin 0 -> 74823 bytes
 public/assets/preview/ballroom.jpg                 |   Bin 0 -> 75204 bytes
 public/assets/preview/cabin.jpg                    |   Bin 0 -> 56344 bytes
 public/assets/preview/castle_zavelstein_cellar.jpg |   Bin 0 -> 94675 bytes
 public/assets/preview/comfy_cafe.jpg               |   Bin 0 -> 57822 bytes
 public/assets/preview/large_corridor.jpg           |   Bin 0 -> 78953 bytes
 public/assets/preview/leipzig_festsaal.jpg         |   Bin 0 -> 106707 bytes
 public/assets/preview/modern_3d_villa.jpg          |   Bin 0 -> 124219 bytes
 public/assets/preview/quadrangle_sunny.jpg         |   Bin 0 -> 70365 bytes
 public/assets/preview/school_hall.jpg              |   Bin 0 -> 89429 bytes
 public/assets/true3d/anniversary_lounge.glb        |   Bin 0 -> 128644 bytes
 public/assets/true3d/art_studio.glb                |   Bin 0 -> 53684 bytes
 public/assets/true3d/ballroom.glb                  |   Bin 0 -> 150384 bytes
 public/assets/true3d/cabin.glb                     |   Bin 0 -> 65044 bytes
 public/assets/true3d/castle_zavelstein_cellar.glb  |   Bin 0 -> 126412 bytes
 public/assets/true3d/comfy_cafe.glb                |   Bin 0 -> 114800 bytes
 public/assets/true3d/large_corridor.glb            |   Bin 0 -> 45808 bytes
 public/assets/true3d/leipzig_festsaal.glb          |   Bin 0 -> 133004 bytes
 public/assets/true3d/mats/art_classic1.jpg         |   Bin 0 -> 10536 bytes
 public/assets/true3d/mats/art_classic2.jpg         |   Bin 0 -> 5675 bytes
 public/assets/true3d/mats/art_field.jpg            |   Bin 0 -> 18369 bytes
 public/assets/true3d/mats/art_landscape.jpg        |   Bin 0 -> 13775 bytes
 public/assets/true3d/mats/art_line.jpg             |   Bin 0 -> 21204 bytes
 public/assets/true3d/mats/boucle.jpg               |   Bin 0 -> 25957 bytes
 public/assets/true3d/mats/boucleL.jpg              |   Bin 0 -> 25916 bytes
 public/assets/true3d/mats/brick.jpg                |   Bin 0 -> 42732 bytes
 public/assets/true3d/mats/calacatta.jpg            |   Bin 0 -> 35881 bytes
 public/assets/true3d/mats/cream_gold.jpg           |   Bin 0 -> 18578 bytes
 public/assets/true3d/mats/curtain.jpg              |   Bin 0 -> 17389 bytes
 public/assets/true3d/mats/duvet.jpg                |   Bin 0 -> 20474 bytes
 public/assets/true3d/mats/fabric_ochre.jpg         |   Bin 0 -> 37730 bytes
 public/assets/true3d/mats/foliage.jpg              |   Bin 0 -> 35746 bytes
 public/assets/true3d/mats/grass.jpg                |   Bin 0 -> 35459 bytes
 public/assets/true3d/mats/gravel.jpg               |   Bin 0 -> 29945 bytes
 public/assets/true3d/mats/hedge.jpg                |   Bin 0 -> 39202 bytes
 public/assets/true3d/mats/herringbone.jpg          |   Bin 0 -> 46698 bytes
 public/assets/true3d/mats/marble_black.jpg         |   Bin 0 -> 30907 bytes
 public/assets/true3d/mats/microcement.jpg          |   Bin 0 -> 18687 bytes
 public/assets/true3d/mats/oak.jpg                  |   Bin 0 -> 35557 bytes
 public/assets/true3d/mats/palette.json             |   397 +
 public/assets/true3d/mats/parquet_dark.jpg         |   Bin 0 -> 33097 bytes
 public/assets/true3d/mats/plaster.jpg              |   Bin 0 -> 18695 bytes
 public/assets/true3d/mats/plaster_warm.jpg         |   Bin 0 -> 18638 bytes
 public/assets/true3d/mats/rug_classic.jpg          |   Bin 0 -> 49454 bytes
 public/assets/true3d/mats/rug_villa.jpg            |   Bin 0 -> 34206 bytes
 public/assets/true3d/mats/stonefloor.jpg           |   Bin 0 -> 24116 bytes
 public/assets/true3d/mats/terrazzo.jpg             |   Bin 0 -> 26597 bytes
 public/assets/true3d/mats/tiles_stove.jpg          |   Bin 0 -> 44134 bytes
 public/assets/true3d/mats/timber.jpg               |   Bin 0 -> 33906 bytes
 public/assets/true3d/mats/travertine.jpg           |   Bin 0 -> 28691 bytes
 public/assets/true3d/mats/velvet_green.jpg         |   Bin 0 -> 36181 bytes
 public/assets/true3d/mats/walnut.jpg               |   Bin 0 -> 31520 bytes
 public/assets/true3d/modern_3d_villa.glb           |   Bin 0 -> 103896 bytes
 public/assets/true3d/quadrangle_sunny.glb          |   Bin 0 -> 59028 bytes
 public/assets/true3d/school_hall.glb               |   Bin 0 -> 97316 bytes
 public/css/style.css                               |   656 +
 public/data/rooms_db.json                          |  2501 +
 public/index.html                                  |   145 +
 public/js/audio.js                                 |   291 +
 public/js/collider.js                              |   550 +
 public/js/controls.js                              |   448 +
 public/js/dollhouse.js                             |   226 +
 public/js/hud.js                                   |   350 +
 public/js/i18n.js                                  |   138 +
 public/js/main.js                                  |   747 +
 public/js/materials.js                             |   167 +
 public/js/portals.js                               |   192 +
 public/js/radar.js                                 |   161 +
 public/js/room.js                                  |   279 +
 public/vendor/BufferGeometryUtils-0.160.0.js       |  1375 +
 public/vendor/GLTFLoader-0.160.0.js                |  4663 ++
 public/vendor/gsap-3.12.5.min.js                   |    11 +
 public/vendor/three-0.160.0.module.js              | 53044 +++++++++++++++++++
 scripts/cf_deploy_gateway.sh                       |    69 +
 scripts/cf_gateway_worker.js                       |   124 +
 scripts/db_assemble.py                             |   324 +
 scripts/deploy_gh_pages.sh                         |    87 +
 scripts/diff_grid.py                               |    39 +
 scripts/identity_diff.py                           |   194 +
 scripts/master_e2e.sh                              |   704 +
 scripts/patch_router_a.py                          |   189 +
 scripts/patch_router_b.py                          |   189 +
 scripts/portal_calibrate.py                        |   123 +
 scripts/publish_phase1.sh                          |    83 +
 scripts/push_and_deploy.sh                         |    31 +
 scripts/rd_remote_spaces.py                        |   116 +
 scripts/stage161_furniture_volumes.py              |   136 +
 scripts/stage161_gemini_consult.py                 |    75 +
 skills/ai_router.py                                |   987 +
 skills/build_all_3d_rooms.py                       |   835 +
 skills/build_true_3d_room.py                       |   572 +
 skills/ingest_polyhaven.py                         |   627 +
 skills/multi_source_ingest.py                      |   431 +
 skills/parse_vision.py                             |    62 +
 skills/stage15_curate.py                           |   241 +
 skills/stage15_restore_assets.py                   |    83 +
 skills/stage161_collider_audit.py                  |   265 +
 skills/stage1_curate.py                            |   143 +
 skills/stage1_door_crops.py                        |    71 +
 skills/true3d_lib.py                               |   992 +
 skills/vision_hotspots.py                          |   258 +
 skills/vision_portal_detect.sh                     |    15 +
 218 files changed, 81797 insertions(+)
```
