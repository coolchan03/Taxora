// Other years, states and workpapers.
import { rpc, send, h, field, select, action, warning, table, raw, refusal } from "./ui.js";
import { saveFile, printFile } from "./files.js";
import { sectionForm } from "./sections.js";
import { setTheme } from "./app.js";
import { loadForms, pdfResult } from "./print.js";
import { form1040 } from "./filing1040.js";
import { flushDrafts, savedNote, typed2026 } from "./entry.js";

const json = (input, name) => {
  if (!input.value.trim()) return {};
  try { return JSON.parse(input.value); }
  catch { throw new Error(`${name}: the text is not valid JSON.`); }
};
const area = (name, placeholder) => h("textarea", { rows: "8", spellcheck: "false", name, placeholder });

const NAMES = { single: "Single", mfj: "Married filing jointly", mfs: "Married filing separately", hoh: "Head of household",
  qss: "Qualifying surviving spouse", yes: "Yes", no: "No", taxpayer: "You", spouse: "Spouse", partnership: "Partnership",
  s_corporation: "S corporation", trust: "Estate or trust", original: "Original shareholder", purchased: "Purchased",
  inherited: "Inherited", gift: "Gift" };

async function year2026(root) {
  const screens = await rpc("screens_2026_list");
  const picker = h("select", { name: "screen2026" }, [["Form 1065", /^1065/], ["Form 1120-S", /^1120s/], ["Individual and other forms", /^(?!1065|1120s)/]]
    .map(([label, keys]) => h("optgroup", { label }, screens.filter((s) => keys.test(s.key)).map((s) => h("option", { value: s.key }, s.title)))));
  picker.value = "1040";
  const body = h("div", null);
  const client = window.taxora.storage?.ready ? (await rpc("list_clients")).open : null;
  if (client) window.taxora.inSession = client.session;
  const load = async () => {
    const meta = screens.find((s) => s.key === picker.value);
    const fields = await rpc("screens_2026_fields", { key: meta.key });
    const given = client ? typed2026.get(meta.key) || await rpc("screens_2026_saved", { key: meta.key }) : {};
    if (meta !== screens.find((s) => s.key === picker.value)) return;   // another screen was chosen while this one loaded
    const inputs = {};
    const grid = h("div", { class: "grid" }, fields.map((f) => {
      const input = f.kind === "choice" ? select(["", ...f.choices.filter(Boolean)].map((c) => [c, NAMES[c] || c])) : h("input", { autocomplete: "off" });
      input.name = f.name;
      input.value = given[f.name.split(":").pop()] || given[f.name] || "";
      inputs[f.name] = input;
      return field(f.label, input);
    }));
    const values = () => Object.fromEntries(Object.entries(inputs).map(([k, v]) => [k, v.value]));
    const out = h("div", { "aria-live": "polite", id: "out2026" });
    const state = h("p", { class: "note", id: "state2026", role: "status" });
    const show = (text) => { if (state.textContent !== text) state.textContent = text; };
    const keep = async () => {
      if (!client) return;
      const now = typed2026.get(meta.key);
      if (!now) return;
      await rpc("screens_2026_save", { key: meta.key, values: now });
      if (typed2026.get(meta.key) !== now) return;   // typed again while saving
      typed2026.delete(meta.key);
      show(`Saved for 2026. ${savedNote()}`);
    };
    if (client) {
      show(typed2026.has(meta.key) ? "Changes on this screen are not saved yet."
        : Object.keys(given).length ? "Showing the saved 2026 entries." : "No 2026 entries are saved on this screen.");
      grid.addEventListener("input", () => { typed2026.set(meta.key, values()); show("Changes on this screen are not saved yet."); });
    }
    const save = client ? action(h("button", { type: "button", id: "save2026" }, "Save entries"), out, async () => {
      await keep();
      show(`Saved for 2026. ${savedNote()}`);
      return null;
    }) : null;
    const run = action(h("button", { type: "button", class: "primary", id: "run2026" }, "Calculate"), out,
      async () => h("pre", { tabindex: "0" }, (await rpc("screens_2026_run", { key: meta.key, values: values() })).text));
    const print = meta.printable ? action(h("button", { type: "button", id: "pdf2026" }, "Make review PDF"), out, async () => {
      await loadForms("2026", Object.values(window.taxora.build.forms["2026"] || {}));
      if (client) {   // the printed header comes from the saved names screen
        await flushDrafts();
        if (!typed2026.has(meta.key)) show(`Saved for 2026. ${savedNote()}`);
      }
      const made = await rpc("screens_2026_pdf", { key: meta.key, values: values() });
      return pdfResult(made.path, "taxora-2026-review.pdf", made.manifest);
    }) : h("p", { class: "note" }, meta.note
      || "No checked 2026 print map; copy the results onto the official form.");
    body.replaceChildren(grid, h("div", { class: "actions" }, run, save, print), client ? state
      : h("p", { class: "note", id: "state2026" }, "These entries are not kept. ", h("a", { href: window.taxora.home }, "Start or open a return"), " to save them."), out);
  };
  picker.addEventListener("change", load);
  root.append(warning("2026 results are a review copy, not for filing. Several 2026 forms and instructions are not published."),
    field("2026 screen", picker), body);
  await load();
}

