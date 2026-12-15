import { chromium } from "../../.qa-tools/node_modules/playwright/index.mjs";
import { mkdir, writeFile } from "node:fs/promises";

const baseURL = process.env.PANODROME_QA_URL || "http://127.0.0.1:4173/qa/golden-room.html";
await mkdir("artifacts", { recursive: true });
const browser = await chromium.launch({ headless: true, args: ["--use-gl=angle", "--use-angle=swiftshader"] });
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1 });
  page.on("pageerror", error => process.stderr.write("[browser page error] " + error.stack + "\n"));
  await page.goto(baseURL, { waitUntil: "domcontentloaded", timeout: 30000 });
  await page.waitForFunction(() => window.__goldenTest?.status === "passed" || window.__goldenTest?.status === "failed", { timeout: 120000 });
  const result = await page.evaluate(() => window.__goldenTest);
  await page.screenshot({ path: "artifacts/golden-room.png", fullPage: true });
  await writeFile("artifacts/golden-room.json", JSON.stringify(result, null, 2));
  process.stdout.write(JSON.stringify(result, null, 2) + "\n");
  if (result.status !== "passed") process.exitCode = 1;
} finally {
  await browser.close();
}
