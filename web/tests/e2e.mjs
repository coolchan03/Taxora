// Browser test of the built app. Run: python web/build.py && node web/tests/e2e.mjs
// Uses the machine's Playwright (PLAYWRIGHT_PATH overrides) and Chromium.
import { type1040 } from "./type_1040.mjs";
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
const SIZES = { phone: { width: 390, height: 844 }, tablet: { width: 820, height: 1180 }, desktop: { width: 1366, height: 900 } };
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
  for (const size of ["phone", "desktop"]) {
    const { context, page } = await open(browser, size);
    const web = await page.evaluate((d) => window.taxora.send("raw", { name: "compute_1040", params: { data: d } }), data);
    assert.equal(web, desktop, "web result differs from the desktop engine");
    // The same return typed into the screen.
    await type1040(page, data);
    await page.click("#calc-run");
    await page.waitForSelector("#calc-out table");
    const shown = JSON.parse(desktop).result.form1040;
    for (const [line, amount] of Object.entries(shown)) {
      assert.equal(await page.textContent(`#calc-out [data-line="${line}"]`), String(amount), `line ${line}`);
    }
    await page.locator("#calc-out").scrollIntoViewIfNeeded();
    await shot(page, `calc-result-${size}`);
    // A blank line is named beside its field and never treated as zero.
    await page.fill("[name=line_26]", "");
    await page.click("#calc-run");
    assert.match(await page.textContent("#calc-out .refusal"), /1 line is blank. A blank is refused/);
    assert.equal(await page.getAttribute("[name=line_26]", "aria-invalid"), "true");
    await shot(page, `calc-refusal-${size}`);
    await page.fill("[name=line_26]", "0");
    // 2024 has its own line numbers and captions; what was typed stays.
    await page.fill("[name=advanced]", "");
    await page.selectOption("[name=tax_year]", "2024");
    await page.waitForSelector("text=Form 1040 lines (2024)");
    assert.equal(await page.locator("[name=line_13b]").count(), 0);
    assert.equal(await page.inputValue("[name=line_1z]"), data.lines["1z"]);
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
  for (const size of ["phone", "desktop"]) {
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
    assert.match(await page.textContent("main .refusal"), /must be an amount with up to two decimals/);
    assert.equal(await page.getAttribute('[name="1040:p1:1z"]', "aria-invalid"), "true");
    await shot(page, `entry-problem-${size}`);
    // Export, delete, import the same file.
    await go(page, "clients");
    await page.waitForSelector("#client-list");
    await shot(page, `clients-unlocked-${size}`);
    const [download] = await Promise.all([page.waitForEvent("download"), page.click("text=Export encrypted file")]);
    const path = `${SHOTS}/export-${size}.taxora`;
    await download.saveAs(path);
    assert.equal(readFileSync(path).subarray(0, 5).toString(), "TXENP");
    // The desktop code opens the export and reads the entry saved last.
    execFileSync(PYTHON, [`${WEB}tests/desktop_open.py`, path], { stdio: "inherit" });
    page.once("dialog", (d) => d.accept());
    await page.click("#client-list >> text=Delete");
    await page.waitForSelector("text=No clients yet");
    await page.setInputFiles("[name=import]", path);
    await page.fill("[name=import-password]", "correct horse battery");
    await page.fill("[name=import-label]", "Imported sample");
    await page.click("button:text-is('Import')");
    await page.waitForSelector("#client-list >> text=Imported sample", { timeout: 60000 });
    // Desktop files: an unencrypted client is stored encrypted; a password backup restores.
    execFileSync(PYTHON, [`${WEB}tests/desktop_make.py`, SHOTS]);
    for (const [index, source] of ["plain.taxora", "backup.txbk"].entries()) {
      await page.setInputFiles("[name=import]", `${SHOTS}/${source}`);
      await page.fill("[name=import-password]", "correct horse battery");
      await page.click("button:text-is('Import')");
      await page.waitForSelector(`text=On this device (${index + 2})`, { timeout: 60000 });
    }
    // A second tab may not write.
    const other = await context.newPage();
    await other.goto(ORIGIN + "/#clients");
    await other.waitForSelector("body[data-ready]", { timeout: 180000 });
    assert.match(await other.textContent("main"), /open in another tab/);
    await context.close();
  }
  console.log("ok clients: encrypted at rest, unlock, refusal, export, delete, import, one tab");
}

