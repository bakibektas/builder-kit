/* ABOUTME: Runs the hub page's live refresh (tracker/templates/scripts/service.js) in Node against small stand-in pages.
   ABOUTME: Each scenario prints what the page shows afterwards as JSON, for test_live_refresh.py to check. */
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const { parse, html, DOMParser } = require("./minidom");

const SERVICE = path.join(__dirname, "..", "tracker", "templates", "scripts", "service.js");
const tick = () => new Promise((r) => setImmediate(r));

/* Loads service.js into a fresh context whose document is the page given; the service, clock and focus are the test's. */
function load(page, opts) {
  opts = opts || {};
  const doc = parse(page);
  const calls = { reloads: 0, fetches: [], events: 0 };
  const timers = [];
  const net = { version: "v1", page: page, state: { n: 1 } };
  const ctx = {
    document: doc, DOMParser, console,
    location: { hash: "", reload() { calls.reloads++; } },
    kitJSON: () => ({}), kitLs: () => null, kitT: (k) => k,
    setTimeout: (fn) => { timers.push(fn); return timers.length; }, clearTimeout: () => {},
    CustomEvent: class { constructor(type, init) { this.type = type; this.detail = init && init.detail; } },
    fetch: (url, o) => {
      calls.fetches.push(url);
      const body = url === "/api/changes" ? { version: net.version } : url === "/api/state" ? net.state
        : url === "/api/change" ? { state: net.state, version: net.saved } : null;
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(body), text: () => Promise.resolve(net.page) });
    },
  };
  ctx.window = ctx;
  ctx.listeners = {};
  ctx.addEventListener = (name, fn) => { (ctx.listeners[name] = ctx.listeners[name] || []).push(fn); };
  doc.addEventListener("kit-live", () => { calls.events++; });
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(SERVICE, "utf8"), ctx);
  /* The change check always sets its next timer, so the queue is run a few rounds at a time, never until empty. */
  const run = async () => {
    for (let round = 0; round < 3; round++) for (const fn of timers.splice(0)) { fn(); await tick(); await tick(); }
  };
  return { doc, ctx, calls, net, timers, run, svc: ctx.kitService };
}

function text(n) { return n ? n.textContent.trim() : null; }

/* A pure merge: base and next are two renders, live is base as a script and the person left it. */
function merge(baseHtml, nextHtml, edit, opts) {
  const { ctx } = load("<html><head></head><body></body></html>");
  const base = parse("<div id=r>" + baseHtml + "</div>").getElementById("r");
  const next = parse("<div id=r>" + nextHtml + "</div>").getElementById("r");
  const live = base.cloneNode(true);
  const before = {};
  for (const el of live.querySelectorAll("[data-entry]")) before[el.getAttribute("data-entry")] = el;
  const o = Object.assign({ ids: true }, edit ? edit(live) || {} : {}, opts || {});
  const r = ctx.kitMerge(base, next, live, o);
  const kept = {};
  for (const el of live.querySelectorAll("[data-entry]")) kept[el.getAttribute("data-entry")] = before[el.getAttribute("data-entry")] === el;
  return { ctx, base, next, live, r, kept, out: html(live) };
}

const S = {};

S.text = () => {
  const m = merge('<ul><li data-entry="e1">Fire the tiles</li><li data-entry="e2">Weigh the glaze</li></ul>',
    '<ul><li data-entry="e1">Fire the tiles</li><li data-entry="e2">Weigh the glaze twice</li></ul>');
  return { out: m.out, kept: m.kept, changed: m.r.changed };
};

S.open = () => {
  const m = merge('<details data-plan="kiln"><summary>Kiln <span class="cnt">2</span></summary><p>Two tasks</p></details>',
    '<details data-plan="kiln"><summary>Kiln <span class="cnt">3</span></summary><p>Three tasks</p></details>',
    (live) => { live.querySelector("details").open = true; });
  return { out: m.out };
};

S.classes = () => {
  const m = merge('<div data-entry="e1" class="row st-todo">x</div>', '<div data-entry="e1" class="row st-done">x</div>',
    (live) => { live.querySelector("div").setAttribute("class", "row st-todo hit"); });
  return { cls: m.live.querySelector("div").className };
};

S.rows = () => {
  const m = merge('<ul><li data-entry="e1">one</li><li data-entry="e2">two</li><li data-entry="e3">three</li></ul>',
    '<ul><li data-entry="e1">one</li><li data-entry="e3">three</li><li data-entry="e4">four</li></ul>');
  return { order: m.live.querySelectorAll("li").map((x) => x.getAttribute("data-entry")), kept: m.kept, added: m.r.added.length };
};