async function priorYears(root) {
  const info = await rpc("prior_years_list");
  const year = select(info.years.map(String).reverse(), "2023", { name: "prior_year" });
  const status = select(info.statuses, "single", { name: "prior_status" });
  const body = h("div", null);
  const load = async () => {
    body.replaceChildren(h("p", { role: "status" }, "Loading..."));
    const { sections } = await rpc("prior_year_screen", { year: Number(year.value) });
    const form = sectionForm(sections, { open: 2 });
    const out = h("div", { "aria-live": "polite", id: "prior-out" });
    const run = action(h("button", { type: "button", class: "primary", id: "run-prior" }, "Calculate"), out, async () => {
      const result = await rpc("prior_year_run", { year: Number(year.value), status: status.value, values: form.values() });
      return result.tables.flatMap((t) => [h("h2", null, t.title),
        table(["Line", "Printed caption", "Amount"], t.rows.map(([line, text, amount]) => [line, text, h("span", { class: "money", "data-line": line }, amount)]))]);
    });
    const printable = Number(year.value) >= 2010 && Number(year.value) <= 2017;
    const print = printable ? action(h("button", { type: "button", id: "print-prior" }, "Make review PDF"), out, async () => {
      const made = await rpc("prior_year_pdf", { year: Number(year.value), status: status.value, values: form.values() });
      return pdfResult(made.path, `taxora-${year.value}-review.pdf`, made.manifest);
    }) : null;
    body.replaceChildren(form.node, h("div", { class: "actions save-bar" }, run, print), out);
  };
  year.addEventListener("change", load);
  root.append(warning("Calculation for Form 1040 and its Schedules 1 to 5, B, C and SE. 2010-2017 can make a review-copy PDF; 2018-2023 are calculation only. Nothing is saved, and this is never a complete return."),
    h("div", { class: "grid" }, field("Tax year", year, "Changing the year starts a new, empty screen."), field("Filing status", status)), body);
  await load();
}

function openingSummary(opening) {
  const carry = opening.carryforwards.length ? table(["Kind", "Jurisdiction", "Origin year", "Key", "Amount"],
    opening.carryforwards.map((c) => [c.kind, c.jurisdiction, String(c.origin_year), c.key || "-", c.amount]))
    : h("p", null, "No carryforwards.");
  const people = opening.dependents.length ? opening.dependents.map((d) => d.name).join(", ") : "None entered.";
  const owners = opening.owners.length ? opening.owners.map((o) => `${o.owner_id} (${o.ownership_pct}%)`).join(", ") : "None entered.";
  return h("div", null,
    h("p", null, `Opening record kept: prior year ${opening.prior_tax_year} to ${opening.tax_year}. From ${opening.source.return_id} revision ${opening.source.revision_id}; input digest ${opening.source.input_digest.slice(0, 12)}.`),
    h("p", null, "Not posted: nothing here changes current-year amounts. Review every item before using it."),
    h("p", null, `Dependents: ${people}`), h("p", null, `Owners: ${owners}`), carry);
}

