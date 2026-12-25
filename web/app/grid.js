import { rpc, h, field, fieldError, select, refusal, toast } from "./ui.js";

// Spreadsheet entry, the web form of taxora/ui/grid_screen.py. Python figures and checks everything; this file only shows it.
// Only the rows in sight are in the page, so 500 rows scroll as easily as 5.
const SETTLE = 350, AUTOSAVE = 2500, BUFFER = 4;
const money = (text) => (/^-?\d+(\.\d+)?$/.test(text) ? text.replace(/\B(?=(\d{3})+(?!\d)(?<!\.\d*))/g, ",") : text);
const blank = (row) => !Object.values(row).some((v) => (Array.isArray(v) ? v.length : v));

export function gridView(data, { onChange, onPlace, onJump, state }) {
  const parts = data.sections.flatMap((s) => s.parts);
  const columns = parts.filter((p) => p.col);
  const isMoney = (p) => p.kind === "money" || p.kind === "computed";
  let rows = data.rows.length ? data.rows : [{}];
  let info = data, row = 0, col = 0, timer = 0, saver = 0, editing = null;
  // Draft revision of the rows on screen. A reply is applied only while it is still the latest revision,
  // and every write goes through one ordered chain, so slow replies never overwrite newer typing.
  let rev = 0, savedRev = -1, chain = Promise.resolve(), undoStack = [], redoStack = [];
  const openId = data.open_id, MAX = Number(data.max) || 0;
  const limitText = () => `This grid holds at most ${MAX} rows.`;

  const template = "56px " + columns.map((c, i) => (i ? `${c.col}px` : `minmax(${c.col}px,1fr)`)).join(" ");
  const width = 56 + columns.reduce((a, c) => a + c.col, 0);
  const line = (role, cells, attrs) => {
    const node = h("div", { role, ...attrs }, cells);
    node.style.gridTemplateColumns = template;
    node.style.minWidth = `${width}px`;
    return node;
  };
  const head = line("row", [h("div", { role: "columnheader" }, "Row"),
    ...columns.map((c) => h("div", { role: "columnheader", class: isMoney(c) ? "num" : null }, c.label))], { class: "ghead", "aria-rowindex": 1 });
  const space = h("div", { class: "gspace", role: "rowgroup" });
  space.style.minWidth = `${width}px`;
  const foot = line("row", [], { class: "gfoot" });
  const box = h("div", { class: "gbox", role: "grid", "aria-label": data.title, "aria-colcount": columns.length + 1 }, head, space, foot);

  const count = h("strong", null);
  const flow = h("div", { class: "flow" });
  const detail = h("div", { class: "detail" });
  const status = h("span", { class: "note", role: "status" });
  const problem = h("div", null);
  const button = (text, run, attrs) => h("button", { type: "button", onclick: run, ...attrs }, text);
  const undo = button("Undo", () => step(-1), { disabled: true, id: "grid-undo", title: "Undo (Ctrl+Z)" });
  const redo = button("Redo", () => step(1), { disabled: true, id: "grid-redo", title: "Redo (Ctrl+Y)" });
  const csv = h("input", { type: "file", accept: ".csv,.txt,text/csv,text/plain", hidden: true, "aria-label": "CSV file" });
  csv.addEventListener("change", async () => { if (csv.files[0]) await paste(await csv.files[0].text(), columns[0].id); csv.value = ""; });
  const bar = h("div", { class: "actions gbar" }, count, button("Add row", add, { id: "grid-add" }), button("Duplicate", duplicate),
    button("Import CSV", () => csv.click()), csv,
    data.key === "8949" ? button("Mark all reviewed", () => { for (const r of rows) if (!blank(r)) r.reviewed = "X"; rebuilt(row); }) : null,
    h("span", { class: "grow" }), undo, redo, button("Delete row", remove, { class: "danger" }));

  const lineHeight = () => parseFloat(getComputedStyle(box).getPropertyValue("--row")) || 40;
  const show = (r, c) => {
    if (c.kind === "computed") return money(info.computed[r]?.[c.id] || "");
    if (c.kind === "list") return (rows[r][c.id] || []).map((i) => c.fields.map((f) => i[f.id]).filter(Boolean).slice(0, 3).join(" ")).join("; ");
    return c.kind === "money" ? money(rows[r][c.id] || "") : rows[r][c.id] || "";
  };
  const mark = (r) => (info.notes.some((n) => n[0] === r && n[3] === "error") ? " !" : info.notes.some((n) => n[0] === r && n[3] === "check") ? " ?" : "");

  function draw() {
    const height = lineHeight();
    space.style.height = `${rows.length * height}px`;
    box.setAttribute("aria-rowcount", rows.length + 2);
    const top = Math.max(0, Math.floor(box.scrollTop / height) - BUFFER);
    const end = Math.min(rows.length, top + Math.ceil(box.clientHeight / height) + 2 * BUFFER);
    const keep = editing?.closest("[role=row]");                     // never rebuild the row that holds the focus
    for (const node of [...space.children]) if (node !== keep) node.remove();
    const sight = Array.from({ length: Math.max(0, end - top) }, (_, i) => top + i);
    if (row < rows.length && !sight.includes(row)) sight.push(row);  // the current row stays, so Tab always reaches it
    for (const r of sight) {
      if (keep && Number(keep.dataset.row) === r) { cells(keep, r); continue; }
      const node = line("row", [], { class: "grow-row", "aria-rowindex": r + 2, "data-row": r });
      node.style.top = `${r * height}px`;
      cells(node, r);
      space.append(node);
    }
  }
  function cells(node, r) {
    node.setAttribute("aria-selected", String(r === row));
    const flag = mark(r);
    const first = h("div", { role: "rowheader", class: flag === " !" ? "bad" : flag ? "warn" : null }, `${r + 1}${flag}`);
    if (flag) first.append(h("span", { class: "sr" }, flag === " !" ? "needs a correction" : "needs a check"));
    if (!node.children.length) {
      node.append(first, ...columns.map((c, i) => h("div", { role: "gridcell", "data-col": i, class: isMoney(c) ? "num" : null })));
    } else node.firstChild.replaceWith(first);
    columns.forEach((c, i) => {
      const cell = node.children[i + 1];
      if (editing && cell.contains(editing)) return;
      cell.textContent = show(r, c);
      if (r === row && i === col && !editing) cell.tabIndex = 0; else cell.removeAttribute("tabindex");
    });
  }

  // ---- row operations: one guard and one undo/redo history for add, duplicate, paste and delete ----
  function snapshot() {
    undoStack.push({ rows: structuredClone(rows), row, col });
    if (undoStack.length > 50) undoStack.shift();
    redoStack = [];
    historyState();
  }
  function historyState() {
    undo.disabled = !undoStack.length;
    redo.disabled = !redoStack.length;
  }
  function step(direction) {
    commit();
    const from = direction < 0 ? undoStack : redoStack, to = direction < 0 ? redoStack : undoStack;
    if (!from.length) return;
    const target = from.pop();
    to.push({ rows: structuredClone(rows), row, col });
    if (to.length > 50) to.shift();
    rows = structuredClone(target.rows);
    editing = null;
    historyState();
    rebuilt(Math.min(target.row, rows.length - 1), target.col);
  }
  // Every insertion goes through here: the limit is checked before rows change, and nothing is lost on refusal.
  function insertRows(at, items, replaceBlank = false) {
    const next = rows.length + items.length - (replaceBlank ? 1 : 0);
    if (MAX && next > MAX) { toast(limitText()); return false; }
    snapshot();
    const spot = Math.min(Math.max(0, at), rows.length);
    if (replaceBlank) rows.splice(spot, 1, ...items); else rows.splice(spot, 0, ...items);
    return true;
  }

  // ---- the active cell ----
  function place(r, c, focus = true) {
    commit();
    row = Math.max(0, Math.min(r, rows.length - 1));
    const moved = col !== c;
    col = Math.max(0, Math.min(c, columns.length - 1));
    editing = null;
    const height = lineHeight();
    const above = head.offsetHeight, below = foot.offsetHeight;
    if (row * height < box.scrollTop) box.scrollTop = row * height;
    else if ((row + 1) * height > box.scrollTop + box.clientHeight - above - below) box.scrollTop = (row + 1) * height - box.clientHeight + above + below;
    draw();
    drawDetail();
    const node = space.querySelector(`[data-row="${row}"]`);
    if (!node) return;
    const cell = node.children[col + 1], part = columns[col];
    if (focus) {
      const locked = part.kind === "computed" || part.kind === "list";
      const input = part.kind === "choice" ? choice(part, rows[row][part.id])
        : h("input", { value: locked ? show(row, part) : rows[row][part.id] || "", readonly: locked || null, autocomplete: "off",
          inputmode: part.kind === "money" ? "decimal" : "text" });
      input.setAttribute("aria-label", `${part.label}, row ${row + 1}`);
      input.name = "cell";
      const at = row;
      input.addEventListener("keydown", keys);
      input.addEventListener("paste", (e) => {
        const text = e.clipboardData.getData("text");
        if (/[\t\n]/.test(text.trim())) { e.preventDefault(); paste(text, part.id); }
      });
      input.addEventListener("change", () => { if (part.kind === "choice") commit(); });
      input.addEventListener("focusout", () => { if (editing === input) { commit(); editing = null; queueMicrotask(() => { if (!editing) draw(); }); } });
      input.dataset.was = input.value;
      input.dataset.at = at;
      input.dataset.part = part.id;
      cell.removeAttribute("tabindex");
      cell.replaceChildren(input);
      editing = input;
      input.focus({ preventScroll: true });
      input.select?.();
      if (moved || col === 0) {
        const left = cell.offsetLeft, right = left + cell.offsetWidth;
        if (col === 0) box.scrollLeft = 0;
        else if (left < box.scrollLeft) box.scrollLeft = left;
        else if (right > box.scrollLeft + box.clientWidth) box.scrollLeft = right - box.clientWidth;
      }
      onPlace?.(row, part.id);
    }
  }
  const choice = (part, value) => select([["", ""], ...part.choices.map(([v, m]) => [v, m ? `${v} - ${m}` : v])], value || "");
  function commit() {
    if (!editing || editing.readOnly || editing.value === editing.dataset.was) return;
    editing.dataset.was = editing.value;
    put(Number(editing.dataset.at), parts.find((p) => p.id === editing.dataset.part), editing.value);
    if (Number(editing.dataset.at) === row) drawDetail();
  }
  function put(r, part, text) {
    text = text.trim();
    if (part.kind === "check") text = /^(x|y|yes|true|1)$/i.test(text) ? "X" : /^(n|no|false|0)?$/i.test(text) ? "" : text;
    if (text) rows[r][part.id] = text; else delete rows[r][part.id];
    changed();
  }

  // ---- keyboard exit points: Tab leaves the grid explicitly, F2 goes to the lower detail editor ----
  function detailTargets() {
    return [...detail.querySelectorAll("input, select, textarea, button")]
      .filter((n) => !n.disabled && !n.readOnly && !n.hidden && n.offsetParent !== null);
  }
  function focusDetail() {
    const target = detailTargets()[0] || detail.querySelector("h3");
    if (target) {
      target.focus();
      target.scrollIntoView({ block: "nearest" });
    }
    return target;
  }
  function leaveGrid(direction) {
    const all = [...document.querySelectorAll('a[href], button, input, select, textarea, [tabindex]')]
      .filter((n) => !n.disabled && n.tabIndex >= 0 && !node.contains(n) && n.offsetParent !== null);
    const after = all.filter((n) => node.compareDocumentPosition(n) & Node.DOCUMENT_POSITION_FOLLOWING);
    const before = all.filter((n) => node.compareDocumentPosition(n) & Node.DOCUMENT_POSITION_PRECEDING);
    const target = direction > 0 ? after[0] : before[before.length - 1];
    if (target) target.focus();
    return target;
  }
  function keys(event) {
    const input = event.currentTarget, stop = () => event.preventDefault();
    const go = (r, c) => { stop(); place(r, c); };
    const isSelect = input.tagName === "SELECT";
    if (event.ctrlKey || event.metaKey) {
      if (event.key === "Home") return go(0, 0);
      if (event.key === "End") return go(rows.length - 1, 0);
      if (event.key === "d") { stop(); return duplicate(); }
      if (event.key === "Delete") { stop(); return remove(); }
      // Undo and redo of row changes; inside typed text the browser's own text undo stays available.
      const typing = input.value !== input.dataset.was;
      if (event.key.toLowerCase() === "z" && !typing) { stop(); return event.shiftKey ? step(1) : step(-1); }
      if (event.key.toLowerCase() === "y" && !typing) { stop(); return step(1); }
      return;
    }
    if (event.altKey) return;
    switch (event.key) {
      case "Tab": {
        const next = col + (event.shiftKey ? -1 : 1);
        if (next >= columns.length) {                     // after the last cell Tab goes straight to the detail editor
          stop();
          if (row < rows.length - 1) place(row + 1, 0); else focusDetail();
        } else if (next < 0) {                            // before the first cell Shift+Tab goes back to the page controls
          stop();
          if (row > 0) place(row - 1, columns.length - 1); else leaveGrid(-1);
        } else go(row, next);
        return;
      }
      case "F2": stop(); commit(); focusDetail(); return;
      case "Enter": stop(); commit(); return row === rows.length - 1 ? (blank(rows[row]) ? null : add()) : place(row + 1, col);
      case "ArrowUp": return go(row - 1, col);
      case "ArrowDown": return go(row + 1, col);
      case "PageUp": return go(row - 10, col);
      case "PageDown": return go(row + 10, col);
      case "ArrowLeft": if (isSelect || input.selectionStart === 0) { stop(); if (col) place(row, col - 1); } return;
      case "ArrowRight": if (isSelect || input.selectionEnd === input.value.length) { stop(); if (col < columns.length - 1) place(row, col + 1); } return;
      case "Escape": input.value = input.dataset.was; return;
      case " ": if (columns[col].kind === "check") { stop(); input.value = input.value ? "" : "X"; commit(); } return;
    }
  }
  box.addEventListener("mousedown", (event) => {
    const cell = event.target.closest("[role=gridcell]");
    if (!cell || cell.contains(editing)) return;
    event.preventDefault();
    place(Number(cell.parentElement.dataset.row), Number(cell.dataset.col));
  });
  box.addEventListener("focusin", (event) => {
    if (event.target.getAttribute("role") === "gridcell") place(Number(event.target.parentElement.dataset.row), Number(event.target.dataset.col));
  });
  box.addEventListener("scroll", () => requestAnimationFrame(draw), { passive: true });

  // ---- rows ----
  function add() {
    commit();
    if (!blank(rows[rows.length - 1])) {
      if (MAX && rows.length >= MAX) return toast(limitText());
      snapshot();
      rows.push({});
    }
    place(rows.length - 1, 0);
  }
  function duplicate() {
    commit();
    if (MAX && rows.length >= MAX) return toast(limitText());
    const from = row + 1;
    const copy = structuredClone(rows[row]);
    delete copy.reviewed;
    snapshot();
    rows.splice(row + 1, 0, copy);
    rebuilt(row + 1);
    toast(`Copied row ${from} to row ${from + 1}. The copy is not reviewed: check its amounts before you continue.`);
  }
  function remove() {
    if (!rows.length) return;
    commit();
    snapshot();
    editing = null;
    rows.splice(row, 1);
    if (!rows.length) rows.push({});
    rebuilt(Math.min(row, rows.length - 1));
    toast("Row deleted. Undo (Ctrl+Z) brings it back.");
  }
  async function paste(text, start) {
    try {
      const made = await rpc("grid_paste", { key: data.key, text, start });
      if (!made.length) return toast("There are no rows to paste.");
      const replace = blank(rows[row]);
      const at = replace ? row : row + 1;
      if (!insertRows(at, made, replace)) return;
      editing = null;
      problem.replaceChildren();
      rebuilt(at);
      toast(`Added ${made.length} ${made.length === 1 ? data.item : data.items}. Check them against the documents.`);
    } catch (error) { problem.replaceChildren(refusal(error)); }
  }
  function rebuilt(at, atCol = col) {
    editing = null;
    space.replaceChildren();
    info.computed = [];
    changed();
    place(at, atCol);
  }

  // ---- figures ----
  const kept = () => { const out = rows.slice(); while (out.length && blank(out[out.length - 1])) out.pop(); return out; };
  function changed() {
    rev += 1;
    state.dirty = true;
    status.textContent = "Not saved yet";
    clearTimeout(timer);
    clearTimeout(saver);
    timer = setTimeout(() => figure(false), SETTLE);
    saver = setTimeout(() => figure(true), AUTOSAVE);
  }
  // One write at a time, in order. The reply is shown only if the screen still holds the same revision.
  function figure(save, mustSave = false) {
    clearTimeout(timer);
    if (save) clearTimeout(saver);
    commit();
    const mine = rev;
    const rowsToSend = structuredClone(kept());
    if (save) status.textContent = "Saving...";
    const task = chain.then(async () => {
      if (!save && mine !== rev) return;                         // a newer edit is already waiting
      if (save && !state.dirty && mine === savedRev) return;     // nothing new to write
      let made;
      try {
        made = await rpc("grid_put", { key: data.key, rows: rowsToSend, save, rev: mine, open_id: openId });
      } catch (error) {
        if (mine === rev) {
          state.dirty = true;
          status.textContent = "Not saved";
          problem.replaceChildren(refusal(error));
        }
        if (mustSave) throw error;
        return;
      }
      if (mine !== rev) {                                        // newer typing exists: keep it on screen
        if (save) state.dirty = true;
        return;
      }
      problem.replaceChildren();
      info = made;
      // Amounts come back in their stored form (1,234.5 becomes 1234.50). The row being edited is left alone.
      made.rows.forEach((r, i) => { if (rows[i] && !(editing && Number(editing.dataset.at) === i)) rows[i] = r; });
      if (save) {
        savedRev = mine;
        state.dirty = false;
        status.textContent = window.taxora.inSession ? "Kept in this page, not yet in a saved file" : "Saved, encrypted, on this device";
      }
      draw();
      showInfo();
      onChange?.();
    });
    chain = task.catch(() => {});
    return task;
  }
  state.flush = () => (state.dirty ? figure(true, true) : Promise.resolve());

  function showInfo() {
    const n = rows.filter((r) => !blank(r)).length;
    count.textContent = `${n} ${n === 1 ? data.item : data.items}`;
    foot.replaceChildren(h("div", { role: "rowheader" }, "Total"), ...columns.map((c) => h("div", { role: "gridcell", class: isMoney(c) ? "num" : null }, info.totals[c.id] || "")));
    const lines = info.routed.filter(([, name]) => !/^(w|cb|p2:)/.test(name)).sort((a, b) => (a[0] !== "1040") - (b[0] !== "1040"));
    const names = { "1040": "1040", "1040s1": "Sch. 1", "1040sb": "Sch. B", "1040sc": "Sch. C", "1040sd": "Sch. D", "1040se": "Sch. E" };
    const total = (kind, words, cls) => {
      const k = info.notes.filter((x) => x[3] === kind && (kind !== "error" || x[0] >= 0)).length;
      return k ? h("span", { class: cls }, `${k} ${words}`) : null;
    };
    flow.replaceChildren(h("span", null, lines.length ? "On the return:" : info.routed.length ? `On the return: Form ${info.routed[0][0]}` : "Nothing from this grid is on the return yet."),
      ...lines.slice(0, 3).map(([form, name, value, target]) => button(`${names[form] || form} line ${name}: ${money(value)}`, () => onJump?.(form, target))),
      ...[lines.length > 3 ? h("span", { class: "note" }, `and ${lines.length - 3} more`) : null, h("span", { class: "grow" }),
        total("error", "to fix", "bad"), total("check", "to check", "warn"), total("unused", "kept, not used", "note")].filter(Boolean));
    hints();
  }

  // ---- detail ----
  let shown = {}, whole, lists = {};
  function drawDetail() {
    const key = `${row}:${JSON.stringify(Object.fromEntries(parts.filter((p) => p.kind === "list").map((p) => [p.id, rows[row][p.id]?.length])))}`;
    if (detail.dataset.key === key) {
      for (const [id, input] of Object.entries(shown)) {
        if (input === document.activeElement) continue;
        const part = parts.find((p) => p.id === id);
        if (input.type === "checkbox") input.checked = rows[row][id] === "X"; else input.value = part.kind === "computed" ? show(row, part) : rows[row][id] || "";
      }
      return hints();
    }
    detail.dataset.key = key;
    shown = {};
    lists = {};
    const at = row;
    whole = h("div", null);
    detail.replaceChildren(h("h3", { tabindex: "-1" }, `${data.item[0].toUpperCase()}${data.item.slice(1)} ${row + 1} of ${rows.length}`), whole, ...data.sections.map((s) =>
      h("fieldset", null, h("legend", null, s.title), h("div", { class: "grid" }, s.parts.map((p) => {
        if (p.kind === "list") return list(p, at);
        const input = p.kind === "choice" ? choice(p, rows[at][p.id]) : h("input", p.kind === "check" ? { type: "checkbox" }
          : { value: p.kind === "computed" ? show(at, p) : rows[at][p.id] || "", readonly: p.kind === "computed" || null, autocomplete: "off", inputmode: p.kind === "money" ? "decimal" : "text" });
        input.name = `d_${p.id}`;
        if (isMoney(p)) input.classList.add("num");
        if (p.kind === "check") input.checked = rows[at][p.id] === "X";
        input.addEventListener("input", () => { put(at, p, p.kind === "check" ? (input.checked ? "X" : "") : input.value); draw(); });
        input.addEventListener("focus", () => onPlace?.(at, p.id));
        shown[p.id] = input;
        return p.kind === "check" ? h("div", { class: "field" }, h("label", { class: "check" }, input, p.label)) : field(p.label, input);
      })))));
    hints();
  }
  function list(part, at) {
    const items = rows[at][part.id] || [];
    const again = (focus) => { detail.dataset.key = ""; drawDetail(); draw(); if (focus) detail.querySelector(focus)?.focus(); };
    const node = h("div", { class: "wide", "data-list": part.id }, h("strong", null, part.label), ...items.map((item, i) => h("div", { class: "item" },
      ...part.fields.map((f) => {
        const input = f.kind === "choice" ? choice(f, item[f.id]) : h("input", { value: item[f.id] || "", autocomplete: "off", inputmode: f.kind === "money" ? "decimal" : "text", class: f.kind === "money" ? "num" : null });
        input.name = `${part.id}_${i}_${f.id}`;
        input.addEventListener("input", () => { const now = rows[at][part.id][i]; if (input.value.trim()) now[f.id] = input.value.trim(); else delete now[f.id]; changed(); draw(); });
        return field(f.label, input);
      }), button("Remove", () => { rows[at][part.id].splice(i, 1); if (!rows[at][part.id].length) delete rows[at][part.id]; changed(); again(); },
        { "aria-label": `Remove ${part.label} item ${i + 1}` }))),
      button(part.add, () => { (rows[at][part.id] ||= []).push({}); again(`[name="${part.id}_${rows[at][part.id].length - 1}_${part.fields[0].id}"]`); }), h("div", { class: "hint" }));
    lists[part.id] = node;
    return node;
  }
  function hints() {
    const of = (id) => info.notes.filter((n) => n[0] === row && n[1] === id);
    const words = { error: "", check: "Check: ", unused: "Not used in the calculation. " };
    const text = (notes) => notes.map((n) => words[n[3]] + n[2]).join(" ");
    for (const [id, input] of Object.entries(shown)) {
      const notes = of(id), bad = notes.some((n) => n[3] === "error");
      const holder = input.closest(".field");
      fieldError(input, "");
      holder.querySelector(".hint")?.remove();
      if (!notes.length) continue;
      const hint = h("small", { class: `hint ${bad ? "error" : notes.some((n) => n[3] === "check") ? "warn" : ""}`, id: `${input.id || input.name}-hint` }, text(notes));
      if (bad) input.setAttribute("aria-invalid", "true");
      input.setAttribute("aria-describedby", hint.id);
      holder.append(hint);
    }
    for (const [id, node] of Object.entries(lists)) {
      const notes = of(id), hint = node.querySelector(".hint");
      hint.textContent = text(notes);
      hint.className = `hint ${notes.some((n) => n[3] === "error") ? "bad" : "note"}`;
    }
    whole?.replaceChildren(...info.notes.filter((n) => n[0] < 0).map((n) => h("p", { class: n[3] === "error" ? "bad" : "warn" }, n[2])));
  }

  // ---- grid / detail split: drag the handle or use the arrow keys; the ratio is remembered in this browser ----
  const SPLIT_KEY = "taxora-grid-split";
  const split = h("div", { class: "gsplit", role: "separator", tabindex: "0", "aria-orientation": "horizontal",
    "aria-label": "Grid and detail split", "aria-valuemin": "15", "aria-valuemax": "70" });
  let ratio = Number(localStorage.getItem(SPLIT_KEY));
  if (!Number.isFinite(ratio) || ratio < 0.15 || ratio > 0.7) ratio = null;
  const applyRatio = () => {
    if (ratio === null) { box.style.height = ""; split.removeAttribute("aria-valuenow"); return; }
    const height = Math.min(Math.min(window.innerHeight * 0.7, 640), Math.max(140, window.innerHeight * ratio));
    box.style.height = `${Math.round(height)}px`;
    split.setAttribute("aria-valuenow", String(Math.round(ratio * 100)));
  };
  split.addEventListener("pointerdown", (event) => {
    if (event.button !== 0) return;
    event.preventDefault();
    split.setPointerCapture(event.pointerId);
    const startY = event.clientY, startHeight = box.getBoundingClientRect().height;
    const move = (e) => {
      const height = Math.max(140, Math.min(window.innerHeight * 0.7, startHeight + e.clientY - startY));
      ratio = Math.max(0.15, Math.min(0.7, Math.round((height / Math.max(1, window.innerHeight)) * 100) / 100));
      applyRatio();
      draw();
    };
    const up = () => {
      split.removeEventListener("pointermove", move);
      split.removeEventListener("pointerup", up);
      split.removeEventListener("pointercancel", up);
      if (ratio !== null) localStorage.setItem(SPLIT_KEY, ratio.toFixed(3));
      split.focus();
    };
    split.addEventListener("pointermove", move);
    split.addEventListener("pointerup", up);
    split.addEventListener("pointercancel", up);
  });
  split.addEventListener("keydown", (event) => {
    const base = ratio ?? (box.getBoundingClientRect().height / Math.max(1, window.innerHeight));
    let next;
    if (event.key === "ArrowUp") next = base - 0.03;
    else if (event.key === "ArrowDown") next = base + 0.03;
    else if (event.key === "Home") next = 0.25;
    else if (event.key === "End") next = 0.55;
    else return;
    event.preventDefault();
    ratio = Math.max(0.15, Math.min(0.7, Math.round(next * 100) / 100));
    localStorage.setItem(SPLIT_KEY, ratio.toFixed(3));
    applyRatio();
    draw();
  });
  applyRatio();

  const save = h("button", { type: "button", class: "primary", id: "save-grid" }, "Save");
  save.addEventListener("click", () => figure(true));
  const node = h("div", { class: "gridview" }, h("h2", null, data.title), bar, box, split,
    h("p", { class: "note keys" }, "Tab and arrows move by cell, Enter by row. Paste rows copied in Excel into any cell."), problem, flow, detail,
    h("div", { class: "actions save-bar" }, save, status));
  node.ready = () => { showInfo(); place(0, 0, matchMedia("(pointer:fine)").matches); };
  return node;
}