S.user_sort = () => {
  const m = merge('<ul><li data-entry="e1">one</li><li data-entry="e2">two</li><li data-entry="e3">three</li></ul>',
    '<ul><li data-entry="e1">one!</li><li data-entry="e2">two</li><li data-entry="e3">three</li><li data-entry="e4">four</li></ul>',
    (live) => { const ul = live.querySelector("ul"); ul.insertBefore(live.querySelector('[data-entry="e3"]'), ul.firstChild); });
  return { order: m.live.querySelectorAll("li").map((x) => x.getAttribute("data-entry")), first: text(m.live.querySelector('[data-entry="e1"]')) };
};

S.server_order = () => {
  const m = merge('<ul><li data-entry="e1">one</li><li data-entry="e2">two</li></ul>', '<ul><li data-entry="e2">two</li><li data-entry="e1">one</li></ul>');
  return { order: m.live.querySelectorAll("li").map((x) => x.getAttribute("data-entry")), kept: m.kept };
};

S.script_added = () => {
  const m = merge('<div data-akey="q1"><div class="opts">A B</div><textarea class="acomment"></textarea><p class="asnote">old</p></div>',
    '<div data-akey="q1"><div class="opts">A B C</div><textarea class="acomment"></textarea><p class="asnote">new</p></div>',
    (live) => { const c = live.querySelector("div"); const help = c.ownerDocument.createElement("p"); help.className = "ahelp"; help.textContent = "help";
      c.insertBefore(help, c.querySelector("textarea")); });
  return { out: m.out };
};

S.held = () => {
  let row;
  const base = '<table><tbody><tr data-entry="e1"><td>one</td></tr><tr data-entry="e2"><td>two</td><td><textarea>draft</textarea></td></tr></tbody></table>';
  const next = '<table><tbody><tr data-entry="e1"><td>one!</td></tr><tr data-entry="e2"><td>two!</td><td><textarea>draft</textarea></td></tr></tbody></table>';
  const m = merge(base, next, (live) => { row = live.querySelector('[data-entry="e2"]'); row.querySelector("textarea").value = "my words"; return { held: [row] }; });
  const during = { e1: text(m.live.querySelector('[data-entry="e1"] td')), e2: text(row.querySelector("td")), defer: m.r.defer.length, typed: row.querySelector("textarea").value };
  m.ctx.kitMerge.patch(m.r);
  const fresh = parse("<div id=r>" + next + "</div>").getElementById("r");
  const r2 = m.ctx.kitMerge(m.next, fresh, m.live, { ids: true, held: [] });
  return { during, after: { e1: text(m.live.querySelector('[data-entry="e1"] td')), e2: text(row.querySelector("td")), rows: m.live.querySelectorAll("tr").length,
    defer: r2.defer.length, typed: row.querySelector("textarea").value, same: m.live.querySelector('[data-entry="e2"]') === row } };
};

S.held_removed = () => {
  let row;
  const base = '<ul><li data-entry="e1">one</li><li data-entry="e2">two</li></ul>';
  const next = '<ul><li data-entry="e1">one</li></ul>';
  const m = merge(base, next, (live) => { row = live.querySelector('[data-entry="e2"]'); return { held: [row] }; });
  const during = m.live.querySelectorAll("li").length;
  m.ctx.kitMerge.patch(m.r);
  const fresh = parse("<div id=r>" + next + "</div>").getElementById("r");
  m.ctx.kitMerge(m.next, fresh, m.live, { ids: true, held: [] });
  return { during, after: m.live.querySelectorAll("li").length };
};

S.controls = () => {
  const m = merge('<input id="days" type="number" value="30"><input id="name" value="Kiln">',
    '<input id="days" type="number" value="60"><input id="name" value="Kiln room">', (live) => { live.querySelector("#days").value = "45"; });
  return { days: m.live.querySelector("#days").value, name: m.live.querySelector("#name").value };
};

S.atomic = () => {
  const { ctx } = load("<html><head></head><body></body></html>");
  const page = (a, b) => parse('<div id=r><h2>Data</h2><div class="sp-row"><label>Keep</label><input value="' + a + '"></div>' +
    '<div class="sp-row"><label>Tokens</label><span>' + b + "</span></div></div>").getElementById("r");
  const A = page("30", "on"), B = page("60", "on"), live = A.cloneNode(true);
  const rows = live.querySelectorAll(".sp-row");
  const extra = parse('<div id=r><div class="sp-row"><label>Cache</label></div></div>').getElementById("r").firstChild;
  B.appendChild(extra);
  const fresh = B.querySelectorAll(".sp-row");
  ctx.kitMerge(A, B, live, { take: true, atomic: (x) => x.nodeType === 1 && /(^|\s)sp-row(\s|$)/.test(x.className) });
  const now = live.querySelectorAll(".sp-row");
  return { count: now.length, first_taken: now[0] === fresh[0], second_kept: now[1] === rows[1], third_taken: now[2] === extra, value: now[0].querySelector("input").value };
};

