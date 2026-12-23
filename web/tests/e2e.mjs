// Browser test of the built app. Run: python web/build.py && node web/tests/e2e.mjs
// Uses the machine's Playwright (PLAYWRIGHT_PATH overrides) and Chromium.
import { createRequire } from "node:module";
import { spawn, execFileSync } from "node:child_process";
import { readFileSync, mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import assert from "node:assert/strict";

const require = createRequire(import.meta.url);
let playwright;
try { playwright = require(process.env.PLAYWRIGHT_PATH || "playwright"); }
catch { playwright = require("/opt/node22/lib/node_modules/playwright"); }
const WEB = fileURLToPath(new URL("..", import.meta.url));
const SHOTS = process.env.SHOTS || `${WEB}.cache/shots`;
const PYTHON = process.env.PYTHON || "python3";
const PORT = 8765;
mkdirSync(SHOTS, { recursive: true });
const server = spawn(PYTHON, [`${WEB}serve.py`, String(PORT)], { stdio: "ignore" });
const ORIGIN = `http://127.0.0.1:${PORT}`;
const SIZES = { phone: { width: 390, height: 844 }, desktop: { width: 1366, height: 900 } };
const problems = [];

async function open(browser, size, extra = {}) {
  const context = await browser.newContext({ viewport: SIZES[size], acceptDownloads: true, ...extra });
  const page = await context.newPage();
  context.on("request", (r) => { if (!r.url().startsWith(ORIGIN) && !/^(blob|data):/.test(r.url())) problems.push("external " + r.url()); });
  page.on("console", (m) => { if (m.type() === "error") problems.push(m.text()); });
  page.on("pageerror", (e) => problems.push(String(e)));
  await page.goto(ORIGIN + "/");
  await page.waitForSelector("body[data-ready]", { timeout: 180000 });
  assert.equal(await page.getAttribute("body", "data-ready"), "1", await page.textContent("main"));
  return { context, page };
}

async function shot(page, name) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  assert.ok(overflow <= 0, `${name}: horizontal scroll of ${overflow}px`);
  await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage: false });
}

async function calcMatchesDesktop(browser) {
  const data = JSON.parse(readFileSync(`${WEB}tests/case_1040.json`, "utf8"));
  const desktop = execFileSync(PYTHON, [`${WEB}tests/desktop_1040.py`], { encoding: "utf8" }).trim();
  for (const size of Object.keys(SIZES)) {
    const { context, page } = await open(browser, size);
    const web = await page.evaluate((d) => window.taxora.send("raw", { name: "compute_1040", params: { data: d } }), data);
    assert.equal(web, desktop, "web result differs from the desktop engine");
    // The same return typed into the screen.
    await page.selectOption("[name=filing_status]", "mfj");
    for (const [line, value] of Object.entries(data.lines)) await page.fill(`[name=line_${line}]`, value);
    const { filing_status, tax_year, itemized, lines, ...extra } = data;
    await page.click("text=Schedules and worksheets (JSON)");
    await page.fill("[name=advanced]", JSON.stringify(extra));
    await page.click("#calc-run");
    await page.waitForSelector("#calc-out table");
    const shown = JSON.parse(desktop).result.form1040;
    for (const [line, amount] of Object.entries(shown)) {
      assert.equal(await page.textContent(`#calc-out [data-line="${line}"]`), String(amount), `line ${line}`);
    }
    await page.locator("#calc-out").scrollIntoViewIfNeeded();
    await shot(page, `calc-result-${size}`);
    // A missing line is refused with the engine's words.
    await page.fill("[name=line_26]", "");
    await page.click("#calc-run");
    assert.match(await page.textContent("#calc-out .refusal"), /are required; enter zero explicitly/);
    await page.locator("#calc-out").scrollIntoViewIfNeeded();
    await shot(page, `calc-refusal-${size}`);
    await page.evaluate(() => scrollTo(0, 0));
    await shot(page, `calc-top-${size}`);
    await context.close();
  }
  console.log("ok 1040 matches desktop exactly (phone and desktop)");
}

const suites = [calcMatchesDesktop];

let failed = null;
const browser = await playwright.chromium.launch();
try {
  await new Promise((r) => setTimeout(r, 1000));
  for (const suite of suites) await suite(browser);
  assert.deepEqual(problems, []);
  console.log("ok no console errors and no requests off this origin");
} catch (error) { failed = error; }
await browser.close();
server.kill();
if (failed) { console.error(failed, problems); process.exit(1); }