async function priorOpening(root) {
  const text = area("prior-opening", "{ }");
  const file = h("input", { type: "file", accept: "application/json,.json" });
  file.addEventListener("change", async () => { if (file.files[0]) text.value = await file.files[0].text(); });
  const replace = h("input", { type: "checkbox", name: "replace-opening" });
  const out = h("div", { "aria-live": "polite", id: "opening-out" });
  const save = action(h("button", { type: "button", class: "primary", id: "save-opening" }, "Keep opening record"), out, async () => {
    if (!text.value.trim()) throw new Error("Choose a prior-year return package file first.");
    let prior;
    try { prior = JSON.parse(text.value); } catch { throw new Error("The prior-year return package is not valid JSON."); }
    const made = await rpc("import_prior_year", { prior, replace: replace.checked });
    return openingSummary(made);
  });
  root.append(h("p", null, "Keep a validated prior-year opening record for the open client. Only prior-year facts and carryforward origins are kept; nothing is posted to current-year amounts."),
    h("div", { class: "grid" }, field("Prior-year return package (JSON file)", file), field("Replace an existing opening record", replace)),
    field("Prior-year return JSON", text), h("div", { class: "actions" }, save), out);
  try {
    const current = await rpc("prior_year_opening");
    out.replaceChildren(current ? openingSummary(current) : h("p", null, "No prior-year opening record is kept for the open client."));
  } catch (error) {
    out.replaceChildren(refusal(error));
  }
}

// A stamped draft first; then the name of the person who checked it makes the copy to mail.
// `request` returns { form, text, blanks } for what is on screen now.
function filingBlock(request) {
  const out = h("div", { "aria-live": "polite", class: "filing-out" }), done = h("div", { "aria-live": "polite", class: "filing-final" });
  const reviewer = h("input", { name: "reviewer", autocomplete: "name" });
  let digest = "";
  const result = async (made, name, lead) => {
    const bytes = await send("get", { path: made.path });
    return [h("p", null, `${lead} ${made.message}`),
      h("div", { class: "actions" }, h("button", { type: "button", onclick: () => saveFile(name, bytes, "application/pdf") }, `Save ${name}`),
        window.TaxoraAndroid ? h("button", { type: "button", onclick: () => printFile(name, bytes) }, "Print") : null)];
  };
  const draft = action(h("button", { type: "button", class: "make-draft" }, "Make draft to check"), out, async () => {
    done.replaceChildren();
    digest = "";
    const made = await rpc("filing_copy", await request());
    digest = made.digest;
    return result(made, "draft.pdf", "Draft made. Check every page.");
  });
  const approve = action(h("button", { type: "button", class: "primary approve-copy" }, "Approve and make filing copy"), done, async () => {
    if (!reviewer.value.trim()) throw new Error("Type the name of the person who checked the draft.");
    const made = await rpc("filing_copy", { ...(await request()), reviewer: reviewer.value.trim(), digest });
    return result(made, "filing-copy.pdf", "Filing copy made.");
  });
  return h("div", null, h("div", { class: "actions" }, draft), out,
    field("Checked by", reviewer, "Approving removes the draft stamp. It records that you checked this draft."),
    h("div", { class: "actions" }, approve), done);
}

const RETURNS = [["1040", "Form 1040 (simple)"], ["1065", "Form 1065"], ["1120", "Form 1120 (simple)"], ["1120h", "Form 1120-H"],
  ["1120s", "Form 1120-S (simple)"],
  ["ms-80-105", "Mississippi 80-105 (simple)"], ["la-it540", "Louisiana IT-540 (simple)"]];

