"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const root = path.join(__dirname, "..");
const source = fs.readFileSync(path.join(root, "web/app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "web/index.html"), "utf8");
const storageKey = "bizhiproof.clean.v1";
const firstTime = "2026-12-02T08:00:00Z";
const secondTime = "2026-12-02T09:00:00Z";
const thirdTime = "2026-12-02T10:00:00Z";

class EventTargetStub {
  constructor() { this.listeners = new Map(); }
  addEventListener(type, listener) {
    if (!this.listeners.has(type)) this.listeners.set(type, []);
    this.listeners.get(type).push(listener);
  }
  dispatch(type, values = {}) {
    const event = { type, target: this, preventDefault() {}, ...values };
    for (const listener of this.listeners.get(type) || []) listener(event);
  }
}

class ElementStub extends EventTargetStub {
  constructor() {
    super();
    this.innerHTML = "";
    this.textContent = "";
    this.className = "";
    this.dataset = {};
    this.attributes = new Map();
    this.childNodes = [];
    this.scrollTop = 0;
    this.hidden = false;
    this.style = { removeProperty(name) { delete this[name]; } };
    this.classList = {
      toggle: (name, force) => {
        const values = new Set(this.className.split(/\s+/).filter(Boolean));
        const include = force === undefined ? !values.has(name) : force;
        if (include) values.add(name); else values.delete(name);
        this.className = [...values].join(" ");
        return include;
      },
      contains: (name) => this.className.split(/\s+/).includes(name)
    };
  }
  setAttribute(name, value) { this.attributes.set(name, String(value)); }
  removeAttribute(name) { this.attributes.delete(name); }
  getAttribute(name) { return this.attributes.get(name) ?? null; }
  querySelector() { return null; }
  querySelectorAll() { return []; }
  replaceChildren(...children) {
    this.childNodes = children;
    this.innerHTML = "";
    this.textContent = "";
  }
}

function storageHub() {
  const values = new Map();
  const clients = [];
  const writes = [];
  function notify(origin, key, oldValue, newValue) {
    for (const client of clients) {
      if (client === origin) continue;
      queueMicrotask(() => client.window.dispatch("storage", {
        key, oldValue, newValue, storageArea: client.storage,
        url: "https://example.test/bizhi/"
      }));
    }
  }
  return {
    values,
    writes,
    connect(window, failures = {}) {
      const client = { window };
      client.storage = {
        getItem(key) {
          if (failures.read) throw new Error("Storage unavailable");
          return values.get(key) ?? null;
        },
        setItem(key, value) {
          if (failures.write) throw new Error("Storage full");
          const oldValue = values.get(key) ?? null;
          values.set(key, String(value));
          writes.push([key, String(value)]);
          if (oldValue !== String(value)) notify(client, key, oldValue, String(value));
        },
        removeItem(key) {
          const oldValue = values.get(key) ?? null;
          values.delete(key);
          notify(client, key, oldValue, null);
        }
      };
      clients.push(client);
      return client.storage;
    },
    corrupt(value) {
      const oldValue = values.get(storageKey) ?? null;
      values.set(storageKey, value);
      notify(null, storageKey, oldValue, value);
    }
  };
}

function feedFixture() {
  const items = [
    ["bili-a", "bilibili", "a"],
    ["bili-b", "bilibili", "b"],
    ["zhihu-c", "zhihu", "c"],
    ["history", "zhihu", "old"]
  ].map(([id, platform, author]) => ({
    id, platform, kind: platform === "zhihu" ? "answer" : "text_post",
    title: id, author: { id: author, name: `Author ${author}` },
    published_at: firstTime, status: { body: "not_applicable", images: "not_applicable" }
  }));
  const itemIds = ["bili-a", "bili-b", "zhihu-c"];
  return {
    schema_version: 1, updated_at: firstTime, items,
    tide: {
      collection_id: "round-1", started_at: firstTime, finished_at: firstTime,
      status: "partial", item_ids: itemIds, run_ids: ["run-1", "run-zhihu"],
      source_ids: ["bilibili:following", "zhihu:c:answers"], missing_source_ids: [],
      coverage_complete: false
    },
    runs: [{
      id: "run-1", collection_id: "round-1", source_id: "bilibili:following",
      purpose: "discovery", activity: "source_collection", status: "partial",
      started_at: firstTime, finished_at: firstTime, discovered_item_ids: ["bili-a", "bili-b"]
    }, {
      id: "run-zhihu", collection_id: "round-1", source_id: "zhihu:c:answers",
      purpose: "discovery", activity: "source_collection", status: "partial",
      started_at: firstTime, finished_at: firstTime, discovered_item_ids: ["zhihu-c"]
    }]
  };
}

function nextBatch(feed, status = "partial", time = secondTime, identity = "round-2") {
  const result = structuredClone(feed);
  result.updated_at = time;
  const run = {
    id: `${identity}-run`, collection_id: identity, source_id: "bilibili:following",
    purpose: "discovery", activity: "source_collection", status,
    started_at: time, finished_at: time, discovered_item_ids: []
  };
  result.runs.push(run);
  result.tide = {
    ...result.tide, collection_id: identity, started_at: time, finished_at: time,
    status, item_ids: [], run_ids: [run.id], coverage_complete: status === "complete"
  };
  return result;
}

async function openReader(feed, hub = storageHub(), failures = {}, options = {}) {
  const elements = new Map([...html.matchAll(/\bid="([^"]+)"/g)].map((match) => [`#${match[1]}`, new ElementStub()]));
  if (options.legacyFooter) {
    elements.delete("#clean-button");
    elements.set("#feed-button", new ElementStub());
  }
  const document = new EventTargetStub();
  document.hidden = false;
  document.querySelector = (selector) => elements.get(selector) ?? null;
  document.querySelectorAll = () => [];
  document.createElement = () => new ElementStub();
  const window = new EventTargetStub();
  window.location = { href: "https://example.test/bizhi/" };
  window.localStorage = hub.connect(window, failures);
  let requests = 0;
  const errors = [];
  const context = vm.createContext({
    URL, AbortController, document, window, localStorage: window.localStorage,
    console: { error: (...args) => errors.push(args), warn() {} },
    fetch: async () => { requests++; return { ok: true, json: async () => structuredClone(feed) }; },
    setTimeout: () => 1, clearTimeout() {}, setInterval: () => 1
  });
  await vm.runInContext(source, context);
  await new Promise((resolve) => setImmediate(resolve));
  const view = vm.runInContext("({ state, activeItems })", context);
  assert.equal(errors.length, 0, "the published feed should load without an exception");
  return {
    hub, elements, view, window, errors,
    requests: () => requests,
    clean: (type = "dblclick") => elements.get("#clean-button").dispatch(type),
    cleaned: () => elements.get("#updated-status").dataset.cleaned === "true",
    activeIds: () => Array.from(view.activeItems(), (item) => item.id).sort(),
    directory(platform, author) {
      const button = { dataset: { platform, ...(author ? { author: `${platform}:${author}` } : {}) } };
      elements.get("#directory-tree").dispatch("click", { target: { closest: () => button } });
    },
    stream(enabled) {
      const control = elements.get("#mode-switch");
      control.checked = enabled;
      control.dispatch("change");
    }
  };
}

test("Clean requires a double click and clears Tide across all filters while preserving Stream", async () => {
  assert.doesNotMatch(html, /id="feed-button"/);
  assert.match(html, /id="clean-button"/);
  const page = await openReader(feedFixture());
  page.directory("bilibili", "a");
  assert.equal(page.view.state.visible.length, 1);
  page.clean("click");
  assert.deepEqual(page.activeIds(), ["bili-a", "bili-b", "zhihu-c"]);
  assert.equal(page.cleaned(), false);
  page.clean();
  assert.deepEqual(page.activeIds(), []);
  assert.equal(page.cleaned(), true);
  page.directory("bilibili", "b");
  assert.equal(page.view.state.visible.length, 0);
  page.directory("zhihu", "c");
  assert.equal(page.view.state.visible.length, 0);
  page.stream(true);
  assert.deepEqual(page.activeIds(), ["bili-a", "bili-b", "history", "zhihu-c"]);
  assert.equal(page.cleaned(), true);
  page.stream(false);
  assert.deepEqual(page.activeIds(), []);
  const saved = page.hub.values.get(storageKey);
  page.clean();
  assert.equal(page.hub.values.get(storageKey), saved);
  assert.equal(page.requests(), 1, "Clean and navigation must not refetch publication data");
});

test("cached older HTML without Clean does not block publication data initialization", async () => {
  const page = await openReader(feedFixture(), storageHub(), {}, { legacyFooter: true });
  assert.equal(page.elements.has("#clean-button"), false);
  assert.deepEqual(page.activeIds(), ["bili-a", "bili-b", "zhihu-c"]);
  assert.match(page.elements.get("#reader-content").innerHTML, /class="reader-article"/);
  assert.equal(page.cleaned(), false);
  page.elements.get("#feed-button").dispatch("click");
  assert.equal(page.requests(), 1, "an obsolete footer must not restore a refresh action");
  assert.equal(page.errors.length, 0);
});

test("Clean survives reopening, supplements, AI review, publication changes, and same-batch retries", async () => {
  const hub = storageHub();
  const first = await openReader(feedFixture(), hub);
  first.clean();
  const changed = feedFixture();
  changed.updated_at = thirdTime;
  changed.publication = { updated_at: thirdTime };
  changed.tide.finished_at = thirdTime;
  changed.runs[0].finished_at = thirdTime;
  changed.runs.push(
    { id: "supplement", collection_id: "supplement", purpose: "supplement", activity: "source_collection", status: "partial", started_at: secondTime, finished_at: secondTime },
    { id: "analysis", collection_id: "analysis", purpose: "supplement", activity: "ai_review", status: "partial", started_at: thirdTime, finished_at: thirdTime },
    { id: "bootstrap", collection_id: "bootstrap", purpose: "bootstrap", status: "complete", started_at: thirdTime, finished_at: thirdTime }
  );
  const reopened = await openReader(changed, hub);
  assert.deepEqual(reopened.activeIds(), []);
  assert.equal(reopened.cleaned(), true);
  reopened.stream(true);
  assert.equal(reopened.activeIds().length, 4);
});

test("a new valid discovery clears the cleaned state even when it discovers no items", async () => {
  for (const status of ["partial", "complete"]) {
    const hub = storageHub();
    const previous = await openReader(feedFixture(), hub);
    previous.clean();
    const current = await openReader(nextBatch(feedFixture(), status), hub);
    assert.equal(current.cleaned(), false, status);
    assert.deepEqual(current.activeIds(), []);
    current.stream(true);
    assert.equal(current.activeIds().length, 4);
  }
});

test("failed and blocked discoveries do not release Clean or undo a later successful release", async () => {
  for (const status of ["failed", "blocked"]) {
    const hub = storageHub();
    const previous = await openReader(feedFixture(), hub);
    previous.clean();
    const unsuccessful = await openReader(nextBatch(feedFixture(), status), hub);
    assert.equal(unsuccessful.cleaned(), true, status);
    const afterSuccess = nextBatch(nextBatch(feedFixture()), status, thirdTime, "round-3");
    const current = await openReader(afterSuccess, hub);
    assert.equal(current.cleaned(), false, "an earlier successful new check must still count");
    current.stream(true);
    assert.equal(current.activeIds().length, 4);
  }
});

test("Clean synchronizes between tabs without allowing a stale tab to lower the saved watermark", async () => {
  const hub = storageHub();
  const oldPage = await openReader(feedFixture(), hub);
  const peer = await openReader(feedFixture(), hub);
  oldPage.clean();
  await new Promise((resolve) => setImmediate(resolve));
  assert.equal(peer.cleaned(), true);
  assert.deepEqual(peer.activeIds(), []);
  peer.stream(true);
  assert.equal(peer.activeIds().length, 4);
  const newPage = await openReader(nextBatch(feedFixture()), hub);
  assert.equal(newPage.cleaned(), false);
  newPage.clean();
  await new Promise((resolve) => setImmediate(resolve));
  const newestMarker = hub.values.get(storageKey);
  oldPage.clean();
  await new Promise((resolve) => setImmediate(resolve));
  assert.equal(hub.values.get(storageKey), newestMarker);
  assert.equal(newPage.cleaned(), true);
  assert.equal(peer.cleaned(), true);
  assert.equal(oldPage.requests(), 1);
  assert.equal(peer.requests(), 1);
});

test("corrupt or unavailable storage does not break loaded content or the current page's Clean action", async () => {
  const hub = storageHub();
  hub.values.set(storageKey, "{broken");
  const page = await openReader(feedFixture(), hub);
  assert.equal(page.activeIds().length, 3);
  page.clean();
  hub.corrupt('{"version":1,"collection_id":{},"started_at":"invalid"}');
  await new Promise((resolve) => setImmediate(resolve));
  page.stream(true);
  assert.equal(page.activeIds().length, 4);
  assert.equal(page.errors.length, 0);
  const unavailable = await openReader(feedFixture(), storageHub(), { read: true, write: true });
  assert.equal(unavailable.activeIds().length, 3);
  unavailable.clean();
  assert.deepEqual(unavailable.activeIds(), []);
  assert.equal(unavailable.cleaned(), true);
  unavailable.stream(true);
  assert.equal(unavailable.activeIds().length, 4);
  assert.equal(unavailable.errors.length, 0);
});
