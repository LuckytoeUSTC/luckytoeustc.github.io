"use strict";

const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const ROOT = path.join(__dirname, "..");
const VIDEO = "https://www.bilibili.com/video/BV1Tg1SzUEvK/";
const DYNAMIC = "https://t.bilibili.com/123456789";
const OPUS = "https://www.bilibili.com/opus/123456789";
const NODE = { TEXT_NODE: 3, ELEMENT_NODE: 1 };

function surface(fields = {}, selectors = {}, lists = {}) {
  return {
    nodeType: 1, tagName: "DIV", childNodes: [],
    getAttribute: () => null,
    getClientRects: () => [{}],
    querySelector: (selector) => selectors[selector] || null,
    querySelectorAll: (selector) => lists[selector] || [],
    ...fields
  };
}

function commentNode(uid, name, value, display = "1 hour ago") {
  const content = surface({ textContent: value, childNodes: [{ nodeType: 3, textContent: value }] });
  const info = surface({}, {
    "#user-name": surface({ getAttribute: (name) => name === "data-user-profile-id" ? uid : null }),
    "#user-name a": { innerText: name, href: "https://space.bilibili.com/" + uid }
  });
  const actions = surface({}, { "#pubdate": { innerText: display } });
  return surface({ shadowRoot: surface({}, {
    "bili-comment-user-info": { shadowRoot: info },
    "bili-rich-text": { shadowRoot: surface({}, { "#contents": content }) },
    "bili-comment-action-buttons-renderer": { shadowRoot: actions }
  }) });
}

function sourceDocument({ expanded = false, pending = false } = {}) {
  const replies = [commentNode("123", expanded ? "Renamed reader" : "Reader", "Initially visible reply.", expanded ? "2 hours ago" : "1 hour ago")];
  if (expanded) replies.push(commentNode("456", "Another reader", "An unrelated expanded reply."));
  const repliesRoot = surface({}, { "#view-more": pending ? { innerText: "View more replies", getClientRects: () => [{}] } : null }, {
    "bili-comment-reply-renderer": replies
  });
  const thread = surface({ shadowRoot: surface({}, {
    "bili-comment-renderer": commentNode("180947374", "Creator", "A substantive creator explanation."),
    "bili-comment-replies-renderer": { shadowRoot: repliesRoot }
  }) });
  const comments = surface({}, {
    "bili-comments-header-renderer": { shadowRoot: surface({}, { "#count": { innerText: expanded || pending ? "3" : "2" } }) },
    "#end": { innerText: "\u6ca1\u6709\u66f4\u591a\u8bc4\u8bba", getClientRects: () => [{}] }
  }, { "bili-comment-thread-renderer": [thread] });
  const body = { innerText: "Observed video description." };
  Object.defineProperty(body, "innerHTML", { get() { throw new Error("Unused video markup must not be read."); } });
  const description = surface({ textContent: body.innerText }, { ".desc-info-text": body });
  return surface({ readyState: "complete" }, {
    "bili-comments": { shadowRoot: comments },
    "a.up-name": { innerText: "Creator", href: "https://space.bilibili.com/180947374" },
    "#viewbox_report h1": { innerText: "Video title" },
    "#viewbox_report": { innerText: "2026-12-01 08:30:00" },
    "#v_desc": description,
    ".opus-module-content": surface({ innerText: "Observed dynamic.", innerHTML: "<p>Observed dynamic.</p>" })
  });
}

function collect(file, argument, current = VIDEO, fixture = {}) {
  const source = fs.readFileSync(path.join(ROOT, "browser-adapters", file), "utf8");
  const context = vm.createContext({
    URL, Node: NODE, location: new URL(current), document: sourceDocument(fixture),
    getComputedStyle: () => ({ display: "block", visibility: "visible" })
  });
  return vm.runInContext(source, context)(argument);
}

