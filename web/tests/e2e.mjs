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
  await page.goto(ORIGIN + "/#calc");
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

async function fillClient(page, secret = "correct horse battery") {
  await page.fill("[name=number]", "C-100");
  await page.fill("[name=code]", "PRAC");
  await page.fill("[name=name]", "Practice Taxpayer");
  await page.fill("[name=label]", "Practice file");
  await page.fill("[name=password]", secret);
  await page.fill("[name=password2]", secret);
  await page.click("#create-client");
  await page.waitForSelector("[name=form]", { timeout: 60000 });
}

async function go(page, view) {
  await page.evaluate((v) => { location.hash = v; }, view);
}

async function clientsAndEntry(browser) {
  for (const size of Object.keys(SIZES)) {
    const { context, page } = await open(browser, size);
    await go(page, "clients");
    await page.fill("[name=number]", "C-100");
    await page.fill("[name=password]", "short");
    await page.fill("[name=password2]", "short");
    await page.click("#create-client");
    await page.waitForSelector("main .refusal");
    assert.match(await page.textContent("main .refusal"), /at least 8 characters/);
    await fillClient(page);
    await page.fill('[name="1040:p1:1z"]', "120000.5");
    await page.click("#save-screen");
    await page.waitForSelector("text=Saved, encrypted");
    await shot(page, `entry-${size}`);
    // What is at rest is the encrypted container and nothing readable.
    const stored = await page.evaluate(() => new Promise((resolve) => {
      const request = indexedDB.open("taxora");
      request.onsuccess = () => {
        const all = request.result.transaction("files").objectStore("files").getAll();
        all.onsuccess = () => resolve(all.result.map((bytes) => new TextDecoder("latin1").decode(bytes)));
      };
    }));
    assert.equal(stored.length, 1);
    assert.equal(stored[0].slice(0, 5), "TXENP");
    for (const secret of ["Practice Taxpayer", "120000.5", "SQLite"]) assert.ok(!stored[0].includes(secret), secret);
    // Reload: locked again, wrong password refused, right one brings the entry back.
    await page.reload();
    await page.waitForSelector("body[data-ready]", { timeout: 180000 });
    await go(page, "clients");
    await page.waitForSelector("#client-list");
    await shot(page, `clients-locked-${size}`);
    await page.fill("#client-list input[type=password]", "wrong password");
    await page.click("text=Unlock");
    await page.waitForSelector("#client-list .refusal", { timeout: 60000 });
    assert.match(await page.textContent("#client-list .refusal"), /wrong password/);
    await page.fill("#client-list input[type=password]", "correct horse battery");
    await page.click("text=Unlock");
    await page.waitForSelector('[name="1040:p1:1z"]', { timeout: 60000 });
    assert.equal(await page.inputValue('[name="1040:p1:1z"]'), "120000.5");
    // A bad amount is named.
    await page.fill('[name="1040:p1:1z"]', "abc");
    await page.click("#save-screen");
    await page.waitForSelector("main .refusal");
    await shot(page, `entry-problem-${size}`);
    // Export, delete, import the same file.
    await go(page, "clients");
    await page.waitForSelector("#client-list");
    await shot(page, `clients-unlocked-${size}`);
    const [download] = await Promise.all([page.waitForEvent("download"), page.click("text=Export encrypted file")]);
    const path = `${SHOTS}/export-${size}.taxora`;
    await download.saveAs(path);
    assert.equal(readFileSync(path).subarray(0, 5).toString(), "TXENP");
    page.once("dialog", (d) => d.accept());
    await page.click("#client-list >> text=Delete");
    await page.waitForSelector("text=No clients yet");
    await page.setInputFiles("[name=import]", path);
    await page.fill("[name=import-password]", "correct horse battery");
    await page.click("button:text-is('Import')");
    await page.waitForSelector("#client-list", { timeout: 60000 });
    // A second tab may not write.
    const other = await context.newPage();
    await other.goto(ORIGIN + "/#clients");
    await other.waitForSelector("body[data-ready]", { timeout: 180000 });
    assert.match(await other.textContent("main"), /open in another tab/);
    await context.close();
  }
  console.log("ok clients: encrypted at rest, unlock, refusal, export, delete, import, one tab");
}

async function printing(browser) {
  for (const size of Object.keys(SIZES)) {
    const { context, page } = await open(browser, size);
    await go(page, "clients");
    await fillClient(page);
    await page.fill('[name="1040:p1:1z"]', "120000");
    await page.click("#save-screen");
    await page.waitForSelector("text=Saved, encrypted");
    await go(page, "print");
    await page.waitForSelector("#make-pdf");
    await page.click("#make-pdf");
    await page.waitForSelector("#save-pdf, #print-out .refusal", { timeout: 90000 });
    await shot(page, `print-${size}`);
    const [download] = await Promise.all([page.waitForEvent("download"), page.click("#save-pdf")]);
    const path = `${SHOTS}/return-${size}.pdf`;
    await download.saveAs(path);
    execFileSync(PYTHON, [`${WEB}tests/desktop_print.py`, path], { stdio: "inherit" });
    await context.close();
  }
  console.log("ok printed PDF equals the desktop Workspace print");
}

async function offline(browser) {
  const { context, page } = await open(browser, "phone");
  await page.evaluate(() => navigator.serviceWorker.ready);
  await context.setOffline(true);
  await page.reload();
  await page.waitForSelector("body[data-ready='1']", { timeout: 180000 });
  await go(page, "clients");
  await fillClient(page);
  await context.close();
  console.log("ok reload and client creation work offline");
}

const suites = [calcMatchesDesktop, clientsAndEntry, printing, offline];

let failed = null;
const browser = await playwright.chromium.launch();
try {
  await new Promise((r) => setTimeout(r, 1000));
  for (const suite of suites) if (!process.env.SUITE || process.env.SUITE.includes(suite.name)) await suite(browser);
  assert.deepEqual(problems, []);
  console.log("ok no console errors and no requests off this origin");
} catch (error) { failed = error; }
await browser.close();
server.kill();
if (failed) { console.error(failed, problems); process.exit(1); }
