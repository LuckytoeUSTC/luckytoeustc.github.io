"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../web/app.js"), "utf8");
const definitions = source.replace(/\nstartReader\(\);\s*$/, "\n");
assert.notEqual(definitions, source, "The reader must expose an explicit startup boundary.");
const context = vm.createContext({ URL, window: { location: { href: "https://example.test/bizhi/" } } });
vm.runInContext(definitions, context);
const view = vm.runInContext("({ renderDiscussion, renderAIReview, commentTime, officialEmbed, latestSourceCheckTime, formatDate, renderDirectory, activeItems, state })", context);

function comment(id, name, replies = []) {
  return { id, author: { id, name }, text: `Comment ${id}`, created_at: null, replies };
}

function item(threads) {
  return {
    platform: "bilibili", author: { id: "creator" }, status: { comments: "partial", body: "ready" },
    comments: { scope: "full", coverage: "partial", threads }, stale_components: []
  };
}

test("directory hides zero counts for the active mode and clears a hidden author selection", () => {
  const directory = { innerHTML: "" };
  context.document = { querySelector: (selector) => selector === "#directory-tree" ? directory : null };
  const previous = { ...view.state };
  try {
    view.state.authors = [
      { key: "bilibili:current", platform: "bilibili", name: "Current author" },
      { key: "bilibili:historical", platform: "bilibili", name: "Historical author" },
      { key: "bilibili:unused", platform: "bilibili", name: "Unused author" },
      { key: "zhihu:unused", platform: "zhihu", name: "Unused Zhihu author" }
    ];
    view.state.items = [
      { id: "new-1", platform: "bilibili", author: { id: "current" } },
      { id: "new-2", platform: "bilibili", author: { id: "current" } },
      { id: "old-1", platform: "bilibili", author: { id: "historical" } }
    ];
    view.state.platform = "bilibili";
    view.state.author = "bilibili:historical";
    view.state.tideIds = new Set(["new-1", "new-2"]);
    view.state.stream = true;
    view.renderDirectory(view.activeItems());
    assert.match(directory.innerHTML, /Historical author/);
    assert.doesNotMatch(directory.innerHTML, /Unused author|Unused Zhihu author|\(0\)/);
    view.state.stream = false;
    view.renderDirectory(view.activeItems());
    assert.match(directory.innerHTML, /Current author<span class="author-count"> \(2\)/);
    assert.doesNotMatch(directory.innerHTML, /Historical author|\(0\)/);
    assert.equal(view.state.author, null);
    assert.equal(view.state.platform, "bilibili");
    assert.match(directory.innerHTML, /class="platform-button"[^>]+data-platform="bilibili" aria-current="true"/);
    view.state.stream = true;
    view.renderDirectory(view.activeItems());
    assert.match(directory.innerHTML, /Historical author/);
    assert.equal(view.state.authors.length, 4);
    view.state.stream = false;
    view.state.tideIds = new Set();
    view.renderDirectory(view.activeItems());
    assert.doesNotMatch(directory.innerHTML, /class="author-button"/);
    assert.equal((directory.innerHTML.match(/class="platform-button"/g) || []).length, 2);
  } finally {
    Object.assign(view.state, previous);
    delete context.document;
  }
});

test("partial collection still displays retained comments and source timestamp precision", () => {
  const root = comment("root", "Reader");
  const preview = comment("preview", "Creator");
  preview.author.id = "creator";
  preview.created_display = "11-30";
  preview.is_default_preview = true;
  root.replies.push(preview);
  const result = view.renderDiscussion(item([root]));
  assert.match(result, />Reviews</);
  assert.match(result, /Comment root/);
  assert.match(result, /Comment preview/);
  assert.match(result, /comment-creator/);
  assert.match(result, /<time class="comment-date">11-30<\/time>/);
  assert.doesNotMatch(result, /<details|hidden|partial|coverage/);
});

test("all reply levels remain present while explicit reply targets remain readable", () => {
  const root = comment("root", "Initial author");
  let cursor = root;
  for (let depth = 1; depth <= 10; depth++) {
    const reply = comment(`reply-${depth}`, `Reader ${depth}`);
    cursor.replies.push(reply);
    cursor = reply;
  }
  cursor.reply_to_id = "root";
  const result = view.renderDiscussion(item([root]));
  assert.match(result, /Comment reply-10/);
  assert.equal((result.match(/data-comment-id=/g) || []).length, 11);
  assert.match(result, /Reply to Initial author/);
  assert.match(result, /comment-replies-flat/);
});

test("unrequested and stale discussions are omitted", () => {
  const value = item([comment("root", "Reader")]);
  value.comments.scope = "not_requested";
  assert.equal(view.renderDiscussion(value), "");
  value.comments.scope = "uploader_selected";
  assert.match(view.renderDiscussion(value), /Comment root/);
  value.stale_components = ["comments"];
  assert.equal(view.renderDiscussion(value), "");
});

