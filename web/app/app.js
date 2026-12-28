import { send, rpc, h, refusal } from "./ui.js";
import { calcView } from "./calc.js";
import { clientsView } from "./clients.js";
import { startView } from "./start.js";
import { entryView } from "./entry.js";
import { printView } from "./print.js";
import { moreView } from "./more.js";

// The web app is for one person; the Android app keeps its client list.
const ANDROID = location.hostname === "appassets.androidplatform.net";
const FIRST = ANDROID ? ["clients", "Clients", clientsView] : ["start", "Return", startView];
// Reachable by address only: returns an earlier version stored in this browser.
const HIDDEN = ANDROID ? [] : [["clients", "Stored returns", clientsView]];
const VIEWS = [FIRST, ["entry", "Entry", entryView], ["print", "Print", printView], ["calc", "1040", calcView], ["more", "More", moreView]];
const main = document.getElementById("main");
const nav = document.getElementById("nav");

async function show() {
  const [id] = location.hash.slice(1).split("/");
  const [key, title, render] = [...VIEWS, ...HIDDEN].find((v) => v[0] === id) || VIEWS[0];
  for (const a of nav.children) {
    if (a.dataset.view === key) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  }
  document.title = `${title} - Taxora`;
  const root = h("div", null);
  main.replaceChildren(root);
  try { await render(root); }
  catch (error) { root.append(refusal(error)); }
}

// Our own line icons, one path each on a 24-unit grid; the words beside them carry the meaning.
const ICONS = { start: "M6 3h9l4 4v14H6zM14 3v5h5M9 13h7M9 17h7", clients: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21c0-4 3.5-6 8-6s8 2 8 6", entry: "M4 20h4L20 8l-4-4L4 16zM13 7l4 4",
  print: "M7 9V3h10v6M7 17H4V9h16v8h-3M7 14h10v7H7z", calc: "M5 3h14v18H5zM8 7h8M8 12h2M14 12h2M8 17h2M14 17h2", more: "M5 12h.01M12 12h.01M19 12h.01" };
function icon(id) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"), path = document.createElementNS(svg.namespaceURI, "path");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  path.setAttribute("d", ICONS[id]);
  svg.append(path);
  return svg;
}

// The user's choice wins over the system's light or dark setting; it is a display setting only, so plain local storage.
export function setTheme(value) {
  if (value) localStorage.setItem("taxora-theme", value); else localStorage.removeItem("taxora-theme");
  applyTheme();
}
function applyTheme() {
  const value = localStorage.getItem("taxora-theme");
  if (value) document.documentElement.dataset.theme = value; else delete document.documentElement.dataset.theme;
}
applyTheme();

addEventListener("keydown", (event) => {
  if (!(event.ctrlKey || event.metaKey) || event.altKey || event.key.toLowerCase() !== "s") return;
  const save = document.querySelector("#save-grid, #save-screen");
  if (save) { event.preventDefault(); save.click(); }
});

async function start() {
  try {
    const { build, storage } = await send("boot");
    const about = await rpc("about");
    document.getElementById("scope").textContent = `Web ${about.version} - data stays on this device`;
    window.taxora = { build, storage, about, send, rpc, home: `#${FIRST[0]}` };
    if (storage.ready) {
      const saved = localStorage.getItem("taxora-preparer");
      if (saved) { try { await rpc("set_preparer", { name: saved }); } catch { /* a bad saved name must not stop the app */ } }
    }
    nav.replaceChildren(...VIEWS.map(([id, title]) => h("a", { href: `#${id}`, "data-view": id }, icon(id), title)));
    addEventListener("hashchange", () => { show(); main.focus(); });
    await show();
    document.body.dataset.ready = "1";
  } catch (error) {
    main.replaceChildren(refusal(error), h("p", null, "Nothing was lost. Check the connection, then try again."),
      h("button", { type: "button", class: "primary", onclick: () => location.reload() }, "Try again"));
    document.body.dataset.ready = "error";
  }
}

// The Android app serves these files from the APK, so it needs no service worker.
if ("serviceWorker" in navigator && location.hostname !== "appassets.androidplatform.net") {
  navigator.serviceWorker.register("sw.js").catch(() => {});
}
start();