async function filing(root) {
  const form = select(RETURNS, "1040", { name: "filing-form" });
  const entry = select([["type", "Type a 2025 return"], ["simple", "Type a 2026 return"], ["file", "Use a return file as it is"]], "type", { name: "filing-entry" });
  const file = h("input", { type: "file", accept: "application/json,.json", name: "filing-file" });
  const text = area("filing-json", "");
  const blanks = h("input", { type: "file", accept: "application/pdf", multiple: true, name: "filing-blanks" });
  const loaded = h("div", { "aria-live": "polite", class: "file-out" });
  const typed = await form1040();
  const typing = () => form.value === "1040" && entry.value === "type";
  file.addEventListener("change", async () => {
    loaded.replaceChildren();
    if (!file.files[0]) return;
    const content = await file.files[0].text();
    try {
      if (typing()) await typed.load(content);
      else text.value = content;
      loaded.replaceChildren(h("p", { role: "status" }, `${file.files[0].name} is loaded.`));
    } catch (error) {
      loaded.replaceChildren(refusal(error));
    }
  });
  const request = async () => {
    const content = typing() ? await typed.text() : text.value;
    if (!content.trim()) throw new Error("Load or paste the return file first.");
    if (!/^(ms|la)-/.test(form.value)) {
      const year = /"tax_year"\s*:\s*2026/.test(content) ? "2026" : "2025";
      await loadForms(year, Object.values(window.taxora.build.forms[year] || {}));
    }
    return { form: form.value, text: content, blanks: await uploaded(blanks.files) };
  };
  const how = field("How to enter it", entry), contents = field("Return file contents", text);
  const states = field("Official state PDFs", blanks, "Download them from the state's website first.");
  const simple = await entryForm(text, () => show());
  const block = h("div", null);
  const show = () => {
    how.hidden = form.value !== "1040";
    typed.node.hidden = !typing();
    contents.hidden = typing();
    simple.hidden = form.value !== "1040" || entry.value !== "simple";
    states.hidden = !/^(ms|la)-/.test(form.value);
    block.replaceChildren(filingBlock(request));   // a draft belongs to the return it was made from
  };
  form.addEventListener("change", show);
  entry.addEventListener("change", show);
  show();
  root.append(h("p", null, "Print a return to mail. Enter the return, check the draft, then approve it."),
    h("div", { class: "grid" }, field("Return type", form), how, field("Load a return file", file), states), loaded,
    typed.node, simple, contents, block);
}

// A simple Form 1040 typed on screen; it writes the same return file a person could load.
async function entryForm(target, chose) {
  const { sections } = await rpc("individual_entry_fields");
  const inputs = {};
  const control = ([name, label, kind]) => {
    if (kind === "bool") {
      const box = h("input", { type: "checkbox", name });
      inputs[name] = () => (box.checked ? "1" : "");
      return h("label", { class: "check" }, box, " " + label);
    }
    const input = Array.isArray(kind) ? select(["", ...kind].map((c) => [c, NAMES[c] || c]))
      : h("input", { autocomplete: "off" });
    input.name = name;
    if (name === "tax_year") input.value = "2026";
    inputs[name] = () => input.value;
    return field(label, input);
  };
  const out = h("div", { "aria-live": "polite", id: "entry-out" });
  const use = action(h("button", { type: "button", class: "primary", id: "use-entries" }, "Put into the return file"), out, async () => {
    const values = Object.fromEntries(Object.entries(inputs).map(([name, get]) => [name, get()]));
    target.value = await rpc("individual_entry_build", { values });
    chose();
    return h("p", null, "Added below. Make the draft to check it.");
  });
  return h("details", { id: "entry-1040", open: true }, h("summary", null, "Fill in a simple 2026 Form 1040"),
    sections.map(([title, fields], i) => h("details", { open: i < 3 }, h("summary", null, title),
      h("div", { class: "grid" }, fields.map(control)))),
    h("div", { class: "actions" }, use), out);
}

async function uploaded(files) {
  const paths = [];
  for (const [i, file] of [...files].entries()) {
    const path = `/tmp/inbox/blank-${i}.pdf`;
    await send("put", { path, bytes: await file.arrayBuffer() });
    paths.push(path);
  }
  return paths;
}

