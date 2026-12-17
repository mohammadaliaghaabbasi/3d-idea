import { chromium } from "../../.qa-tools/node_modules/playwright/index.mjs";
import { mkdir, writeFile } from "node:fs/promises";

const baseURL = process.env.PANODROME_QA_URL || "http://127.0.0.1:4173/labs/engine-v1/index.html?scene=cabin&pano=1&blend=0&safeR=1.3";
await mkdir("artifacts/engine-lab", { recursive: true });
const browser = await chromium.launch({ headless: true, args: ["--use-gl=angle", "--use-angle=swiftshader"] });
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1 });
  const errors = [];
  page.on("pageerror", error => errors.push(error.stack || String(error)));
  page.on("console", msg => { if (msg.type() === "error") errors.push(msg.text()); });
  await page.goto(baseURL, { waitUntil: "domcontentloaded", timeout: 30000 });
  await page.waitForFunction(() => window.__lab?.ready === true, { timeout: 60000 });
  await page.waitForFunction(() => {
    const s = window.__lab?.stats?.();
    return !!s && s.spzLoadMs !== null;
  }, { timeout: 120000 });
  const before = await page.evaluate(() => window.__lab.stats());
  if (!before.collision || !before.insideWalkable || before.roomId !== "cabin") {
    throw new Error("Engine lab did not initialize the cabin metric collision world: " + JSON.stringify(before));
  }
  if (before.obstacleCount !== 5 || before.wallEdgeCount < 3) {
    throw new Error("Expected cabin walls and five obstacle proxies: " + JSON.stringify(before));
  }

  await page.keyboard.down("w");
  await page.waitForTimeout(1400);
  await page.keyboard.up("w");
  await page.waitForTimeout(250);
  const after = await page.evaluate(() => window.__lab.stats());
  if (!after.insideWalkable || after.errors !== 0 || errors.length) {
    throw new Error("Runtime error or player escaped walkable room: " + JSON.stringify({ after, errors }));
  }
  if (after.offset <= before.offset + 0.05) {
    throw new Error("Keyboard movement did not advance the player: " + JSON.stringify({ before, after }));
  }
  // The cabin sofa collider lies directly in the initial +X walking line.
  // A collision response must prevent the player from passing through it.
  if (after.pos[0] > 0.55) {
    throw new Error("Player crossed the cabin sofa collision proxy: " + JSON.stringify(after));
  }
  await page.screenshot({ path: "artifacts/engine-lab/engine-lab-cabin.png", fullPage: true });
  const result = { status: "passed", before, after, browserErrors: errors };
  await writeFile("artifacts/engine-lab/engine-lab-result.json", JSON.stringify(result, null, 2));
  process.stdout.write(JSON.stringify(result, null, 2) + "\n");
} finally {
  await browser.close();
}
