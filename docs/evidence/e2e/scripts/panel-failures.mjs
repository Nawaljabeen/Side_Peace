// M3 §6.3 panel robustness: drive the REAL unpacked extension in Playwright Chromium against the REAL backend
// (server.py), injecting failures by stopping the server and by starting it with an unknown provider model.
// Usage: node e2e.mjs <outDir>
import { chromium } from "playwright-core";
import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const OUT = process.argv[2];
const REPO = "D:/sqaandsca_project/side_peace";
const EXT = `${REPO}/extension`;
const PY = `${REPO}/backend/.venv/Scripts/python.exe`;
const SCR = "D:/temp/claude/s/101796676802/scratchpad/pw";
const CHROME = "C:/Users/PC/AppData/Local/ms-playwright/chromium-1247/chrome-win64/chrome.exe";
const LOG = path.join(OUT, "e2e-04-10-server-log.txt");
fs.mkdirSync(OUT, { recursive: true });
fs.writeFileSync(LOG, "");
const note = (s) => { console.log(s); fs.appendFileSync(LOG, `\n===== ${new Date().toISOString()} ${s}\n`); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

let server = null;
async function startServer(extraEnv = {}, label = "") {
  note(`START server.py ${label}`);
  server = spawn(PY, ["server.py"], {
    cwd: `${REPO}/backend`,
    env: { ...process.env, SIDEPEACE_DB_PATH: `${SCR}/e2e.db`, ...extraEnv },
  });
  const out = fs.createWriteStream(LOG, { flags: "a" });
  server.stdout.pipe(out); server.stderr.pipe(out);
  for (let i = 0; i < 240; i++) {
    try { if ((await fetch("http://127.0.0.1:8000/health")).ok) return; } catch {}
    await sleep(500);
  }
  throw new Error("server did not come up");
}
async function stopServer() {
  note("STOP server.py (process killed)");
  server.kill(); await sleep(1500);
  try { await fetch("http://127.0.0.1:8000/health"); throw new Error("still up"); } catch (e) { if (e.message === "still up") throw e; }
}

const ctx = await chromium.launchPersistentContext(`${SCR}/profile`, {
  executablePath: CHROME, headless: false, viewport: null,
  args: [`--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`, "--window-size=1100,800"],
});
let [sw] = ctx.serviceWorkers();
if (!sw) sw = await ctx.waitForEvent("serviceworker");
const extId = new URL(sw.url()).host;
note(`extension loaded, id ${extId}`);

const gemini = ctx.pages()[0] ?? (await ctx.newPage());
await gemini.goto("https://gemini.google.com/app", { waitUntil: "domcontentloaded" });
await sleep(3000);
const geminiWin = await sw.evaluate(async () => (await chrome.windows.getLastFocused()).id);

let panel;
async function openPanel() {
  // The real side panel cannot be opened without a toolbar click; the same sidepanel.html is opened in its own
  // popup window instead, and the Gemini window is re-focused so the service worker's "active Gemini tab" is Gemini.
  const pagePromise = ctx.waitForEvent("page");
  await sw.evaluate(async (u) => chrome.windows.create({ url: u, type: "popup", width: 420, height: 640 }),
    `chrome-extension://${extId}/sidepanel/sidepanel.html`);
  panel = await pagePromise;
  await panel.waitForLoadState("domcontentloaded");
  await panel.setViewportSize({ width: 400, height: 560 }).catch(() => {});
  await sw.evaluate(async (id) => chrome.windows.update(id, { focused: true }), geminiWin);
  await panel.waitForFunction(() => !document.getElementById("server-status").textContent.includes("checking"));
}
async function ask(text) {
  await sw.evaluate(async (id) => chrome.windows.update(id, { focused: true }), geminiWin);
  await panel.fill("#query", text);
  await panel.click("#submit");
  await panel.waitForFunction(() => !document.getElementById("submit").disabled, null, { timeout: 60000 });
  await sleep(300);
  return panel.evaluate(() => ({
    status: document.getElementById("server-status").textContent,
    message: document.getElementById("message").textContent,
    answer: document.getElementById("answer").textContent.slice(0, 200),
    buttonDisabled: document.getElementById("submit").disabled,
  }));
}
async function shot(name, result) {
  await panel.screenshot({ path: path.join(OUT, name) });
  note(`${name}: ${JSON.stringify(result)}`);
}

const Q = "In one sentence, what is a mutex?";
try {
  // 1. backend not running
  await openPanel();
  await shot("e2e-04-backend-down-startup.png", { status: await panel.textContent("#server-status") });
  await shot("e2e-05-backend-down-ask.png", await ask(Q));

  // 2. backend stopped mid-session, then restarted, no panel reload
  await startServer({}, "(normal)");
  await panel.reload(); await panel.waitForFunction(() => !document.getElementById("server-status").textContent.includes("checking"));
  await sw.evaluate(async (id) => chrome.windows.update(id, { focused: true }), geminiWin);
  await shot("e2e-06-midsession-1-answer.png", await ask(Q));
  await stopServer();
  await shot("e2e-07-midsession-2-server-stopped.png", await ask(Q));
  await startServer({}, "(restarted)");
  await shot("e2e-08-midsession-3-recovered.png", await ask(Q));

  // 4. over-length question: rejected client-side, no request reaches the server
  note("OVER-LENGTH: 2001 characters; the server log below must show no new POST /query");
  await shot("e2e-09-over-length.png", await ask("x".repeat(2001)));
  await sleep(1000);
  await stopServer();

  // 3. provider failure: real Gemini API with a model name that does not exist -> 404 -> 502 provider_bad_response
  await startServer({ GEMINI_MODEL: "sidepeace-no-such-model" }, "(GEMINI_MODEL=sidepeace-no-such-model)");
  await shot("e2e-10-provider-failure.png", await ask(Q));
  await stopServer();
} finally {
  if (server && server.exitCode === null) server.kill();
  await ctx.close();
}