async function states(root) {
  const list = await rpc("state_list");
  const cover = await rpc("state_coverage");
  const rows = cover.states.map((s) => [s.code, s.entry_forms ? String(s.entry_forms) : "-", s.printing_forms ? String(s.printing_forms) : "-",
    s.label + (s.unverified_sources ? " (third-party copies, unverified)" : "") + (s.individual_income_tax_note ? ` - ${s.individual_income_tax_note}` : "")]);
  const on = h("input", { type: "checkbox", name: "states_on" });
  const picker = select(list.map((s) => [s.key, s.key + (s.unverified ? " (unverified)" : "")]), list[0].key, { name: "state" });
  const body = h("div", null);
  const load = async () => {
    body.replaceChildren();
    if (!on.checked) return;
    const meta = list.find((s) => s.key === picker.value);
    const { fields, template } = await rpc("state_fields", { key: meta.key, enabled: true });
    const inputs = {};
    const grid = h("div", { class: "grid" }, fields.map((f) => {
      if (f.kind === "bool") {
        const box = h("input", { type: "checkbox", name: f.name });
        box.checked = f.default === "1";
        inputs[f.name] = () => (box.checked ? "1" : "");
        return h("label", { class: "check" }, box, " " + f.caption);
      }
      const input = f.kind === "choice" ? select(["", ...f.choices]) : h("input", { autocomplete: "off", value: f.default });
      input.name = f.name;
      inputs[f.name] = () => input.value;
      return field(f.caption + (f.required ? " (required)" : ""), input);
    }));
    const values = () => Object.fromEntries(Object.entries(inputs).map(([k, get]) => [k, get()]));
    const out = h("div", { "aria-live": "polite", id: "state-out" });
    const run = action(h("button", { type: "button", class: "primary", id: "run-state" }, "Calculate"), out, async () => {
      const result = await rpc("state_compute", { key: meta.key, values: values(), enabled: true });
      return [warning(result.label), table(["Line", "Value"], result.rows)];
    });
    let print = null;
    if (template) {
      const blank = h("input", { type: "file", accept: "application/pdf", name: "template", multiple: true });
      print = h("div", null, field(`Blank official PDF for printing (${template.file})`, blank, `From ${template.url}`),
        h("div", { class: "actions" }, action(h("button", { type: "button" }, "Make review PDF"), out, async () => {
          if (!blank.files[0]) throw new Error("Choose the blank official PDF first.");
          await send("put", { path: "/tmp/inbox/state.pdf", bytes: await blank.files[0].arrayBuffer() });
          const made = await rpc("state_pdf", { key: meta.key, values: values(), template: "/tmp/inbox/state.pdf", enabled: true });
          const bytes = await send("get", { path: made.path });
          return [h("p", null, `Printed ${made.printed.length} amounts. Names, check boxes and schedules are blank.`
              + (made.missed.length ? ` Copy by hand: ${made.missed.join(", ")}.` : "")),
            h("button", { type: "button", onclick: () => saveFile("state-review.pdf", bytes, "application/pdf") }, "Save PDF"),
            window.TaxoraAndroid ? h("button", { type: "button", onclick: () => printFile("state-review.pdf", bytes) }, "Print") : null];
        })),
        h("h2", null, "Copy to mail"),
        h("p", { class: "note" }, "Prints the computed amounts and any schedules. Add names, SSN or EIN, address, check boxes and signature yourself. Choose every official PDF the form needs above."),
        filingBlock(async () => {
          if (!blank.files.length) throw new Error("Choose the blank official PDF first.");
          return { form: "state", text: JSON.stringify({ form: meta.key, values: values() }), blanks: await uploaded(blank.files) };
        }));
    }
    body.replaceChildren(warning(meta.unverified ? list.find((s) => s.key === meta.key).label : meta.label),
      grid, h("div", { class: "actions" }, run), print || "", out);
  };
  on.addEventListener("change", load);
  picker.addEventListener("change", load);
  root.append(warning(cover.note),
    h("details", { id: "state-coverage" }, h("summary", null, `Coverage status for all ${cover.states.length} states and DC`),
      table(["State", "Entry screens", "Can print", "Status (never filing-ready)"], rows)),
    warning("State returns are unsupported in this version, as on the desktop: partial, not reviewed by a second person."),
    h("label", { class: "check" }, on, " Turn on state workpapers for this screen"), field("State form", picker), body);
}

async function workpapers(root) {
  const routes = await rpc("routes");
  const route = select(routes, routes[0], { name: "route" });
  const text = area("workpaper", "{ }");
  const file = h("input", { type: "file", accept: "application/json,.json" });
  file.addEventListener("change", async () => { if (file.files[0]) text.value = await file.files[0].text(); });
  const digest = h("input", { name: "digest", autocomplete: "off", spellcheck: "false" });
  const out = h("div", { "aria-live": "polite", id: "route-out" });
  const run = action(h("button", { type: "button", class: "primary", id: "run-route" }, "Calculate"), out, async () => {
    const { output } = await rpc("run_route", { route: route.value, text: text.value, review_digest: digest.value });
    return [h("button", { type: "button", onclick: () => saveFile(`taxora-${route.value}.txt`, new TextEncoder().encode(output), "text/plain") }, "Save output"),
      h("pre", { tabindex: "0" }, output)];
  });
  root.append(h("p", null, "The desktop command-line calculations. Give the same JSON file the desktop takes. Nothing is saved."),
    h("div", { class: "grid" }, field("Calculation", route), field("Load a JSON file", file),
      field("Review digest (only where the desktop needs --review-digest)", digest)),
    field("Workpaper JSON", text), h("div", { class: "actions" }, run), out);
}