test("source display labels stay literal and exact timestamps retain seconds", () => {
  assert.equal(view.commentTime({ created_display: "Yesterday 14:30" }), '<time class="comment-date">Yesterday 14:30</time>');
  assert.match(view.commentTime({ created_at: "2026-12-02T07:08:09Z" }), />2026-12-02 15:08:09</);
  assert.match(view.commentTime({ created_at: "2026-12-02" }), /datetime="2026-12-02"/);
  assert.doesNotMatch(view.commentTime({ created_at: "2026-12-02" }), /00:00/);
});

test("only the footer omits the year while displaying Beijing month, day, and seconds", () => {
  assert.equal(view.formatDate("2026-12-02T07:08:58Z", true), "12-02 15:08:58");
  assert.match(view.formatDate("2026-12-02T07:08:58Z"), /2026/);
  assert.match(view.commentTime({ created_at: "2026-12-02T07:08:58Z" }), /2026-12-02 15:08:58/);
});

test("source comments are text, not executable markup", () => {
  const root = comment('root" onclick="run()', '<img src=x onerror="run()">');
  root.text = "<script>run()</script>";
  root.created_display = "<svg onload=run()>";
  const result = view.renderDiscussion(item([root]));
  assert.doesNotMatch(result, /<script|<img|<svg|data-comment-id="root" onclick/);
  assert.match(result, /&lt;script&gt;/);
});

test("image-only comments retain safe source images without duplicating them", () => {
  const root = comment("image-root", "Reader");
  root.text = "";
  root.images = [
    { url: "https://example.test/comment.png", alt: 'Figure "one"' },
    { url: "https://example.test/comment.png", alt: "Repeated image" },
    { url: "javascript:run()", alt: "Unsafe" }
  ];
  const result = view.renderDiscussion(item([root]));
  assert.match(result, /comment-images/);
  assert.match(result, /src="https:\/\/example.test\/comment.png"/);
  assert.match(result, /alt="Figure &quot;one&quot;"/);
  assert.equal((result.match(/<img /g) || []).length, 1);
  assert.doesNotMatch(result, /javascript:|Repeated image|Unsafe/);
});

test("AI review is separate, safely linked, and shown only for a current ready body", () => {
  const value = {
    status: { body: "ready" }, stale_components: [],
    ai_review: {
      status: "ready", summary: "Main idea.\n\nSecond paragraph.", interpretation: "The reasoning.",
      critique: "<script>run()</script>",
      references: [{ label: "Primary source", url: "https://example.test/paper" }, { label: "Unsafe", url: "javascript:run()" }]
    }
  };
  const result = view.renderAIReview(value);
  assert.match(result, />AI Review</);
  for (const label of ["Summary", "Interpretation", "Critique", "References"]) assert.ok(result.includes(`>${label}<`));
  assert.match(result, /<p>Main idea\.<\/p><p>Second paragraph\.<\/p>/);
  assert.match(result, /href="https:\/\/example.test\/paper"/);
  assert.doesNotMatch(result, /javascript:|>Unsafe<|<script>/);
  value.ai_review.status = "stale";
  assert.equal(view.renderAIReview(value), "");
  value.ai_review.status = "ready";
  value.stale_components = ["body"];
  assert.equal(view.renderAIReview(value), "");
  value.stale_components = [];
  value.status.body = "partial";
  assert.equal(view.renderAIReview(value), "");
  value.status.body = "ready";
  value.images = [{ url: "https://example.test/figure.png" }];
  value.status.images = "partial";
  assert.equal(view.renderAIReview(value), "");
  value.status.images = "ready";
  value.stale_components = ["images"];
  assert.equal(view.renderAIReview(value), "");
});

test("AI review generation does not make the observed source time fresher", () => {
  const result = view.latestSourceCheckTime({
    tide: { finished_at: "2026-11-30T12:00:00Z" },
    runs: [
      { finished_at: "2026-12-01T12:00:00Z" },
      { activity: "source_collection", finished_at: "2026-12-01T13:00:00Z" },
      { activity: "ai_review", finished_at: "2026-12-02T12:00:00Z" }
    ]
  });
  assert.equal(result.toISOString(), "2026-12-01T13:00:00.000Z");
  assert.equal(view.latestSourceCheckTime({ runs: [{ activity: "ai_review", finished_at: "2026-12-02T12:00:00Z" }] }), null);
});

test("review rendering leaves official video parameters unchanged", () => {
  const url = new URL(view.officialEmbed({ platform: "bilibili", video: { bvid: "BV1Bg1DzqET4" } }));
  assert.equal(url.hostname, "player.bilibili.com");
  assert.equal(url.searchParams.get("autoplay"), "0");
  assert.equal(url.searchParams.get("danmaku"), "0");
});
