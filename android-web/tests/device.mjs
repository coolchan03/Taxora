// Uses the APK on a running emulator the way a person does. Run: node android-web/tests/device.mjs path/to/app.apk
// The APK is the shipped file, unchanged: no test hook, not debuggable, no permissions. The page can be inspected only
// because Google's emulator images are "userdebug" systems, where Android turns WebView inspection on for every app.
// System screens (file picker, print) are read and tapped from outside through adb. Synthetic data only.
import { type1040 } from "../../web/tests/type_1040.mjs";
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import assert from "node:assert/strict";

const require = createRequire(import.meta.url);
const { _android } = require(process.env.PLAYWRIGHT_PATH || "playwright");
const ROOT = fileURLToPath(new URL("../..", import.meta.url));
const SHOTS = `${ROOT}android-web/.cache/shots`;
const PYTHON = process.env.PYTHON || "python";
const PKG = "com.taxora.web";
const PASSWORD = "correct horse battery";
const APK = process.argv[2];
mkdirSync(SHOTS, { recursive: true });

const adb = (...args) => execFileSync("adb", args, { maxBuffer: 1 << 28 });
const shell = (command) => adb("shell", command).toString();
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const problems = [];
let count = 0;
const shot = (name) => writeFileSync(`${SHOTS}/${String(++count).padStart(2, "0")}-${name}.png`, adb("exec-out", "screencap", "-p"));

