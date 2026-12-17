// Renderiza os quadros PNG do giro (Chrome headless + WebGL por software).
// node girar.mjs <modelo.glb> <pasta-saida> <quadros> "<parâmetros da página>"
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
const { chromium } = createRequire(import.meta.url)("playwright");
const [glb, saida, n = "72", extra = ""] = process.argv.slice(2);
fs.mkdirSync(saida, { recursive: true });
const browser = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
  "--ignore-gpu-blocklist", "--allow-file-access-from-files"] });
const page = await browser.newPage({ viewport: { width: 1300, height: 800 } });
page.on("pageerror", (e) => console.log("pageerror:", e.message));
await page.goto(`file://${path.resolve("giro.html")}?glb=${encodeURIComponent(path.resolve(glb))}&${extra}`);
await page.waitForFunction(() => window.__pronto === true, null, { timeout: 300000 });
for (let i = 0; i < +n; i++) {
  const url = await page.evaluate(([i, n]) => window.__quadro(i, n), [i, +n]);
  fs.writeFileSync(path.join(saida, `q${String(i).padStart(3, "0")}.png`), Buffer.from(url.split(",")[1], "base64"));
}
await browser.close();
console.log("✓", saida, n, "quadros");