async function preparer(root) {
  const name = h("input", { name: "preparer-name", autocomplete: "off", maxlength: "80", value: localStorage.getItem("taxora-preparer") || "" });
  const out = h("div", { "aria-live": "polite", id: "preparer-out" });
  const save = action(h("button", { type: "submit", class: "primary", id: "save-preparer" }, "Save preparer name"), out, async () => {
    const made = await rpc("set_preparer", { name: name.value });
    name.value = made.name;
    if (made.name) localStorage.setItem("taxora-preparer", made.name); else localStorage.removeItem("taxora-preparer");
    return h("p", null, made.name ? `Preparer name saved: ${made.name}. New saves record this name in the audit log.`
      : "Preparer name cleared. New saves record 'unknown'.");
  });
  root.append(h("p", null, "The preparer name is recorded in the audit log of the open client and its History list. This browser keeps it for your next visit. It is not encrypted outside the client file."),
    h("form", { onsubmit: (e) => e.preventDefault() }, h("div", { class: "grid" }, field("Preparer name", name)),
      h("div", { class: "actions" }, save), out));
}

async function about(root) {
  const info = window.taxora.about;
  const crypto = window.taxora.storage.ready ? "Client files: the desktop's AES-256-GCM container with scrypt." : window.taxora.storage.reason;
  const theme = select([["", "Same as this device"], ["light", "Light"], ["dark", "Dark"]], localStorage.getItem("taxora-theme") || "", { name: "theme" });
  theme.addEventListener("change", () => setTheme(theme.value));
  root.append(field("Appearance", theme));
  root.append(h("p", null, `Taxora ${info.version}. The desktop Python engine runs in this window. Nothing is sent anywhere.`),
    h("p", null, crypto),
    h("h2", null, "Not in the web and Android versions"),
    h("ul", null, ["Reading scans and photos (OCR) and the local AI assistant", "The HOA (1120-H) workpaper viewer and evidence records (the two qualification tests are here)",
      "Return revision binding, linked client database and MCP tools", "2024 official-form printing", "E-filing (not in the desktop either)"]
      .map((t) => h("li", null, t))),
    h("h2", null, "Forms printed from a 2026 revision for 2025 (unverified)"),
    h("ul", null, Object.values(info.unverified_2025).map((t) => h("li", null, t))));
}

// Read a text PDF, then a named person approves each value into the open client's return.
async function documents(root) {
  const file = h("input", { type: "file", accept: "application/pdf", name: "document" });
  const tins = h("input", { name: "taxpayer-tins", autocomplete: "off" });
  const reviewer = h("input", { name: "approver", autocomplete: "name", value: localStorage.getItem("taxora-preparer") || "" });
  const accept = h("input", { type: "checkbox", name: "accept-flags" }), overwrite = h("input", { type: "checkbox", name: "overwrite" });
  const out = h("div", { "aria-live": "polite", id: "documents-out" }), list = h("div", null);
  let picked = () => [];
  const load = async () => {
    const { entries } = await rpc("approvals_list");
    const boxes = entries.map((e) => [h("input", { type: "checkbox", "data-line": e.line }), e]);
    picked = () => boxes.filter(([box]) => box.checked).map(([, e]) => e.id);
    list.replaceChildren(entries.length ? h("ul", { class: "list" }, boxes.map(([box, e]) => h("li", null,
      h("label", { class: "check" }, box, " ", h("strong", null, `${e.line}  ${e.value}`), ` - ${e.status}, from ${e.source}`),
      h("small", null, e.text), e.flags.length ? h("small", { class: "error" }, `Check: ${e.flags.join(", ")}`) : null)))
      : h("p", null, "Nothing is waiting for approval."));
  };
  const said = (made) => h("p", null, [made.written.length ? `Written: ${made.written.join(", ")}.` : "",
    made.cleared.length ? `Cleared: ${made.cleared.join(", ")}.` : "",
    made.skipped.length ? `Not applied: ${made.skipped.join("; ")}.` : "",
    !(made.written.length || made.cleared.length || made.skipped.length) ? "Nothing on the return changed." : ""].join(" "));
  const read = action(h("button", { type: "button", class: "primary", id: "read-document" }, "Read document"), out, async () => {
    if (!file.files[0]) throw new Error("Choose a PDF first.");
    await send("put", { path: "/tmp/inbox/document.pdf", bytes: await file.files[0].arrayBuffer() });
    const made = await rpc("approvals_import", { path: "/tmp/inbox/document.pdf", tins: tins.value });
    await load();
    return [h("p", null, made.message), ...made.problems.map((p) => warning(p))];
  });
  const approve = action(h("button", { type: "button", class: "primary", id: "approve-values" }, "Approve selected"), out, async () => {
    const made = await rpc("approvals_approve", { ids: picked(), reviewer: reviewer.value, accept_flags: accept.checked, overwrite: overwrite.checked });
    await load();
    return said(made);
  });
  const remove = action(h("button", { type: "button", id: "remove-values" }, "Reject or withdraw selected"), out, async () => {
    const made = await rpc("approvals_remove", { ids: picked(), reviewer: reviewer.value, overwrite: overwrite.checked });
    await load();
    return said(made);
  });
  root.append(h("p", null, "Reads PDFs that contain text, such as a W-2 or 1099 downloaded from a payroll or bank site. Scans and photos need the desktop program. Nothing reaches the return until you approve it. Works on a saved 2025 client (1040, 1065, 1120 or 1120-S)."),
    h("div", { class: "grid" }, field("Document (PDF)", file), field("Taxpayer SSN or EIN, comma separated (not kept)", tins)),
    h("div", { class: "actions" }, read), list,
    h("div", { class: "grid" }, field("Approved by", reviewer)),
    h("label", { class: "check" }, accept, " I have checked the values that carry warnings"),
    h("label", { class: "check" }, overwrite, " Replace or add amounts already on the return"),
    h("div", { class: "actions" }, approve, remove), out);
  try { await load(); } catch (error) { list.replaceChildren(refusal(error)); }
}

