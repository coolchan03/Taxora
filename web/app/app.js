import { send, rpc, h, refusal } from "./ui.js";
import { calcView } from "./calc.js";
import { clientsView } from "./clients.js";
import { entryView } from "./entry.js";
import { printView } from "./print.js";
import { moreView } from "./more.js";

const VIEWS = [["clients", "Clients", clientsView], ["entry", "Entry", entryView], ["print", "Print", printView], ["calc", "1040", calcView], ["more", "More", moreView]];
const main = document.getElementById("main");
const nav = document.getElementById("nav");

async function show() {
  const [id] = location.hash.slice(1).split("/");
  const [key, , render] = VIEWS.find((v) => v[0] === id) || VIEWS[0];
  for (const a of nav.children) a.toggleAttribute("aria-current", a.dataset.view === key);
  const root = h("div", null);
  main.replaceChildren(root);
  try { await render(root); }
  catch (error) { root.append(refusal(error)); }
}

async function start() {
  try {
    const { build, storage } = await send("boot");
    const about = await rpc("about");
    document.getElementById("scope").textContent = `Web ${about.version} - data stays on this device`;
    window.taxora = { build, storage, about, send, rpc };
    nav.replaceChildren(...VIEWS.map(([id, title]) => h("a", { href: `#${id}`, "data-view": id }, title)));
    addEventListener("hashchange", () => { show(); main.focus(); });
    await show();
    document.body.dataset.ready = "1";
  } catch (error) {
    main.replaceChildren(refusal(error));
    document.body.dataset.ready = "error";
  }
}

// The Android app serves these files from the APK, so it needs no service worker.
if ("serviceWorker" in navigator && location.hostname !== "appassets.androidplatform.net") {
  navigator.serviceWorker.register("sw.js").catch(() => {});
}
start();