async function waitForStoredDraft(page) {
  for (let attempt = 0; attempt < 150; attempt += 1) {
    const stored = await page.evaluate(() => new Promise((resolve) => {
      const request = indexedDB.open("taxora", 3);
      request.onerror = () => resolve(false);
      request.onsuccess = () => {
        const db = request.result;
        if (!db.objectStoreNames.contains("draft")) { db.close(); resolve(false); return; }
        const get = db.transaction("draft", "readonly").objectStore("draft").get("snapshot");
        get.onsuccess = () => { const found = Boolean(get.result); db.close(); resolve(found); };
        get.onerror = () => { db.close(); resolve(false); };
      };
    }));
    if (stored) return;
    await page.waitForTimeout(200);
  }
  throw new Error("The automatic encrypted local draft was not stored.");
}

async function onePerson(browser) {
  for (const size of ["phone", "desktop"]) {
    const { context, page } = await open(browser, size);
    // No password and no client number before starting.
    await go(page, "start");
    await page.waitForSelector("#start-return");
    assert.equal(await page.locator("[name=number]").count(), 0);
    await page.click("#start-return");
    await page.waitForSelector('[name="1040:p1:1z"]', { timeout: 60000 });
    await page.fill('[name="1040:p1:1z"]', "43210"); // typed, not saved on the entry screen
    await waitForStoredDraft(page); // the automatic encrypted local draft is written before reload
    await page.reload();
    await page.waitForSelector("body[data-ready='1']", { timeout: 180000 });
    await go(page, "start");
    await page.waitForSelector("#draft-card");
    await page.click("#resume-draft");
    await page.waitForSelector('[name="1040:p1:1z"]', { timeout: 60000 });
    assert.equal(await page.inputValue('[name="1040:p1:1z"]'), "43210");
    await go(page, "start");
    await page.click("#save-return");
    const files = {};
    for (const [kind, secret] of [["plain", ""], ["locked", "correct horse battery"]]) {
      await page.fill("[name=save-password]", secret);
      await page.fill("[name=save-password2]", secret);
      const [download] = await Promise.all([page.waitForEvent("download"), page.click("#download-file")]);
      files[kind] = `${SHOTS}/${kind}-${size}.taxora`;
      await download.saveAs(files[kind]);
    }
    assert.equal(readFileSync(files.plain).subarray(0, 6).toString(), "SQLite");
    assert.equal(readFileSync(files.locked).subarray(0, 5).toString(), "TXENP");
    await page.click("#download-pdf");
    await page.waitForSelector("#pdf-out #save-pdf, #pdf-out .refusal", { timeout: 90000 });
    assert.equal(await page.locator("#pdf-out .refusal").count(), 0);
    await shot(page, `return-save-${size}`);
    // A reload offers the automatic local draft; discard it, then both saved files open again.
    await page.reload();
    await page.waitForSelector("body[data-ready='1']", { timeout: 180000 });
    assert.equal(await page.locator("#open-return").count(), 0);
    assert.equal(await page.locator('a[href="#clients"]').count(), 0);
    await go(page, "start");
    await page.waitForSelector("#draft-card");
    await page.click("#discard-draft");
    await page.waitForSelector("#draft-card", { state: "detached" });
    for (const [kind, secret] of [["plain", ""], ["locked", "correct horse battery"]]) {
      await go(page, "start");
      await page.setInputFiles("[name=saved-file]", files[kind]);
      await page.fill("[name=saved-password]", secret);
      await page.click("#open-saved");
      await page.waitForSelector('[name="1040:p1:1z"]', { timeout: 60000 });
      assert.equal(await page.inputValue('[name="1040:p1:1z"]'), "43210");
    }
    await context.close();
  }
  console.log("ok one-person return: no password to start, automatic draft resumes after reload, save with or without one, discard draft, PDF");
}