// The two section 528 tests from the Form 1120-H instructions (Items B and C).
async function hoa(root) {
  const names = [["gross_income", "Gross income"], ["exempt_function_income", "Exempt function income"],
    ["expenditures", "All expenditures"], ["qualifying_expenditures", "Spent on association property"]];
  const inputs = Object.fromEntries(names.map(([name]) => [name, h("input", { name, inputmode: "decimal", autocomplete: "off" })]));
  const out = h("div", { "aria-live": "polite", id: "hoa-out" });
  const run = action(h("button", { type: "submit", class: "primary", id: "run-hoa" }, "Check"), out, async () => {
    const made = await rpc("hoa_qualify", Object.fromEntries(names.map(([name]) => [name, inputs[name].value])));
    const line = (title, met, ratio, need) => h("p", null, `${title}: ${met ? "met" : "not met"}${ratio ? ` (${(Number(ratio) * 100).toFixed(2)}%, needs ${need}%)` : ""}`);
    return [h("p", null, h("strong", null, made.qualifies ? "Both tests are met." : "The association does not qualify to file Form 1120-H.")),
      line("60% gross income test", made.gross_income_test_met, made.gross_income_ratio, 60),
      line("90% expenditure test", made.expenditure_test_met, made.expenditure_ratio, 90),
      h("p", { class: "note" }, "These two tests only. Which income is exempt function income is your judgment.")];
  });
  root.append(h("form", { onsubmit: (e) => e.preventDefault() },
    h("div", { class: "grid" }, names.map(([name, title]) => field(title, inputs[name]))), h("div", { class: "actions" }, run)), out);
}

const SECTIONS = [["hoa", "HOA qualification (1120-H)", hoa], ["documents", "Read a document and approve", documents], ["filing", "Filing copies (to mail)", filing], ["2026", "Tax year 2026", year2026], ["prior", "Tax years 2018-2023", priorYears],
  ["opening", "Prior-year opening (rollover)", priorOpening], ["states", "State returns", states],
  ["workpapers", "Workpapers (JSON)", workpapers], ["preparer", "Preparer name", preparer], ["about", "About and limits", about]];

export async function moreView(root) {
  const [, id] = location.hash.slice(1).split("/");
  const found = SECTIONS.find((s) => s[0] === id);
  if (!found) {
    root.append(h("h1", null, "More"), h("ul", { class: "list" }, SECTIONS.map(([key, title]) =>
      h("li", null, h("a", { href: `#more/${key}`, class: "row" }, title)))));
    return;
  }
  root.append(h("p", null, h("a", { href: "#more", class: "link" }, "Back to More")), h("h1", null, found[1]));
  await found[2](root);
}
