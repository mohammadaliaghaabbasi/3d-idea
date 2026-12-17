import { chromium } from "../../.qa-tools/node_modules/playwright/index.mjs";
import { mkdir, writeFile } from "node:fs/promises";
const out="artifacts/redwood-grid-browser";
await mkdir(out,{recursive:true});
const browser=await chromium.launch({headless:true,args:["--use-gl=angle","--use-angle=swiftshader"]});
try{
  const page=await browser.newPage({viewport:{width:1280,height:900},deviceScaleFactor:1});
  page.on("pageerror",error=>process.stderr.write("[browser page error] "+error.stack+String.fromCharCode(10)));
  await page.goto(process.env.PANODROME_QA_URL||"http://127.0.0.1:4173/qa/redwood-grid.html",{waitUntil:"domcontentloaded",timeout:30000});
  await page.waitForFunction(()=>window.__redwoodGridTest?.status==="passed"||window.__redwoodGridTest?.status==="failed",{timeout:120000});
  const result=await page.evaluate(()=>window.__redwoodGridTest);
  await page.screenshot({path:out+"/redwood-grid.png",fullPage:true});
  await writeFile(out+"/browser-collision-result.json",JSON.stringify(result,null,2)+String.fromCharCode(10));
  process.stdout.write(JSON.stringify(result,null,2)+String.fromCharCode(10));
  if(result.status!=="passed")process.exitCode=1;
}finally{await browser.close();}