async function printing(browser) {
  for (const size of ["phone", "desktop"]) {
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

async function otherReturns(browser) {
  const reply = (page, name, params) => page.evaluate(([n, p]) => window.taxora.rpc(n, p).then((r) => ({ r }), (e) => ({ e: e.message })), [name, params]);
  for (const size of ["phone", "desktop"]) {
    const { context, page } = await open(browser, size);
    await go(page, "more");
    await page.waitForSelector("ul.list a");
    await shot(page, `more-${size}`);
    await go(page, "more/2026");
    await page.waitForSelector("#run2026");
    await page.click("#run2026");
    await page.waitForSelector("#out2026 > *");
    // Calculate on the 2026 1040 screen, then its review PDF on the official 2026 forms.
    const fields = await page.$$eval("main input[name^='1040:'], main select[name^='1040:']",
      (nodes) => nodes.map((n) => [n.name, n.tagName]));
    for (const [name, tag] of fields) {
      const locator = page.locator(`[name="${name}"]`);
      if (tag === "SELECT") await locator.selectOption({ index: 1 });
      else if (/:(1z|12e)$/.test(name)) await locator.fill(name.endsWith("1z") ? "60000" : "16100");
      else if (/:(2b|3a|3b|4b|5b|6b|13b|25d|26|30)$/.test(name)) await locator.fill("0");
    }
    await page.click("#run2026");
    await page.waitForSelector("#out2026 pre, #out2026 .refusal");
    console.log("   2026 calc:", (await page.textContent("#out2026")).slice(0, 160).replace(/\s+/g, " "));
    await page.click("#pdf2026");
    await page.waitForSelector("#out2026 #save-pdf, #out2026 .refusal", { timeout: 90000 });
    console.log("   2026 print:", (await page.textContent("#out2026")).slice(0, 160));
    await page.locator("#out2026").scrollIntoViewIfNeeded();
    await shot(page, `y2026-${size}`);
    await go(page, "more/prior");
    await page.waitForSelector(`[name="1040_1a"]`);
    await page.fill('[name="1040_1a"]', "50,000");
    await page.click("[data-section=interest] > summary");
    await page.click("[data-add=interest]");
    await page.fill("[name=interest_0_payer]", "Sample Bank");
    await page.fill("[name=interest_0_amount]", "100");
    await page.click("#run-prior");
    await page.waitForSelector("#prior-out table");
    assert.equal(await page.textContent('#prior-out [data-line="9"]'), "50100.00");
    await page.locator("#prior-out").scrollIntoViewIfNeeded();
    await shot(page, `prior-${size}`);
    await go(page, "more/states");
    await page.check("[name=states_on]");
    await page.selectOption("[name=state]", "MI MI-1040");
    // The first form's #run-state is already there, so wait for the chosen form's own text.
    await page.waitForFunction(() => document.querySelector("main").textContent.includes("UNVERIFIED: built without a pinned official copy"));
    await page.waitForSelector("#run-state");
    await page.click("#run-state");
    await page.waitForSelector("#state-out .refusal");
    await shot(page, `states-${size}`);
    // States are off again unless asked for, in the engine too.
    assert.match((await reply(page, "state_fields", { key: "MI MI-1040", enabled: false })).e, /not active/);
    await go(page, "more/workpapers");
    const request = readFileSync(`${WEB}../examples/1040-settlement-2025-synthetic.json`, "utf8");
    await page.fill("[name=workpaper]", request);
    await page.click("#run-route");
    await page.waitForSelector("#route-out > *:not([role=status])", { timeout: 60000 });
    const shown = await page.textContent("#route-out pre");
    const desktop = execFileSync(PYTHON, ["-m", "taxora", "--individual-workpaper", "examples/1040-settlement-2025-synthetic.json"],
      { cwd: `${WEB}..`, encoding: "utf8" });
    assert.equal(shown, desktop, "workpaper output differs from the desktop command");
    await shot(page, `workpapers-${size}`);
    // Filing copies: a stamped draft, then the name of the person who checked it.
    await go(page, "more/filing");
    const simple = readFileSync(`${WEB}../examples/1040-filing-2025-synthetic.json`, "utf8");
    await page.waitForSelector("#form1040 fieldset");
    // A blank question stops the draft and is marked; a loaded file fills the typed form and comes back the same.
    await page.click(".make-draft");
    await page.waitForSelector(".filing-out .refusal");
    assert.ok(await page.locator("#form1040 .error:visible").count() > 5);
    const family = `${WEB}../examples/1040-family-filing-2025-synthetic.json`;
    await page.setInputFiles("[name=filing-file]", family);
    await page.waitForSelector("text=1040-family-filing-2025-synthetic.json is loaded");
    const [saved] = await Promise.all([page.waitForEvent("download"), page.click("#save-return")]);
    assert.deepEqual(JSON.parse(readFileSync(await saved.path(), "utf8")), JSON.parse(readFileSync(family, "utf8")));
    await shot(page, `filing-typed-${size}`);
    await page.selectOption("[name=filing-entry]", "file");
    await page.fill("[name=filing-json]", simple);
    await page.click(".make-draft");
    await page.waitForSelector(".filing-out button:not(.make-draft)", { timeout: 120000 });
    // Typed on the fill-in form; the file it writes goes through the same draft and approval.
    await page.selectOption("[name=filing-entry]", "simple");
    await page.selectOption('#entry-1040 [name="tax_year"]', "2025");
    await page.evaluate(() => document.querySelectorAll("#entry-1040 details").forEach((d) => { d.open = true; }));
    for (const [name, value] of [["taxpayer.first", "Sam"], ["taxpayer.last", "Sample"], ["taxpayer.ssn", "000-00-0001"],
      ["taxpayer.occupation", "Teacher"], ["address.street", "1 Main St"], ["address.city", "Austin"], ["address.state", "TX"],
      ["address.zip", "78701"]]) await page.fill(`#entry-1040 [name="${name}"]`, value);
    await page.selectOption('#entry-1040 [name="filing_status"]', "single");
    for (const [name, value] of [["income.wages", "60000"], ["income.medicare_wages", "60000"], ["payments.w2_withholding", "6000"]])
      await page.fill(`#entry-1040 [name="${name}"]`, value);
    await page.selectOption('#entry-1040 [name="digital_assets"]', "no");
    await page.check('#entry-1040 [name="none_apply"]');
    await shot(page, `entry-1040-${size}`);
    await page.click("#use-entries");
    await page.waitForSelector("text=Added below", { timeout: 60000 });
    await page.click(".make-draft");
    await page.waitForSelector(".filing-out button:not(.make-draft)", { timeout: 120000 });
    await page.fill("[name=reviewer]", "E2E Reviewer");
    await page.click(".approve-copy");
    await page.waitForSelector("text=Filing copy made", { timeout: 120000 });
    await shot(page, `filing-${size}`);
    // The same typed return as a 2026 draft, printed on the official 2026 forms.
    await page.selectOption('#entry-1040 [name="tax_year"]', "2026");
    await page.selectOption('#entry-1040 [name="taxpayer_citizen"]', "yes");
    await page.click("#use-entries");
    await page.waitForFunction(() => document.querySelector('[name="filing-json"]').value.includes('"tax_year": 2026'));
    await page.click(".make-draft");
    await page.waitForSelector(".filing-out button:not(.make-draft)", { timeout: 120000 });
    await go(page, "more/hoa");
    for (const [name, value] of [["gross_income", "1000"], ["exempt_function_income", "600"], ["expenditures", "1000"], ["qualifying_expenditures", "900"]])
      await page.fill(`[name=${name}]`, value);
    await page.click("#run-hoa");
    await page.waitForSelector("text=Both tests are met", { timeout: 60000 });
    await shot(page, `hoa-${size}`);
    // Reading a document and approving a value onto a saved return.
    await go(page, "clients");
    await fillClient(page);
    const source = await context.newPage();
    await source.setContent(`<pre>${readFileSync(`${WEB}../tests/fixtures/document_intake/w2_clean.txt`, "utf8")}</pre>`);
    const w2 = await source.pdf();
    await source.close();
    await go(page, "more/documents");
    await page.setInputFiles("[name=document]", { name: "w2.pdf", mimeType: "application/pdf", buffer: w2 });
    await page.click("#read-document");
    await page.check('[data-line="1040:1a"]', { timeout: 120000 });
    await page.fill("[name=approver]", "E2E Reviewer");
    await page.check("[name=accept-flags]");
    await page.click("#approve-values");
    await page.waitForSelector("text=Written: 1040:1a", { timeout: 120000 });
    await shot(page, `documents-${size}`);
    await go(page, "more/about");
    await page.waitForSelector("text=Not in the web and Android versions");
    await shot(page, `about-${size}`);
    await context.close();
  }
  console.log("ok 2026 screens, prior years, states switch and unverified label, workpaper equals desktop");
}

// The APK's side of the contract, in Chromium (not a device test): its origin and headers, no service worker,
// and the native save/print bridge replaced by a recorder.
async function androidShell(browser) {
  const host = "https://appassets.androidplatform.net";
  const types = { html: "text/html", js: "text/javascript", mjs: "text/javascript", css: "text/css", json: "application/json",
    wasm: "application/wasm", svg: "image/svg+xml", pdf: "application/pdf" };
  const csp = "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; connect-src 'self'; style-src 'self'; img-src 'self' data:; manifest-src 'self'; base-uri 'none'; form-action 'none'; object-src 'none'";
  const context = await browser.newContext({ viewport: SIZES.phone, serviceWorkers: "block" });
  await context.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (url.origin !== host) { problems.push("external " + url.href); return route.abort(); }
    const path = url.pathname.slice(1) || "index.html";
    try {
      route.fulfill({ body: readFileSync(`${WEB}dist/${path}`), contentType: types[path.split(".").pop()] || "application/octet-stream",
        headers: { "Content-Security-Policy": csp } });
    } catch { route.fulfill({ status: 404, body: "" }); }
  });
  await context.addInitScript(() => {
    window.calls = [];
    window.TaxoraAndroid = { saveFile: (n, t, d) => window.calls.push(["save", n, t, d.slice(0, 8)]),
      printPdf: (n, d) => window.calls.push(["print", n, d.slice(0, 8)]) };
  });
  const page = await context.newPage();
  page.on("pageerror", (e) => problems.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") problems.push(m.text()); });
  await page.goto(`${host}/index.html`);
  await page.waitForSelector("body[data-ready='1']", { timeout: 180000 });
  await go(page, "clients");
  await fillClient(page);
  await page.fill('[name="1040:p1:1z"]', "1000");
  await page.click("#save-screen");
  await page.waitForSelector("text=Saved, encrypted");
  await go(page, "print");
  await page.click("#make-pdf");
  await page.waitForSelector("#save-pdf", { timeout: 90000 });
  await page.click("#save-pdf");
  await page.click("button:text-is('Print')");
  await go(page, "clients");
  await page.click("text=Export encrypted file");
  await page.waitForFunction(() => window.calls.length === 3);
  const calls = await page.evaluate(() => window.calls);
  const pdf = Buffer.from("%PDF-1").toString("base64").slice(0, 8), locked = Buffer.from("TXENP\0").toString("base64").slice(0, 6);
  assert.equal(calls[0][3], pdf);
  assert.equal(calls[1][2], pdf);
  assert.ok(calls[2][3].startsWith(locked));
  await shot(page, "android-shell-clients");
  // A calculated 1040 goes onto the unlocked client's Form 1040 screen.
  const data = JSON.parse(readFileSync(`${WEB}tests/case_1040.json`, "utf8"));
  const unmapped = await page.evaluate((d) => window.taxora.rpc("apply_1040", { data: d }).then((r) => r.unmapped), data);
  const values = await page.evaluate(() => window.taxora.rpc("screen", { form: "1040" }).then((r) => r.values));
  assert.equal(values["1040:p2:24"], "6567.18", `line 24 not copied: ${JSON.stringify(values)} ${unmapped}`);
  await context.close();
  console.log("ok Android shell contract (simulated): boot without network or service worker, save, print, export");
}

async function gridsAndPreview(browser) {
  for (const [size, scheme] of [["phone", "light"], ["desktop", "dark"], ["tablet", "light"], ["desktop", "light"]]) {
    const { context, page } = await open(browser, size, { colorScheme: scheme });
    const tag = `${size}-${scheme}`;
    await go(page, "clients");
    await fillClient(page);
    await page.selectOption("[name=form]", "grid:w2");
    await page.waitForSelector(".gridview");
    if (size === "phone") await page.click('[aria-rowindex="2"] [data-col="0"]');
    await page.waitForSelector("[name=cell]");
    // Keyboard: type, Tab, type, Enter opens a new row, arrow back up.
    await page.keyboard.type("Sample Employer");
    await page.keyboard.press("Tab");
    await page.keyboard.type("1,234.5");
    await page.keyboard.press("Enter");
    await page.waitForSelector('[aria-rowindex="3"] [name=cell]');
    await page.waitForSelector("text=1040 line 1a: 1,234.50");
    await page.keyboard.press("ArrowUp");
    await page.click("text=Add box 12 code");
    await page.selectOption("[name=box12_0_code]", "W");
    await page.fill("[name=box12_0_amount]", "600");
    await page.waitForFunction(() => document.querySelector("[data-list=box12] .hint").textContent.includes("Form 8889"));
    await page.waitForSelector("text=Saved, encrypted, on this device");
    assert.equal(await page.evaluate(() => window.taxora.rpc("screen", { form: "1040" }).then((r) => r.values["1040:p1:1a"])), "1234.50");
    // The detail and the grid hold the same entry; an error names the box and takes the grid off the return.
    await page.fill("[name=d_1]", "12x");
    await page.waitForSelector("text=Nothing from this grid is on the return yet.");
    assert.equal(await page.getAttribute("[name=d_1]", "aria-invalid"), "true");
    await page.evaluate(() => scrollTo(0, 0));
    await shot(page, `grid-w2-error-${tag}`);
    await page.fill("[name=d_1]", "50000");
    await page.waitForSelector("text=1040 line 1a: 50,000.00");
    // 500 sales from a CSV: only the rows in sight are drawn.
    await page.selectOption("[name=form]", "grid:8949");
    await page.waitForSelector("text=Mark all reviewed");
    const csv = "box,description,acquired,sold,proceeds,cost,adjustment,code\n"
      + Array.from({ length: 500 }, (_, i) => `A,${i + 1} sh. Sample Co.,01/02/2025,02/03/2025,100,90,,`).join("\n");
    await page.setInputFiles("[aria-label='CSV file']", { name: "sales.csv", mimeType: "text/csv", buffer: Buffer.from(csv) });
    await page.waitForSelector("text=500 of 500 sales are not marked reviewed", { timeout: 60000 });
    await page.click("text=Mark all reviewed");
    await page.waitForSelector("text=1040 line 7a: 5,000.00", { timeout: 60000 });
    assert.ok(await page.locator(".grow-row").count() < 40);
    await page.waitForSelector("text=Saved, encrypted, on this device", { timeout: 60000 });
    await page.evaluate(() => scrollTo(0, 0));
    await shot(page, `grid-sales-${tag}`);
    // Live preview: draws the page, follows the line, refuses plainly.
    await page.selectOption("[name=form]", "grid:w2");
    await page.click("#preview-toggle");
    await page.waitForFunction(() => document.querySelector(".stage canvas")?.width > 300, null, { timeout: 90000 });
    await page.waitForSelector(".outline:not([hidden])", { timeout: 30000 });
    await page.locator(".preview").scrollIntoViewIfNeeded();
    await shot(page, `grid-preview-${tag}`);
    await page.selectOption("[name=form]", "1040");
    await page.waitForSelector('[name="1040:p1:1b"]');
    await page.fill('[name="1040:p1:1b"]', "abc");
    await page.waitForSelector(".preview .warning", { timeout: 30000 });
    assert.match(await page.textContent(".preview .warning"), /cannot be drawn until this is fixed/);
    await context.close();
  }
  console.log("ok spreadsheet entry and live preview (phone, tablet, desktop, light and dark)");
}

async function sectionGAndK1s(browser) {
  for (const size of ["phone", "desktop"]) {
    const { context, page } = await open(browser, size);
    await go(page, "clients");
    await fillClient(page);
    await page.selectOption("[name=form]", "6765");
    await page.click("#section-g > summary");
    await page.click("[data-add=components]");
    const put = (k, v) => page.fill(`[name=components_0_${k}]`, v);
    for (const [k, v] of [["name", "Sample widget"], ["ein", "00-0000000"], ["pba", "541700"], ["wages_research", "10000"], ["pay_other", "1000"]]) await put(k, v);
    await page.selectOption("[name=components_0_type]", "Product");
    await page.click("#save-g");
    assert.match(await page.textContent("#g-out .refusal"), /must be reviewed/);
    assert.equal(await page.inputValue("[name=components_0_name]"), "Sample widget");
    await page.check("[name=g_reviewed]");
    await page.click("#save-g");
    await page.waitForSelector("#g-out table");
    assert.match(await page.textContent("#g-out table"), /10650\.00/);
    await shot(page, `section-g-${size}`);
    await go(page, "print");
    await page.waitForSelector("[name=print_6765]");
    await page.setInputFiles("[name=k1_file]", `${WEB}../examples/1065-allocation-2025-synthetic-result.json`);
    await page.fill("[name=k1_ein]", "00-0000000");
    await page.fill("[name=k1_entity]", "Sample LP, 1 Main St, Anytown, ST 00000");
    for (const i of [0, 1]) { await page.fill(`[name=k1_${i}_tin]`, `000-00-000${i}`); await page.fill(`[name=k1_${i}_name]`, `Partner ${i}, Anytown`); }
    await page.click("#k1-load");
    assert.match(await page.textContent("#k1-out .refusal"), /Review every partner/);
    await page.check("[name=k1_reviewed]");
    await page.click("#k1-load");
    await page.waitForSelector("text=Loaded 2 partner K-1s");
    await shot(page, `k1-load-${size}`);
    await page.click("text=Show them in the print list");
    await page.waitForSelector("[name=print_1065sk1]");
    await context.close();
  }
  console.log("ok Section G entry and K-1s from an allocation workpaper");
}

// Audit Phase A (1.0.10): header year and draft label, grid row limit, duplicate warning, undo/redo, F2, Section G guard.
async function auditFixes(browser) {
  const { context, page } = await open(browser, "desktop");
  await go(page, "clients");
  await fillClient(page);
  const head = await page.textContent("main > div > p:first-of-type");
  assert.match(head, /tax year 2025/);
  assert.match(head, /Draft, not for filing/);
  await page.selectOption("[name=form]", "grid:w2");
  await page.waitForSelector(".gridview");
  await page.click('[aria-rowindex="2"] [data-col="0"]');
  await page.waitForSelector("[name=cell]");
  await page.keyboard.type("Sample Employer");
  await page.keyboard.press("Tab");
  await page.keyboard.type("1200");
  await page.keyboard.press("Enter");
  await page.waitForSelector("text=1040 line 1a: 1,200.00");
  await page.keyboard.press("ArrowUp");
  await page.click("button:text-is('Duplicate')");
  await page.waitForSelector("text=The copy is not reviewed");
  await page.waitForSelector("text=1040 line 1a: 2,400.00");
  await page.click("#grid-undo");
  await page.waitForSelector("text=1040 line 1a: 1,200.00");
  await page.click("#grid-redo");
  await page.waitForSelector("text=1040 line 1a: 2,400.00");
  await page.click("[name=cell]");
  await page.keyboard.press("F2");
  assert.equal(await page.evaluate(() => Boolean(document.activeElement.closest(".detail"))), true);
  // 2000 sales is the limit: Add row and Duplicate both refuse and change nothing.
  await page.selectOption("[name=form]", "grid:8949");
  await page.waitForSelector("text=Mark all reviewed");
  const csv = "box,description,acquired,sold,proceeds,cost,adjustment,code\n"
    + Array.from({ length: 2000 }, (_, i) => `A,${i + 1} sh. Sample Co.,01/02/2025,02/03/2025,100,90,,`).join("\n");
  await page.setInputFiles("[aria-label='CSV file']", { name: "sales.csv", mimeType: "text/csv", buffer: Buffer.from(csv) });
  await page.waitForFunction(() => document.querySelector(".gbar strong")?.textContent.startsWith("2000 "), null, { timeout: 120000 });
  await page.click("#grid-add");
  await page.waitForSelector("text=This grid holds at most 2000 rows.");
  await page.click("button:text-is('Duplicate')");
  await page.waitForTimeout(800);
  assert.match(await page.textContent(".gbar strong"), /^2000 /);
  await page.waitForFunction(async () => (await window.taxora.rpc("grid_list")).find((g) => g.key === "8949")?.rows === 2000, null, { timeout: 30000 });
  await context.close();
  await sectionGGuard(browser);
  console.log("ok audit fixes: header year and draft label, row limit, duplicate warning, undo/redo, F2, Section G guard");
}

// Section G edits that are not saved block Save and keep their entries. Only the one-person return has this Save.
async function sectionGGuard(browser) {
  const { context, page } = await open(browser, "desktop");
  await go(page, "start");
  await page.click("#start-return");
  await page.waitForSelector('[name="1040:p1:1z"]', { timeout: 60000 });
  await page.selectOption("[name=form]", "6765");
  await page.click("#section-g > summary");
  await page.click("[data-add=components]");
  await page.fill("[name=components_0_name]", "Unsaved widget");
  await page.selectOption("[name=form]", "1040");
  assert.equal(await page.inputValue("[name=form]"), "1040");
  await page.waitForSelector('[name="1040:p1:1z"]');
  await go(page, "start");
  await page.click("#save-return");
  const blockedDownloads = [];
  page.on("download", file => blockedDownloads.push(file));
  await page.click("#download-file");
  await page.waitForSelector("#save-out .refusal");
  assert.match(await page.textContent("#save-out .refusal"), /Section G has changes that are not saved/);
  assert.equal(blockedDownloads.length, 0);
  await context.close();
}

// Audit BUG-015 (1.0.10): optional encrypted recovery copy in this browser for the one-person return.
async function recoveryCopy(browser) {
  const { context, page } = await open(browser, "desktop");
  await go(page, "start");
  await page.waitForSelector("#start-return");
  await page.click("#start-return");
  await page.waitForSelector('[name="1040:p1:1z"]', { timeout: 60000 });
  await page.fill('[name="1040:p1:1z"]', "24680");
  await page.click("#save-screen");
  await page.waitForSelector("text=Kept in this page", { timeout: 60000 });
  await go(page, "start");
  await page.waitForSelector("#recovery-panel");
  assert.equal(await page.textContent("#recovery-status"), "Recovery copy: off.");
  await page.fill("[name=recovery-password-new]", "recovery pass 1");
  await page.click("#recovery-on");
  await page.waitForFunction(() => document.querySelector("#recovery-status")?.textContent.startsWith("Recovery copy: on."), null, { timeout: 60000 });
  assert.equal(await page.inputValue("[name=recovery-password-new]"), "");
  const stored = await page.evaluate(() => new Promise((resolve) => {
    const request = indexedDB.open("taxora");
    request.onsuccess = () => {
      const all = request.result.transaction("recovery").objectStore("recovery").getAll();
      all.onsuccess = () => resolve(all.result);
    };
  }));
  assert.equal(stored.length, 1);
  const text = JSON.stringify(stored[0]);
  for (const secret of ["24680", "recovery pass 1"]) assert.ok(!text.includes(secret), secret);
  // Reload: the return is gone from memory, and the recovery card asks for the recovery password.
  await page.reload();
  await page.waitForSelector("body[data-ready='1']", { timeout: 180000 });
  await go(page, "start");
  await page.waitForSelector("#recovery-card", { timeout: 60000 });
  await page.fill("[name=recovery-password]", "wrong recovery password");
  await page.click("#recovery-restore");
  await page.waitForSelector("#recovery-out .refusal", { timeout: 60000 });
  assert.match(await page.textContent("#recovery-out .refusal"), /wrong password/);
  await page.fill("[name=recovery-password]", "recovery pass 1");
  await page.click("#recovery-restore");
  await page.waitForSelector('[name="1040:p1:1z"]', { timeout: 60000 });
  assert.equal(await page.inputValue('[name="1040:p1:1z"]'), "24680");
  // Turning it off deletes the browser copy.
  await go(page, "start");
  await page.waitForSelector("#recovery-off:not([hidden])");
  await page.click("#recovery-off");
  await page.waitForFunction(() => document.querySelector("#recovery-status")?.textContent.startsWith("Recovery copy: off."), null, { timeout: 60000 });
  await context.close();
  console.log("ok recovery copy: off by default, encrypted in the browser, restored only with its password");
}

// Audit BUG-016 (1.0.10): preparer name and the read-only audit log viewer on the web.
async function historyAndPreparer(browser) {
  const { context, page } = await open(browser, "desktop");
  await go(page, "more/preparer");
  await page.waitForSelector("#preparer-name, [name=preparer-name]", { timeout: 30000 });
  await page.fill("[name=preparer-name]", "Pat Preparer");
  await page.click("#save-preparer");
  await page.waitForFunction(() => document.querySelector("#preparer-out")?.textContent.includes("Pat Preparer"), null, { timeout: 30000 });
  assert.match(await page.textContent("#preparer-out p"), /Pat Preparer/);
  await go(page, "start");
  await page.waitForSelector("#start-return");
  await page.click("#start-return");
  await page.waitForSelector('[name="1040:p1:1z"]', { timeout: 60000 });
  await page.fill('[name="1040:p1:1z"]', "1357");
  await page.click("#save-screen");
  await page.waitForSelector("text=Kept in this page", { timeout: 60000 });
  await go(page, "start");
  await page.waitForSelector("#audit-log");
  await page.click("#audit-log summary");
  await page.click("#show-audit");
  await page.waitForSelector("#audit-out table", { timeout: 30000 });
  const text = await page.textContent("#audit-out table");
  assert.match(text, /Pat Preparer/);
  assert.match(text, /save_draft/);
  await page.reload();
  await page.waitForSelector("body[data-ready='1']", { timeout: 180000 });
  await go(page, "more/preparer");
  await page.waitForSelector("[name=preparer-name]");
  assert.equal(await page.inputValue("[name=preparer-name]"), "Pat Preparer");
  await context.close();
  console.log("ok preparer name is kept and recorded, and the audit log shows history");
}

async function revisionsAndOpening(browser) {
  const { context, page } = await open(browser, "desktop");
  await go(page, "start");
  await page.waitForSelector("#start-return");
  await page.click("#start-return");
  await page.waitForSelector('[name="1040:p1:1z"]', { timeout: 60000 });
  await page.fill('[name="1040:p1:1z"]', "1357");
  await page.click("#save-screen");
  await page.waitForSelector("text=Kept in this page", { timeout: 60000 });
  await go(page, "entry");
  await page.waitForSelector('[name="1040:p1:1z"]', { timeout: 60000 });
  await page.fill('[name="1040:p1:1z"]', "2468");
  await page.click("#save-screen");
  await page.waitForSelector("text=Kept in this page", { timeout: 60000 });
  await go(page, "start");
  await page.waitForSelector("#revision-log");
  await page.click("#revision-log summary");
  await page.click("#show-revisions");
  await page.waitForSelector("#revision-out table", { timeout: 30000 });
  await page.selectOption("[name=revision]", "1");
  await page.click("#restore-revision");
  await page.waitForFunction(() => /Restored revision 1 as revision 3/.test(document.querySelector("#revision-out")?.textContent || ""),
    null, { timeout: 30000 });
  await go(page, "entry");
  await page.waitForSelector('[name="1040:p1:1z"]', { timeout: 60000 });
  assert.equal(await page.inputValue('[name="1040:p1:1z"]'), "1357");
  await go(page, "more/opening");
  await page.waitForSelector("[name=prior-opening]");
  await page.fill("[name=prior-opening]", JSON.stringify({
    schema: "taxora/prior-year-return/1", client_id: "1", tax_year: 2024,
    source: { return_id: "return-0001", revision_id: "rev-0001", source_kind: "taxora-draft", prepared_by: "synthetic" },
    carryforwards: [{ kind: "capital_loss", jurisdiction: "US", origin_year: 2023, key: "", amount: "1500.00" }],
    dependents: [], owners: [], prior_year_amounts: { "1040": { "11": "50000.00" } },
  }));
  await page.click("#save-opening");
  await page.waitForFunction(() => /Opening record kept/.test(document.querySelector("#opening-out")?.textContent || ""),
    null, { timeout: 30000 });
  const text = await page.textContent("#opening-out");
  assert.match(text, /Opening record kept: prior year 2024 to 2025/);
  assert.match(text, /Not posted/);
  await context.close();
  console.log("ok saved revisions restore and the prior-year opening record is kept unposted");
}

const suites = [calcMatchesDesktop, onePerson, clientsAndEntry, gridsAndPreview, sectionGAndK1s, auditFixes, recoveryCopy, historyAndPreparer, revisionsAndOpening, printing, offline, otherReturns, androidShell];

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
