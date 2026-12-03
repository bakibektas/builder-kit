/* ABOUTME: A small document model for running the hub page's scripts in Node: elements, text, attributes and a parser.
   ABOUTME: Covers only what the live refresh tests use, so a test can build a page from markup and inspect the result. */
"use strict";
const VOID = new Set(["area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"]);
const RAW = new Set(["script", "style", "textarea", "title"]);
const NAMED = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: " " };

function decode(s) {
  return s.replace(/&(#x[0-9a-f]+|#[0-9]+|[a-z]+);/gi, (m, e) =>
    e[0] === "#" ? String.fromCodePoint(e[1] === "x" || e[1] === "X" ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10))
      : NAMED[e.toLowerCase()] !== undefined ? NAMED[e.toLowerCase()] : m);
}

function walk(n, fn) {
  for (const c of n.childNodes) { fn(c); walk(c, fn); }
}

/* One compound selector: tag, #id, .class, [attr], [attr=value] and :not(...). */
function compound(el, s) {
  let i = 0;
  const tag = /^([a-zA-Z][\w-]*|\*)/.exec(s);
  if (tag) {
    if (tag[1] !== "*" && el.localName !== tag[1].toLowerCase()) return false;
    i = tag[1].length;
  }
  while (i < s.length) {
    const r = s.slice(i);
    let t;
    if ((t = /^#([\w-]+)/.exec(r))) { if (el.id !== t[1]) return false; }
    else if ((t = /^\.([\w-]+)/.exec(r))) { if (!el.className.split(/\s+/).includes(t[1])) return false; }
    else if ((t = /^\[([\w-]+)(?:(\^?=)(?:"([^"]*)"|'([^']*)'|([^\]]*)))?\]/.exec(r))) {
      const v = el.getAttribute(t[1]);
      if (v === null) return false;
      const want = t[3] !== undefined ? t[3] : t[4] !== undefined ? t[4] : t[5];
      if (t[2] === "=" && v !== want) return false;
      if (t[2] === "^=" && !v.startsWith(want)) return false;
    }
    else if ((t = /^:not\(([^()]*)\)/.exec(r))) { if (matches(el, t[1])) return false; }
    else throw new Error("selector not supported here: " + s);
    i += t[0].length;
  }
  return true;
}

/* Compound selectors joined by spaces (descendant), and lists of them joined by commas. */
function matches(el, sel) {
  return sel.split(",").some((s) => {
    const parts = s.trim().match(/(?:[^\s\[]+|\[[^\]]*\])+/g);
    if (!compound(el, parts[parts.length - 1])) return false;
    let n = el.parentNode;
    for (let i = parts.length - 2; i >= 0; i--) {
      while (n && !(n.nodeType === 1 && compound(n, parts[i]))) n = n.parentNode;
      if (!n) return false;
      n = n.parentNode;
    }
    return true;
  });
}

class Node {
  constructor(type, doc) { this.nodeType = type; this.ownerDocument = doc; this.parentNode = null; this.childNodes = []; }
  get firstChild() { return this.childNodes[0] || null; }
  get lastChild() { return this.childNodes[this.childNodes.length - 1] || null; }
  get nextSibling() { const p = this.parentNode; return p ? p.childNodes[p.childNodes.indexOf(this) + 1] || null : null; }
  get previousSibling() { const p = this.parentNode; return p ? p.childNodes[p.childNodes.indexOf(this) - 1] || null : null; }
  get children() { return this.childNodes.filter((c) => c.nodeType === 1); }
  get firstElementChild() { return this.children[0] || null; }
  get nextElementSibling() {
    for (let n = this.nextSibling; n; n = n.nextSibling) if (n.nodeType === 1) return n;
    return null;
  }
  appendChild(c) { return this.insertBefore(c, null); }
  insertBefore(c, ref) {
    if (c.nodeType === 11) { for (const k of [...c.childNodes]) this.insertBefore(k, ref); return c; }
    if (c.parentNode) c.parentNode.removeChild(c);
    const i = ref ? this.childNodes.indexOf(ref) : -1;
    if (ref && i < 0) throw new Error("the reference node is not a child");
    if (i < 0) this.childNodes.push(c); else this.childNodes.splice(i, 0, c);
    c.parentNode = this;
    return c;
  }
  removeChild(c) {
    const i = this.childNodes.indexOf(c);
    if (i < 0) throw new Error("not a child");
    this.childNodes.splice(i, 1);
    c.parentNode = null;
    return c;
  }
  replaceChild(n, old) { this.insertBefore(n, old); this.removeChild(old); return old; }
  contains(n) { for (; n; n = n.parentNode) if (n === this) return true; return false; }
  get textContent() { return this.childNodes.map((c) => c.textContent).join(""); }
  set textContent(v) {
    for (const c of this.childNodes) c.parentNode = null;
    this.childNodes = [];
    if (v) this.appendChild(this.ownerDocument.createTextNode(String(v)));
  }
  querySelectorAll(sel) { const out = []; walk(this, (n) => { if (n.nodeType === 1 && matches(n, sel)) out.push(n); }); return out; }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  getElementById(id) { return this.querySelector("#" + id); }
}

class Text extends Node {
  constructor(data, doc, type) { super(type || 3, doc); this.data = data; }
  get nodeName() { return this.nodeType === 3 ? "#text" : "#comment"; }
  get textContent() { return this.nodeType === 3 ? this.data : ""; }
  cloneNode() { return new Text(this.data, this.ownerDocument, this.nodeType); }
}

class Fragment extends Node {
  constructor(doc) { super(11, doc); }
  get nodeName() { return "#document-fragment"; }
  cloneNode(deep) { const f = new Fragment(this.ownerDocument); if (deep) for (const c of this.childNodes) f.appendChild(c.cloneNode(true)); return f; }
}

const CONTROLS = new Set(["input", "textarea", "select"]);

class Element extends Node {
  constructor(tag, doc) {
    super(1, doc);
    this.localName = tag.toLowerCase();
    this.tagName = tag.toUpperCase();
    this.attributes = [];
    this.listeners = {};
    if (this.localName === "template") this.content = new Fragment(doc);
  }
  get nodeName() { return this.tagName; }
  getAttribute(n) { const a = this.attributes.find((x) => x.name === n); return a ? a.value : null; }
  setAttribute(n, v) { const a = this.attributes.find((x) => x.name === n); if (a) a.value = String(v); else this.attributes.push({ name: n, value: String(v) }); }
  removeAttribute(n) { this.attributes = this.attributes.filter((x) => x.name !== n); }
  hasAttribute(n) { return this.getAttribute(n) !== null; }
  get id() { return this.getAttribute("id") || ""; }
  set id(v) { this.setAttribute("id", v); }
  get className() { return this.getAttribute("class") || ""; }
  set className(v) { this.setAttribute("class", v); }
  get classList() {
    const el = this, words = () => el.className.split(/\s+/).filter(Boolean);
    const set = (on, c) => { const w = words().filter((x) => x !== c); if (on) w.push(c); el.className = w.join(" "); };
    return {
      contains: (c) => words().includes(c),
      add: (...cs) => cs.forEach((c) => { if (!words().includes(c)) set(true, c); }),
      remove: (...cs) => cs.forEach((c) => set(false, c)),
      toggle: (c, on) => { const want = on === undefined ? !words().includes(c) : !!on; if (want !== words().includes(c)) set(want, c); return want; },
    };
  }
  /* Inline style is kept as plain properties; nothing reads it back as an attribute. */
  get style() { return this._style || (this._style = {}); }
  get hidden() { return this.hasAttribute("hidden"); }
  set hidden(v) { if (v) this.setAttribute("hidden", ""); else this.removeAttribute("hidden"); }
  get open() { return this.hasAttribute("open"); }
  set open(v) { if (v) this.setAttribute("open", ""); else this.removeAttribute("open"); }
  get type() { return this.getAttribute("type") || ""; }
  set type(v) { this.setAttribute("type", v); }
  get isContentEditable() { return false; }
  /* The table parts the hub's scripts walk: a table's head and bodies, a section's rows and a row's cells. */
  get tHead() { return this.children.find((c) => c.localName === "thead") || null; }
  get tBodies() { return this.children.filter((c) => c.localName === "tbody"); }
  get rows() { return this.children.filter((c) => c.localName === "tr"); }
  get cells() { return this.children.filter((c) => c.localName === "td" || c.localName === "th"); }
  /* As in a browser, what a person types lives apart from the value attribute and wins over it from then on. */
  get value() {
    if (!CONTROLS.has(this.localName)) return undefined;
    if (this._value !== undefined) return this._value;
    if (this.localName === "textarea") return this.textContent;
    if (this.localName === "select") { const o = this.querySelector("option[selected]") || this.querySelector("option"); return o ? o.getAttribute("value") || o.textContent : ""; }
    return this.getAttribute("value") || "";
  }
  set value(v) { this._value = String(v); }
  get checked() { if (this.localName !== "input") return undefined; return this._checked !== undefined ? this._checked : this.hasAttribute("checked"); }
  set checked(v) { this._checked = !!v; }
  matches(sel) { return matches(this, sel); }
  closest(sel) { for (let n = this; n && n.nodeType === 1; n = n.parentNode) if (matches(n, sel)) return n; return null; }
  getClientRects() { for (let n = this; n && n.nodeType === 1; n = n.parentNode) if (n.hidden) return []; return [{}]; }
  addEventListener(name, fn) { (this.listeners[name] = this.listeners[name] || []).push(fn); }
  click() { for (const fn of this.listeners.click || []) fn({ target: this }); }
  cloneNode(deep) {
    const e = new Element(this.localName, this.ownerDocument);
    e.attributes = this.attributes.map((a) => ({ name: a.name, value: a.value }));
    if (this._value !== undefined) e._value = this._value;
    if (this._checked !== undefined) e._checked = this._checked;
    if (deep) {
      for (const c of this.childNodes) e.appendChild(c.cloneNode(true));
      if (this.content) for (const c of this.content.childNodes) e.content.appendChild(c.cloneNode(true));
    }
    return e;
  }
}

class Document extends Node {
  constructor() { super(9, null); this.activeElement = null; this.visibilityState = "visible"; this.listeners = {}; }
  get nodeName() { return "#document"; }
  get documentElement() { return this.firstElementChild; }
  get head() { return this.documentElement.querySelector("head"); }
  get body() { return this.documentElement.querySelector("body"); }
  createElement(t) { return new Element(t, this); }
  createTextNode(d) { return new Text(d, this); }
  createComment(d) { return new Text(d, this, 8); }
  createDocumentFragment() { return new Fragment(this); }
  importNode(n, deep) { return n.cloneNode(deep); }
  addEventListener(name, fn) { (this.listeners[name] = this.listeners[name] || []).push(fn); }
  dispatchEvent(ev) { for (const fn of this.listeners[ev.type] || []) fn(ev); return true; }
}

function parse(html) {
  const doc = new Document();
  const stack = [doc];
  const top = () => { const t = stack[stack.length - 1]; return t.localName === "template" ? t.content : t; };
  let i = 0;
  while (i < html.length) {
    if (html.startsWith("<!--", i)) {
      const e = html.indexOf("-->", i);
      top().appendChild(doc.createComment(html.slice(i + 4, e)));
      i = e + 3;
      continue;
    }
    if (html.startsWith("<!", i)) { i = html.indexOf(">", i) + 1; continue; }
    if (html.startsWith("</", i)) {
      const e = html.indexOf(">", i);
      const tag = html.slice(i + 2, e).trim().toLowerCase();
      for (let k = stack.length - 1; k > 0; k--) if (stack[k].localName === tag) { stack.length = k; break; }
      i = e + 1;
      continue;
    }
    const m = html[i] === "<" && /^<([a-zA-Z][\w-]*)((?:\s+[^\s=>\/]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+))?)*)\s*(\/?)>/.exec(html.slice(i));
    if (m) {
      const el = doc.createElement(m[1]);
      const re = /([^\s=>\/]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/g;
      let a;
      while ((a = re.exec(m[2]))) el.setAttribute(a[1].toLowerCase(), decode(a[2] !== undefined ? a[2] : a[3] !== undefined ? a[3] : a[4] !== undefined ? a[4] : ""));
      top().appendChild(el);
      i += m[0].length;
      const lc = el.localName;
      if (RAW.has(lc)) {
        const end = html.toLowerCase().indexOf("</" + lc, i);
        const txt = html.slice(i, end);
        if (txt) el.appendChild(doc.createTextNode(lc === "textarea" || lc === "title" ? decode(txt) : txt));
        i = html.indexOf(">", end) + 1;
        continue;
      }
      if (!VOID.has(lc) && !m[3]) stack.push(el);
      continue;
    }
    const e = html.indexOf("<", i + 1);
    const end = e < 0 ? html.length : e;
    top().appendChild(doc.createTextNode(decode(html.slice(i, end))));
    i = end;
  }
  return doc;
}

/* The same markup as a browser would serialise it, enough for a test to compare what the page shows. */
function html(n) {
  if (n.nodeType === 3) return n.data.replace(/&/g, "&amp;").replace(/</g, "&lt;");
  if (n.nodeType === 8) return "<!--" + n.data + "-->";
  const inner = (n.content ? n.content.childNodes : n.childNodes).map(html).join("");
  if (n.nodeType !== 1) return inner;
  const at = n.attributes.map((a) => " " + a.name + (a.value === "" ? "" : '="' + a.value.replace(/"/g, "&quot;") + '"')).join("");
  return "<" + n.localName + at + ">" + (VOID.has(n.localName) ? "" : inner + "</" + n.localName + ">");
}

class DOMParser {
  parseFromString(text) { return parse(text); }
}

module.exports = { parse, html, DOMParser, Document };