test("discussion previews require explicit initial evidence and never use legacy root positions", () => {
  const base = { url: VIDEO, item_id: "fixture" };
  for (const phase of [undefined, "unknown", "expanded", "invalid"]) {
    const result = collect("bilibili-comments.js", { ...base, preview_phase: phase });
    assert.equal(result.threads[0].replies[0].is_default_preview, false);
    assert.equal(result.acquisition.replies_complete, false);
    assert.equal(result.acquisition.default_preview_complete, undefined);
    assert.equal(result.acquisition.creator_scan_complete, undefined);
  }
  const initial = collect("bilibili-comments.js", { ...base, preview_phase: "initial" });
  assert.equal(initial.threads[0].replies[0].is_default_preview, true);
  assert.equal(initial.acquisition.replies_complete, true);
  assert.equal(initial.acquisition.default_preview_complete, undefined);
  const legacy = collect("bilibili-comments.js", { ...base, preview_phase: "initial", expanded_root_indices: [0] });
  assert.equal(legacy.threads[0].replies[0].is_default_preview, false);
  assert.equal(legacy.diagnostics.preview_phase, "unknown");
  assert.match(legacy.diagnostics.warnings[0], /indices are ignored/);
});

test("initial previews survive expanded supplements through existing stable identity and merge rules", () => {
  const base = { url: VIDEO, item_id: "fixture" };
  const initial = collect("bilibili-comments.js", { ...base, preview_phase: "initial" }, VIDEO, { pending: true });
  const expanded = collect("bilibili-comments.js", { ...base, preview_phase: "expanded" }, VIDEO, { expanded: true });
  assert.equal(initial.threads[0].replies[0].platform_comment_id, null);
  assert.equal(expanded.threads[0].replies[0].is_default_preview, false);
  const script = `
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path('tests').resolve()))
from test_reviews import DEFAULT_SOURCES, REGISTRY, T2, T3, original, seed
from bizhiproof.model import ingest_document, public_feed, walk_comments
from tools.prepare_comments import convert
state = seed(original(uid='180947374'))
identity = next(iter(state['items']))
first_id = None
for index, observed in enumerate(json.load(sys.stdin)):
    observed['item_id'] = identity
    observed['observed_at'] = [T2, T3][index]
    root = observed['threads'][0]
    root['selection'] = {'include': True, 'reason': 'Substantive creator explanation.'}
    for reply in root['replies']:
        reply['selection'] = {'include': False, 'reason': 'Not independently selected.'}
    if index:
        observed['acquisition'].update(creator_scan_complete=True, default_preview_complete=True)
    batches, _ = convert([observed], state, REGISTRY, DEFAULT_SOURCES)
    for _, batch in batches:
        state, _ = ingest_document(state, batch, now=[T2, T3][index], sources=DEFAULT_SOURCES)
    preview = state['items'][identity]['comments']['threads'][0]['replies'][0]
    if not index:
        first_id = preview['id']
    assert preview['id'] == first_id
    assert preview['is_default_preview'] is True
exported = public_feed(state, DEFAULT_SOURCES)['items'][0]['comments']
assert exported['coverage'] == 'complete'
assert len(list(walk_comments(state['items'][identity]['comments']['threads']))) == 3
assert len(list(walk_comments(exported['threads']))) == 2
print(json.dumps(exported['threads'][0]['replies'][0]))
`;
  const retained = JSON.parse(execFileSync("python3", ["-c", script], {
    cwd: ROOT, input: JSON.stringify([initial, expanded]), encoding: "utf8"
  }));
  assert.match(retained.id, /^dom-sha256:/);
  assert.equal(retained.author.name, "Renamed reader");
  assert.equal(retained.created_display, "2 hours ago");
  assert.equal(retained.text, "Initially visible reply.");
  assert.equal(retained.is_default_preview, true);
});

