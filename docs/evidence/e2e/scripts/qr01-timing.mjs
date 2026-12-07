// QR-01 timing in Chromium: handover §7 snippet run verbatim in the SidePeace content-script (isolated) world,
// on gemini.google.com with the project's captured fixture (tests/fixtures/gemini-conversation.html) injected.
import { chromium } from "playwright-core";
import fs from "node:fs";

const OUT = process.argv[2];
const REPO = "D:/sqaandsca_project/side_peace";
const EXT = `${REPO}/extension`;
const SCR = "D:/temp/claude/s/101796676802/scratchpad/pw";
const CHROME = "C:/Users/PC/AppData/Local/ms-playwright/chromium-1247/chrome-win64/chrome.exe";
const fixture = fs.readFileSync(`${EXT}/tests/fixtures/gemini-conversation.html`, "utf8");
const SNIPPET = `(async () => {
const { parseTurns } = await import(chrome.runtime.getURL("content/turnParser.js"));
const { GEMINI_SELECTORS } = await import(chrome.runtime.getURL("content/selectors.js"));
const runs = [];
for (let i = 0; i < 20; i++) {
  const t0 = performance.now();
  parseTurns(document.body, GEMINI_SELECTORS);
  runs.push(performance.now() - t0);
}
runs.sort((a, b) => a - b);
return {
  turns: parseTurns(document.body, GEMINI_SELECTORS).length,
  median_ms: +runs[10].toFixed(2),
  max_ms: +Math.max(...runs).toFixed(2),
};
})()`;

const ctx = await chromium.launchPersistentContext(`${SCR}/profile-qr01`, {
  executablePath: CHROME, headless: false, bypassCSP: true, viewport: { width: 1100, height: 760 },
  args: [`--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`],
});
const page = ctx.pages()[0] ?? (await ctx.newPage());
const cdp = await ctx.newCDPSession(page);
const contexts = [];
cdp.on("Runtime.executionContextCreated", (e) => contexts.push(e.context));
await cdp.send("Runtime.enable");
await page.goto("https://gemini.google.com/app", { waitUntil: "load" });
await page.waitForTimeout(4000);
const version = await page.evaluate(() => navigator.userAgent.match(/Chrome\/[\d.]+/)[0]);

const results = [];
for (const copies of [1, 10, 25, 50]) {
  await page.evaluate(({ html, copies }) => {
    document.getElementById("qr01-fixture")?.remove();
    const box = document.createElement("div");
    box.id = "qr01-fixture";
    box.innerHTML = html.repeat(copies);
    document.body.appendChild(box);
  }, { html: fixture, copies });
  await page.waitForTimeout(1500);
  const iso = contexts.filter((c) => c.name === "SidePeace" && c.auxData?.type === "isolated").at(-1);
  if (!iso) throw new Error("SidePeace isolated world not found: " + JSON.stringify(contexts.map((c) => c.name)));
  const r = await cdp.send("Runtime.evaluate", { expression: SNIPPET, contextId: iso.id, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails));
  results.push({ copies, ...r.result.value });
  console.log(JSON.stringify({ copies, ...r.result.value }));
}

// Evidence card on the same page (the console itself cannot be screenshotted headlessly).
await page.evaluate(({ results, snippet, version }) => {
  document.getElementById("qr01-fixture").style.display = "none";
  const card = document.createElement("pre");
  card.style.cssText = "position:fixed;inset:20px;z-index:2147483647;background:#fff;color:#111;border:2px solid #333;padding:16px;font:13px Consolas,monospace;overflow:auto;white-space:pre-wrap";
  card.textContent = `QR-01 handler budget (< 50 ms) - ${version}, page ${location.href}\n`
    + `Run in the SidePeace content-script (isolated) world via CDP Runtime.evaluate; turns are the project's captured\n`
    + `Gemini fixture (tests/fixtures/gemini-conversation.html) repeated N times inside this page.\n\n`
    + results.map((r) => `turns=${String(r.turns).padStart(3)}  median_ms=${r.median_ms}  max_ms=${r.max_ms}`).join("\n")
    + `\n\nSnippet (handover section 7, wrapped in an async function):\n${snippet}`;
  document.body.appendChild(card);
}, { results, snippet: SNIPPET, version });
await page.screenshot({ path: `${OUT}/e2e-03-qr01-timing.png` });
fs.writeFileSync(`${OUT}/qr01-timing.json`, JSON.stringify({ chromium: version, measured_at: new Date().toISOString(), results }, null, 2));
await ctx.close();