// ---- the system's own screens, through the accessibility tree ----
function nodes() {
  try {
    shell("uiautomator dump /sdcard/ui.xml");
    const xml = adb("exec-out", "cat", "/sdcard/ui.xml").toString();
    return [...xml.matchAll(/<node ([^>]*)>/g)].map(([, text]) => {
      const node = Object.fromEntries([...text.matchAll(/([\w-]+)="([^"]*)"/g)].map((m) => [m[1], m[2]]));
      const [x1, y1, x2, y2] = node.bounds.match(/\d+/g).map(Number);
      return { ...node, x: (x1 + x2) / 2, y: (y1 + y2) / 2 };
    });
  } catch { return []; }
}

async function native(what, test, seconds = 40) {
  let seen = [];
  for (const end = Date.now() + seconds * 1000; Date.now() < end; await sleep(700)) {
    seen = nodes();
    const found = seen.find(test);
    if (found) return found;
  }
  shot("missing");
  throw new Error(`no ${what} on the screen: ` + seen.map((n) => n.text || n["content-desc"] || n["resource-id"]).filter(Boolean).join(" | "));
}

async function tap(what, test) {
  const node = await native(what, test);
  shell(`input tap ${node.x} ${node.y}`);
  await sleep(800);
}

const label = (pattern) => (n) => pattern.test(n.text || "") || pattern.test(n["content-desc"] || "");

/** Save in Android's file picker, in Downloads, and bring the file back here. */
async function saveInPicker(name, screenshot, keep = false) {
  await native("file picker", (n) => /documentsui/.test(n.package) && n.text === name);
  shot(screenshot);
  await tap("Save button", (n) => /documentsui/.test(n.package) && /^save$/i.test(n.text));
  for (const end = Date.now() + 40000; Date.now() < end; await sleep(500)) {
    const size = shell(`stat -c %s '/sdcard/Download/${name}' 2>/dev/null || true`).trim();
    if (Number(size) > 0) break;
  }
  await sleep(1000);
  adb("pull", `/sdcard/Download/${name}`, `${SHOTS}/../${name}`);
  if (!keep) shell(`rm '/sdcard/Download/${name}'`);   // so that no later step can pass on this file
  return `${SHOTS}/../${name}`;
}

// ---- the app ----
const [device] = await _android.devices();
assert.ok(device, "no emulator");
device.setDefaultTimeout(180000);

async function launch() {
  shell(`monkey -p ${PKG} -c android.intent.category.LAUNCHER 1`);
  const view = await device.webView({ pkg: PKG }, { timeout: 120000 });
  const page = await view.page();
  page.setDefaultTimeout(60000);
  page.on("console", (m) => { if (m.type() === "error") problems.push(m.text()); });
  page.on("pageerror", (e) => problems.push(String(e)));
  page.on("dialog", () => {});   // left for the phone's own dialog, which is tapped below
  await page.waitForSelector("body[data-ready]", { timeout: 180000 });
  assert.equal(await page.getAttribute("body", "data-ready"), "1", await page.textContent("main"));
  return page;
}

const go = (page, view) => page.click(`nav a[data-view=${view}]`);

async function calculate1040(page) {
  const data = JSON.parse(readFileSync(`${ROOT}web/tests/case_1040.json`, "utf8"));
  const desktop = JSON.parse(execFileSync(PYTHON, [`${ROOT}web/tests/desktop_1040.py`], { encoding: "utf8" })).result.form1040;
  await go(page, "calc");
  await type1040(page, data);
  await page.click("#calc-run");
  await page.waitForSelector("#calc-out table");
  for (const [line, amount] of Object.entries(desktop)) {
    assert.equal(await page.textContent(`#calc-out [data-line="${line}"]`), String(amount), `line ${line}`);
  }
  await page.locator("#calc-out").scrollIntoViewIfNeeded();
  shot("calculated-1040");
  console.log("ok Form 1040 on the phone equals the desktop engine, line by line");
}

// Tap a page element through adb: its box in CSS pixels, times the device pixel ratio, from the WebView's corner.
async function tapField(page, selector) {
  const box = await page.locator(selector).boundingBox();
  const ratio = await page.evaluate(() => window.devicePixelRatio);
  const view = nodes().find((n) => n.class === "android.webkit.WebView");
  if (!box || !view) return;
  const [x1, y1] = view.bounds.match(/\d+/g).map(Number);
  shell(`input tap ${Math.round(x1 + (box.x + box.width / 2) * ratio)} ${Math.round(y1 + (box.y + box.height / 2) * ratio)}`);
}

async function createClient(page) {
  await go(page, "clients");
  shot("clients-empty");
  // One field through the phone's own keyboard path; the rest through the page.
  // The emulator's keyboard sometimes isn't ready when the text is sent (CI runs failed with an empty field
  // after every other step passed, also with one retry), so wait for the text and send it up to four times,
  // waiting longer each time for the keyboard to come up.
  // From the second try the field is also tapped through adb at its place on the screen, since a page click can
  // leave the WebView itself without Android's input focus, and then the typed text goes nowhere.
  // A system dialog (such as "System UI isn't responding" on a slow emulator) can hold Android's focus, so the
  // typed keys never reach the app: close such dialogs before each later try, and say where focus was if all fail.
  let typed = "";
  for (let attempt = 0; attempt < 5 && typed !== "C-100"; attempt++) {
    if (attempt) {
      try { shell("am broadcast -a android.intent.action.CLOSE_SYSTEM_DIALOGS"); } catch { /* not allowed here */ }
    }
    await page.click("[name=number]");
    if (attempt) await tapField(page, "[name=number]");
    await sleep(1500 + 1500 * attempt);
    if (attempt) await page.fill("[name=number]", "");
    shell("input text C-100");
    for (let i = 0; i < 10 && (typed = await page.inputValue("[name=number]")) !== "C-100"; i++) await sleep(500);
  }
  shot("keyboard-open");
  if (typed !== "C-100") {
    const grep = (out, re) => out.split("\n").filter((l) => re.test(l)).map((l) => l.trim()).join(" | ");
    console.log("keyboard typing did not reach the field; window focus:",
      grep(shell("dumpsys window windows"), /mCurrentFocus|mFocusedApp/),
      "; input method:", grep(shell("dumpsys input_method"), /mServedView|mInputShown|mCurId/),
      "; page focus:", await page.evaluate(() => document.activeElement && document.activeElement.name));
  }
  assert.equal(typed, "C-100");
  shell("input keyevent 111");
  await page.fill("[name=code]", "PRAC");
  await page.fill("[name=name]", "Practice Taxpayer");
  await page.fill("[name=label]", "Practice file");
  await page.fill("[name=password]", PASSWORD);
  await page.fill("[name=password2]", PASSWORD);
  await page.click("#create-client");
  await page.waitForSelector("[name=form]");
  await page.fill('[name="1040:p1:1z"]', "120000");
  await page.click("#save-screen");
  await page.waitForSelector("text=Saved, encrypted");
  shot("entry-saved");
}

async function unlock(page) {
  await go(page, "clients");
  await page.fill("#client-list input[type=password]", PASSWORD);
  await page.click("#client-list >> text=Unlock");
  await page.waitForSelector("[name=form]");
  await page.selectOption("[name=form]", "1040");   // the app shows the form used last
  await page.waitForSelector('[name="1040:p1:1z"]');
  assert.equal(await page.inputValue('[name="1040:p1:1z"]'), "120000");
}

async function calculateForm(page) {
  await page.selectOption("[name=form]", "4952");
  await page.fill('[name="4952:p1:1"]', "1000.00");
  await page.fill('[name="4952:p1:2"]', "250.00");
  await page.click("text=Calculate this form");
  await page.check("[name=reviewed]");
  await page.click("#calculate-screen");
  await page.waitForSelector("text=Calculated.");
  assert.equal(await page.inputValue('[name="4952:p1:3"]'), "1250.00");
  await page.click("#save-screen");
  await page.waitForSelector("text=Saved, encrypted");
  shot("calculated-4952");
  console.log("ok a form calculated and saved on its entry screen");
}

async function backAndRotate(page) {
  await go(page, "print");
  await page.waitForSelector("#make-pdf");
  shell("input keyevent 4");
  await page.waitForSelector("[name=form]");
  shell("settings put system accelerometer_rotation 0; settings put system user_rotation 1");
  await sleep(3000);
  shot("landscape");
  assert.ok(await page.evaluate(() => innerWidth > innerHeight), "did not rotate");
  assert.equal(await page.inputValue("[name=form]"), "4952");
  shell("settings put system user_rotation 0");
  await sleep(2000);
  console.log("ok Back returns to the previous screen; turning the phone keeps the client open");
}

async function print(page) {
  await go(page, "print");
  await page.uncheck("[name=print_4952]");
  await page.click("#make-pdf");
  await page.waitForSelector("#save-pdf, #print-out .refusal", { timeout: 120000 });
  await page.locator("#print-out").scrollIntoViewIfNeeded();
  shot("print-ready");
  await page.click("#save-pdf");
  const saved = await saveInPicker("taxora-2025-client.pdf", "picker-save-pdf");
  execFileSync(PYTHON, [`${ROOT}web/tests/desktop_print.py`, saved], { stdio: "inherit" });
  console.log("ok the saved PDF equals the desktop print");
  // Android's print screen, with its built-in "Save as PDF" printer.
  await page.click("button:text-is('Print')");
  await native("print screen", (n) => /printspooler/.test(n.package) && /page/i.test(n.text + n["content-desc"]));
  await tap("printer list", (n) => /destination_spinner$/.test(n["resource-id"]));
  await tap("Save as PDF printer", label(/^save as pdf$/i));
  await sleep(4000);
  shot("android-print-screen");
  await tap("print button", (n) => /printspooler/.test(n.package) && /print_button$/.test(n["resource-id"]));
  const name = (await native("file picker", (n) => /documentsui/.test(n.package) && /\.pdf/.test(n.text))).text;
  const printed = await saveInPicker(name, "picker-print-pdf");
  const text = execFileSync(PYTHON, ["-c",
    "import sys;from pypdf import PdfReader;p=PdfReader(sys.argv[1]).pages;print(len(p),p[0].extract_text())", printed], { encoding: "utf8" });
  assert.match(text, /^2 /);
  assert.match(text, /120000\.00/);
  console.log("ok printed through Android's print screen");
}

async function exportImport(page) {
  await go(page, "clients");
  const file = await page.evaluate(() => window.taxora.rpc("list_clients").then((r) => r.files[0]));
  await page.click("text=Export encrypted file");
  const path = await saveInPicker(file, "picker-export", true);
  execFileSync(PYTHON, ["-c", `import sys
sys.path.insert(0, ${JSON.stringify(ROOT)})
from taxora.encrypted_storage import EncryptedClientStore
with EncryptedClientStore.open_with_password(sys.argv[1], "${PASSWORD}") as store:
    screens = store.get_draft(2025)["data"]["screens"]
    assert store.client["client_number"] == "C-100" and screens["1040"]["1040:p1:1z"] == "120000", screens
    assert screens["4952"]["4952:p1:3"] == "1250.00", screens`, path], { stdio: "inherit" });
  console.log("ok the desktop code opens the exported client");
  // The confirmation blocks the page until it is answered, so the click is not awaited.
  const removing = page.click("#client-list >> text=Delete").catch(() => {});
  await native("delete confirmation", label(/cannot be undone/));
  assert.ok(!nodes().some(label(/appassets/)), "the question shows an internal address");
  shot("delete-confirm");
  await tap("OK", (n) => /^ok$/i.test(n.text));
  await removing;
  await page.waitForSelector("text=No clients yet");
  const choosing = page.click("[name=import]").catch(() => {});
  await tap("exported file in the picker", (n) => /documentsui/.test(n.package) && n.text === file);
  await choosing;
  await page.waitForFunction(() => document.querySelector("[name=import]").files.length === 1);
  await page.fill("[name=import-password]", PASSWORD);
  await page.click("button:text-is('Import')");
  await page.waitForSelector("#client-list");
  shot("imported");
  await unlock(page);
  console.log("ok export, delete, import");
}

function nothingReadableAtRest() {
  adb("root");
  adb("wait-for-device");
  for (const secret of ["Practice Taxpayer", PASSWORD, "SQLite format 3"]) {
    const utf16 = [...secret].map((c) => `${c}\\x00`).join("");
    const hits = shell(`grep -rlaE '${secret}' /data/data/${PKG}/app_webview/Default/IndexedDB || true`)
      + shell(`grep -rlaP '${utf16}' /data/data/${PKG}/app_webview/Default/IndexedDB 2>/dev/null || true`);
    assert.equal(hits.trim(), "", `"${secret}" is readable in ${hits}`);
  }
  // The search does look at the stored client: its encrypted container is found there.
  assert.notEqual(shell(`grep -rla TXENP /data/data/${PKG}/app_webview/Default/IndexedDB || true`).trim(), "", "stored client not found");
  console.log("ok nothing readable in the app's stored client files");
}

let failed = null;
try {
  // A fresh emulator is slow at first and its own home screen may stop responding; that dialog would cover the app.
  // Taxora's own hangs are still caught: the log is checked at the end.
  shell("settings put global hide_error_dialogs 1");
  shell("am wait-for-broadcast-idle");
  adb("install", "-r", APK);
  const info = shell(`dumpsys package ${PKG}`);
  assert.ok(!/DEBUGGABLE/.test(info), "the APK is debuggable");
  assert.ok(!/android\.permission\.INTERNET/.test(info), "the APK has INTERNET");
  console.log(shell("dumpsys webviewupdate").match(/Current WebView package.*/)?.[0], "| Android", device.model(), shell("getprop ro.build.version.release").trim());
  let page = await launch();
  await sleep(1500);
  shot("first-start");
  await calculate1040(page);
  await createClient(page);
  shell(`am force-stop ${PKG}`);
  await sleep(2000);
  page = await launch();
  await go(page, "clients");
  shot("relaunched-locked");
  await unlock(page);
  shot("reopened");
  console.log("ok client created, saved, app closed, reopened with its password");
  await calculateForm(page);
  await backAndRotate(page);
  await print(page);
  await exportImport(page);
  assert.deepEqual(problems, []);
  // The crash buffer holds every process on the emulator; only a crash of this app fails the run, and any
  // other crash is printed so the log shows which process it was.
  const crashes = adb("logcat", "-d", "-b", "crash").toString();
  if (/FATAL EXCEPTION/.test(crashes)) console.log("crash buffer:\n" + crashes);
  assert.ok(!/FATAL EXCEPTION[^\n]*\n[^\n]*Process: com\.taxora\.web\b/.test(crashes), "a crash of com.taxora.web was logged");
  assert.ok(!shell("logcat -d").includes(`ANR in ${PKG}`), "the app stopped responding");
  nothingReadableAtRest();
  console.log("ok no page errors and no crash");
} catch (error) {
  failed = error;
  try { shot("FAILED"); } catch { /* the emulator is gone */ }
  try { writeFileSync(`${SHOTS}/logcat.txt`, adb("logcat", "-d")); } catch { /* same */ }
}
if (failed) { console.error(failed, problems); process.exit(1); }
process.exit(0);
