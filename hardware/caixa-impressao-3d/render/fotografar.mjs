// Renderiza as cenas GLB da caixa (Chrome headless + WebGL), como as imagens da caixa da COMEL.
// Uso (de dentro desta pasta, com "npm install three@0.160.0 playwright" feito aqui):
//   node fotografar.mjs <cena.glb> <saida.png> <câmera px,py,pz,tx,ty,tz> [largura altura]
import path from "node:path";
import { createRequire } from "node:module";
const { chromium } = createRequire(import.meta.url)("playwright");   // local ou global (NODE_PATH)
const [glb, out, cam, w = "1600", h = "1100"] = process.argv.slice(2);
const browser = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
  "--ignore-gpu-blocklist", "--allow-file-access-from-files"] });
const page = await browser.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: 1 });
page.on("pageerror", (e) => console.log("pageerror:", e.message));
await page.goto(`file://${path.resolve("cena.html")}?glb=${encodeURIComponent(path.resolve(glb))}&cam=${cam}&w=${w}&h=${h}`);
await page.waitForFunction(() => window.__pronto === true, null, { timeout: 300000 });
await page.waitForTimeout(500);
await page.screenshot({ path: out, omitBackground: true });
await browser.close();
console.log("✓", out);