S.wired = () => {
  const m = merge('<section id="s"><p>a</p></section>', '<section id="s"><p>a</p><div data-filter><input data-q></div></section>');
  return { reload: m.r.reload };
};

S.template = () => {
  const m = merge('<template data-project="p1"><p>old</p></template>', '<template data-project="p1"><p>new</p></template>');
  return { content: html(m.live.querySelector("template").content) };
};

/* A stand-in hub page: the parts the live refresh treats specially, with the same ids and data attributes. */
function hub(o) {
  o = Object.assign({ code: "/*code*/", home: "Fire the tiles", extra: "", task: "Weigh the glaze", task2: "Mix the slip", gen: "3.0.1", product: "Kit hub" }, o);
  return '<!doctype html><html lang="en" data-mode="auto"><head><meta name="kit-service" content="cookie"><meta name="generator" content="Builder tracker ' + o.gen + '">' +
    '<title>Kit hub</title><style id="kit-style">body{}</style></head><body><header class="khead"><div class="kbar">' +
    '<a class="kname" href="#home" aria-label="' + o.product + '"><span class="kproduct" id="kit-product">' + o.product + "</span></a>" +
    '<span class="kcrumb" id="kit-crumb" hidden><span class="kcrumb-sep" aria-hidden="true">|</span><span class="kcrumb-here" aria-current="page">Settings</span></span>' +
    '<div class="ksearch" role="search"><input type="search" id="kit-q" placeholder="Search all projects" aria-label="Search records"></div>' +
    '<button type="button" class="gear" id="kit-gear" aria-label="Settings"></button></div></header><main>' +
    '<script type="application/json" id="kit-ui">{"s":{}}</script><script type="application/json" id="kit-home">{"n":"' + o.home + '"}</script>' +
    '<div id="home"><table id="ptable"><tbody><tr data-key="glaze"><td class="now">' + o.home + "</td></tr>" + o.extra + "</tbody></table>" +
    '<details class="more"><summary>More</summary><p>Notes</p></details></div><div id="pview" hidden></div><div id="kit-settings" class="spage" hidden></div>' +
    '<template data-project="glaze" data-name="Glaze"><h1>Glaze</h1><details class="plan" data-plan="Kiln"><summary>Kiln</summary><table><tbody>' +
    '<tr data-entry="e1"><td>' + o.task + '</td></tr><tr data-entry="e2"><td>' + o.task2 + "</td><td><textarea class=\"acomment\"></textarea></td></tr></tbody></table></details></template>" +
    "</main><script>" + o.code + "</script></body></html>";
}

/* Opens the project view the way router.js does, then opens its plan. */
function openProject(doc) {
  const pv = doc.getElementById("pview");
  pv.hidden = false;
  pv.setAttribute("data-pkey", "glaze");
  pv.appendChild(doc.importNode(doc.querySelector("template").content, true));
  pv.querySelector("details").open = true;
  doc.getElementById("home").hidden = true;
  return pv;
}

S.page = async () => {
  const h = load(hub());
  h.doc.querySelector("details.more").open = true;
  const pv = openProject(h.doc);
  const row1 = pv.querySelector('[data-entry="e1"]');
  await h.svc.check();
  const first = h.calls.fetches.filter((u) => u === "/").length;
  h.net.version = "v2";
  h.net.page = hub({ home: "Fire the tiles again", task: "Weigh the glaze twice", extra: '<tr data-key="kiln"><td class="now">New</td></tr>' });
  await h.svc.check();
  await h.svc.check();
  return {
    first_fetches: first, page_fetches: h.calls.fetches.filter((u) => u === "/").length, reloads: h.calls.reloads, events: h.calls.events,
    home: text(h.doc.querySelector('[data-key="glaze"] td')), rows: h.doc.querySelectorAll("#ptable tr").length,
    more_open: h.doc.querySelector("details.more").open, plan_open: pv.querySelector("details").open,
    task: text(pv.querySelector('[data-entry="e1"] td')), same_row: pv.querySelector('[data-entry="e1"]') === row1,
    data: h.doc.getElementById("kit-home").textContent,
    template: text(h.doc.querySelector("template").content.querySelector('[data-entry="e1"] td')),
  };
};

S.own_save = async () => {
  const h = load(hub());
  await h.svc.check();
  h.net.saved = "v-saved";
  await h.svc.change({ kind: "retention", days: 90 });
  h.net.version = "v-saved";
  await h.svc.check();
  return { page_fetches: h.calls.fetches.filter((u) => u === "/").length, reloads: h.calls.reloads };
};