test("Bilibili original and discussion identity guards reject same IDs at unrelated origins or paths", () => {
  const badVideoPages = [
    VIDEO.replace("www.bilibili.com", "example.test"),
    VIDEO.replace("/video/", "/other/"),
    VIDEO.replace("https:", "http:"),
    VIDEO.replace("www.bilibili.com", "www.bilibili.com:8443"),
    VIDEO.replace("www.bilibili.com", "reader@www.bilibili.com"),
    VIDEO.replace("BV1Tg1SzUEvK/", "BV1Tg1SzUEvK-extra/")
  ];
  for (const current of badVideoPages) {
    assert.ok(collect("bilibili-original.js", VIDEO, current).error);
    assert.throws(() => collect("bilibili-comments.js", { url: VIDEO }, current), /does not match/);
  }
  assert.ok(collect("bilibili-original.js", badVideoPages[0]).error);
  assert.throws(() => collect("bilibili-comments.js", { url: badVideoPages[0] }), /does not match/);
  const video = collect("bilibili-original.js", VIDEO, VIDEO + "?p=2");
  assert.equal(video.body_text, "Observed video description.");
  assert.equal(Object.hasOwn(video, "body_html"), false);
  assert.equal(collect("bilibili-comments.js", { url: VIDEO }, VIDEO + "?p=2").threads.length, 1);
});

test("dynamic identities preserve the documented t-to-opus mapping with the same strict source checks", () => {
  assert.equal(collect("bilibili-dynamic-original.js", DYNAMIC, OPUS).url, DYNAMIC);
  assert.equal(collect("bilibili-comments.js", { url: DYNAMIC }, OPUS).threads.length, 1);
  for (const current of [OPUS.replace("www.bilibili.com", "example.test"), OPUS.replace("https:", "http:"), OPUS.replace("/opus/", "/other/"), OPUS.replace("123456789", "987654321")]) {
    assert.throws(() => collect("bilibili-dynamic-original.js", DYNAMIC, current), /must match/);
    assert.throws(() => collect("bilibili-comments.js", { url: DYNAMIC }, current), /does not match/);
  }
});

function element(tag, attributes = {}, children = []) {
  return {
    nodeType: 1, tagName: tag.toUpperCase(), childNodes: children, className: "",
    getAttribute: (name) => attributes[name] ?? null,
    setAttribute(name, value) { attributes[name] = value; },
    append(child) { this.childNodes.push(child); }
  };
}

test("reader sanitization preserves canonical table captions and formula styling without unsafe attributes", () => {
  const text = (value) => ({ nodeType: 3, textContent: value });
  const sourceBody = [
    element("table", {}, [element("caption", {}, [text("Observed table caption")]), element("tbody", {}, [])]),
    element("p", {}, [
      element("img", { src: "https://example.test/formula.png", "data-tex": "x^2", onerror: "run()" }),
      element("img", { src: "https://example.test/picture.png", "data-tex": " " }),
      element("img", { src: "https://example.test/legacy.png", class: "math" }),
      element("script", {}, [text("run()")])
    ])
  ];
  const source = fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8");
  const definitions = source.replace(/\nstartReader\(\);\s*$/, "\n");
  assert.notEqual(definitions, source);
  const context = vm.createContext({
    URL, Node: NODE, window: { location: { href: "https://example.test/reader/" } },
    document: { createElement: (tag) => element(tag), createTextNode: text },
    DOMParser: class { parseFromString() { return { body: { childNodes: sourceBody } }; } }
  });
  vm.runInContext(definitions, context);
  const result = vm.runInContext('sanitizeHTML("fixture", "https://www.zhihu.com/")', context);
  const caption = result.childNodes[0].childNodes[0];
  assert.equal(caption.tagName, "CAPTION");
  assert.equal(caption.childNodes[0].textContent, "Observed table caption");
  const images = result.childNodes[1].childNodes;
  assert.equal(images.length, 3);
  assert.deepEqual(Array.from(images, (image) => image.className), ["formula", "", "formula"]);
  assert.equal(images[0].src, "https://example.test/formula.png");
  assert.equal(images[0].getAttribute("data-tex"), null);
  assert.equal(images[0].getAttribute("onerror"), null);
});