S.hidden = async () => {
  const h = load(hub());
  await h.svc.check();
  const before = h.calls.fetches.length;
  h.doc.visibilityState = "hidden";
  h.net.version = "v2";
  await h.svc.check();
  return { asked: h.calls.fetches.length - before, reloads: h.calls.reloads };
};

S.typing = async () => {
  const h = load(hub());
  const pv = openProject(h.doc);
  await h.svc.check();
  const area = pv.querySelector("textarea");
  area.kitSeen = "";
  area.value = "half a sentence";
  h.doc.activeElement = area;
  h.net.version = "v2";
  h.net.page = hub({ task: "Weigh the glaze twice", task2: "Mix the slip thinner" });
  await h.svc.check();
  const during = { e1: text(pv.querySelector('[data-entry="e1"] td')), e2: text(pv.querySelector('[data-entry="e2"] td')), typed: area.value };
  h.doc.activeElement = null;
  area.kitSeen = area.value;
  for (const fn of h.doc.listeners.focusout || []) fn({ target: area });
  await h.run();
  return { during, after: { e2: text(pv.querySelector('[data-entry="e2"] td')), typed: area.value }, page_fetches: h.calls.fetches.filter((u) => u === "/").length, reloads: h.calls.reloads };
};

S.structure = async () => {
  const h = load(hub());
  await h.svc.check();
  h.net.version = "v2";
  h.net.page = hub({ code: "/*code of the next kit*/", home: "Changed" });
  await h.svc.check();
  const note = h.doc.querySelector(".kit-newver");
  return { home: text(h.doc.querySelector('[data-key="glaze"] td')), note: note ? note.textContent : null, reloads: h.calls.reloads };
};

S.settings = async () => {
  const h = load(hub());
  const seen = [];
  h.ctx.kitSettings = { refresh: (old, now) => { seen.push([old.n, now.n]); return { defer: [], keep: [], added: [], changed: true }; } };
  h.doc.getElementById("kit-settings").hidden = false;
  await h.svc.load();
  await h.svc.check();
  h.net.version = "v2";
  h.net.state = { n: 2 };
  await h.svc.check();
  const during = { states: h.calls.fetches.filter((u) => u === "/api/state").length, pages: h.calls.fetches.filter((u) => u === "/").length, seen };
  h.doc.getElementById("kit-settings").hidden = true;
  for (const fn of h.ctx.listeners && h.ctx.listeners.hashchange || []) fn({});
  await h.run();
  return { during, pages_after: h.calls.fetches.filter((u) => u === "/").length, reloads: h.calls.reloads };
};

/* The header as Settings leaves it: breadcrumb shown, the gear as a close button, the settings search typed. */
function settingsHeader(doc) {
  doc.getElementById("kit-crumb").hidden = false;
  const gear = doc.getElementById("kit-gear");
  gear.setAttribute("class", "gear is-close");
  gear.setAttribute("aria-label", "Close settings");
  const q = doc.getElementById("kit-q");
  q.setAttribute("placeholder", "Search settings");
  q.value = "language";
}
function headerState(doc) {
  const gear = doc.getElementById("kit-gear"), q = doc.getElementById("kit-q");
  return { crumb: !doc.getElementById("kit-crumb").hidden, gear: [gear.getAttribute("class"), gear.getAttribute("aria-label")],
    search: [q.getAttribute("placeholder"), q.value], product: text(doc.getElementById("kit-product")) };
}

/* While Settings shows, news fetches the settings state only: the header stays as Settings left it. */
S.header_settings = async () => {
  const h = load(hub());
  let refreshed = 0;
  h.ctx.kitSettings = { refresh() { refreshed++; return null; } };
  h.doc.getElementById("kit-settings").hidden = false;
  settingsHeader(h.doc);
  await h.svc.check();
  h.net.version = "v2";
  h.net.state = { n: 2 };
  h.net.page = hub({ product: "Pottery hub", home: "Fire the tiles again" });
  await h.svc.check();
  return { refreshed, pages: h.calls.fetches.filter((u) => u === "/").length, header: headerState(h.doc) };
};

/* A page update that renames the product changes the name only: the script's header state and typed search stay. */
S.header_page = async () => {
  const h = load(hub());
  settingsHeader(h.doc);
  await h.svc.check();
  h.net.version = "v2";
  h.net.page = hub({ product: "Pottery hub", home: "Fire the tiles again" });
  await h.svc.check();
  return { home: text(h.doc.querySelector("#home td.now")), header: headerState(h.doc) };
};

(async () => {
  const name = process.argv[2];
  if (!S[name]) throw new Error("no scenario " + name);
  console.log(JSON.stringify(await S[name]()));
})().catch((e) => { console.error(e && e.stack || e); process.exit(1); });
