"use strict";

const PLATFORMS = [
  { id: "bilibili", name: "BiliBili", letter: "B" },
  { id: "zhihu", name: "Zhihu", letter: "Z" }
];
const ITEM_TYPE_LABELS = {
  text_post: "Post",
  image_post: "Post",
  repost: "Post",
  dynamic: "Post",
  video: "Video",
  answer: "Answer",
  article: "Article"
};
const MINUTE_MS = 60 * 1000;
const HOUR_MS = 60 * MINUTE_MS;
const DAY_MS = 24 * HOUR_MS;
const CLEAN_STORAGE_KEY = "bizhiproof.clean.v1";
const PUBLIC_BUNDLE_FORMAT = "bizhi-public-bundle-v1";
const PUBLIC_CONTENT_FIELDS = new Set(["body", "images", "comments", "ai_review"]);
const PUBLIC_INDEX_FIELDS = new Set(["last_checked_at", "change_kind"]);
const ITEM_CACHE_MAX_ITEMS = 32;
const ITEM_CACHE_MAX_BYTES = 16 * 1024 * 1024;
const EXACT_DATE_FORMAT = new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Shanghai", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23" });
const SHORT_DATE_FORMAT = new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Shanghai", year: "numeric", month: "short", day: "numeric" });
const SHORT_TIME_FORMAT = new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Shanghai", year: "numeric", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
const FRESHNESS_TIME_STOPS = [[0, 0], [HOUR_MS, .05], [DAY_MS, .13], [7 * DAY_MS, .50], [30 * DAY_MS, 1]];
const FRESHNESS_COLOR_STOPS = [
  [0, 251, 178, 101], [.05, 245, 177, 106], [.1, 237, 175, 112],
  [.13, 232, 173, 115], [.2, 220, 171, 121], [.3, 204, 166, 130],
  [.4, 187, 162, 137], [.5, 173, 158, 143], [.6, 160, 154, 147],
  [.7, 147, 149, 151], [.8, 135, 145, 153], [.9, 123, 141, 155],
  [1, 111, 136, 155]
];
const state = {
  feed: null,
  items: [],
  authors: [],
  tideIds: new Set(),
  cleanMarker: null,
  stream: false,
  platform: "bilibili",
  author: null,
  selectedId: null,
  visible: [],
  loading: false,
  readerRequest: 0,
  itemContents: new Map(),
  itemContentSizes: new Map(),
  itemCacheBytes: 0,
  itemLoads: new Map(),
  itemLoadControllers: new Map(),
  timelineElements: new Map(),
  view: "directory"
};
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const text = (value) => typeof value === "string" ? value : "";
const escapeHTML = (value) => String(value ?? "").replace(/[&<>"']/g, (character) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[character]));

function safeURL(value, base = window.location.href) {
  if (!text(value).trim()) return "";
  try {
    const result = new URL(value, base);
    return ["https:", "http:"].includes(result.protocol) ? result.href : "";
  } catch (_) { return ""; }
}

function parseDate(value) {
  if (value === undefined || value === null || value === "") return null;
  let input = value;
  if (typeof value === "number" || /^\d{10,13}$/.test(String(value))) {
    input = Number(value);
    if (input < 100000000000) input *= 1000;
  } else if (/^\d{4}-\d{2}-\d{2}$/.test(String(value))) {
    input = `${value}T00:00:00+08:00`;
  }
  const result = new Date(input);
  return Number.isNaN(result.getTime()) ? null : result;
}

function discoveryIdentity(collectionId, startedAt) {
  if (typeof collectionId !== "string" || !/^[A-Za-z0-9][A-Za-z0-9_.:-]{0,159}$/.test(collectionId)
      || typeof startedAt !== "string" || !/(?:Z|[+-]\d{2}:\d{2})$/i.test(startedAt)) return null;
  const started = parseDate(startedAt);
  return started ? { collection_id: collectionId, started_at: started.toISOString() } : null;
}

function normalizeCleanMarker(value) {
  if (!value || typeof value !== "object" || Array.isArray(value) || value.version !== 1) return null;
  if (value.collection_id === null && value.started_at === null) return { version: 1, collection_id: null, started_at: null };
  const identity = discoveryIdentity(value.collection_id, value.started_at);
  return identity ? { version: 1, ...identity } : null;
}

function parseCleanMarker(serialized) {
  if (typeof serialized !== "string") return null;
  try { return normalizeCleanMarker(JSON.parse(serialized)); } catch (_) { return null; }
}

function compareDiscoveryBatches(left, right) {
  const leftTime = left?.started_at ? parseDate(left.started_at)?.getTime() : -Infinity;
  const rightTime = right?.started_at ? parseDate(right.started_at)?.getTime() : -Infinity;
  if (leftTime !== rightTime) return leftTime > rightTime ? 1 : -1;
  const leftId = text(left?.collection_id);
  const rightId = text(right?.collection_id);
  return leftId === rightId ? 0 : leftId > rightId ? 1 : -1;
}

function latestCleanMarker(left, right) {
  const a = normalizeCleanMarker(left);
  const b = normalizeCleanMarker(right);
  if (!a) return b;
  if (!b) return a;
  return compareDiscoveryBatches(a, b) >= 0 ? a : b;
}

function createCleanMarker(data) {
  const tide = data?.tide;
  if (!tide || typeof tide !== "object") return null;
  if (tide.collection_id === null && tide.status === "not_collected") return { version: 1, collection_id: null, started_at: null };
  const identity = discoveryIdentity(tide.collection_id, tide.started_at);
  return identity ? { version: 1, ...identity } : null;
}

function validDiscoveryBatch(data) {
  const groups = new Map();
  for (const run of Array.isArray(data?.runs) ? data.runs : []) {
    if (!run || (run.activity && run.activity !== "source_collection")) continue;
    const legacy = String(run.source_id || "").startsWith("legacy:") || String(run.id || "").startsWith("legacy-");
    const purpose = run.purpose ?? (legacy ? "bootstrap" : "discovery");
    if (purpose !== "discovery") continue;
    const start = run.started_at || run.finished_at;
    const parsed = parseDate(start);
    const identity = discoveryIdentity(run.collection_id ?? (parsed ? `collection-${parsed.toISOString().slice(0, 19).replace(/[-:]/g, "")}Z` : ""), start);
    if (!identity) continue;
    const group = groups.get(identity.collection_id) || { ...identity, observed: false };
    if (compareDiscoveryBatches(identity, group) < 0) group.started_at = identity.started_at;
    if (["complete", "partial"].includes(run.status)) group.observed = true;
    groups.set(identity.collection_id, group);
  }
  let latest = null;
  for (const group of groups.values()) {
    if (group.observed && (!latest || compareDiscoveryBatches(group, latest) > 0)) {
      latest = { collection_id: group.collection_id, started_at: group.started_at };
    }
  }
  return latest;
}

function cleanApplies(data, marker) {
  const clean = normalizeCleanMarker(marker);
  if (!clean) return false;
  const discovery = validDiscoveryBatch(data);
  return !discovery || discovery.collection_id === clean.collection_id || compareDiscoveryBatches(discovery, clean) <= 0;
}

function readStoredCleanMarker() {
  try { return parseCleanMarker(window.localStorage.getItem(CLEAN_STORAGE_KEY)); } catch (_) { return null; }
}

function storeCleanMarker(marker) {
  const clean = normalizeCleanMarker(marker);
  if (!clean) return false;
  try {
    window.localStorage.setItem(CLEAN_STORAGE_KEY, JSON.stringify(clean));
    return true;
  } catch (_) { return false; }
}

function renderCleanState(wasCleaned) {
  if (!state.feed) return;
  if (!state.stream && wasCleaned !== cleanApplies(state.feed, state.cleanMarker)) render();
  else updateFooter();
}

function cleanTide() {
  if (!state.feed) return false;
  const marker = createCleanMarker(state.feed);
  if (!marker) return false;
  const wasCleaned = cleanApplies(state.feed, state.cleanMarker);
  state.cleanMarker = latestCleanMarker(latestCleanMarker(state.cleanMarker, readStoredCleanMarker()), marker);
  const persisted = storeCleanMarker(state.cleanMarker);
  renderCleanState(wasCleaned);
  $("#announcement").textContent = persisted ? "Tide moved to Stream." : "Tide moved to Stream for this tab.";
  return true;
}

function handleCleanStorage(event) {
  if (event.key !== CLEAN_STORAGE_KEY && event.key !== null) return;
  const incoming = typeof event.newValue === "string" ? parseCleanMarker(event.newValue) : readStoredCleanMarker();
  if (!incoming) return;
  const wasCleaned = cleanApplies(state.feed, state.cleanMarker);
  state.cleanMarker = latestCleanMarker(state.cleanMarker, incoming);
  if (compareDiscoveryBatches(state.cleanMarker, incoming) > 0) storeCleanMarker(state.cleanMarker);
  renderCleanState(wasCleaned);
}

function formatExactDate(value, includeYear = true) {
  const date = parseDate(value);
  if (!date) return "";
  const parts = EXACT_DATE_FORMAT.formatToParts(date);
  const values = Object.fromEntries(parts.map((part) => [part.type, part.value]));
  return `${includeYear ? `${values.year}-` : ""}${values.month}-${values.day} ${values.hour}:${values.minute}:${values.second}`;
}

function formatDate(value, footer = false) {
  const date = parseDate(value);
  if (!date) return "";
  const dateOnly = /^\d{4}-\d{2}-\d{2}$/.test(String(value));
  if (footer) return formatExactDate(date, false);
  return (dateOnly ? SHORT_DATE_FORMAT : SHORT_TIME_FORMAT).format(date);
}

function latestSourceCheckTime(feed) {
  const recordedRuns = Array.isArray(feed?.runs) ? feed.runs : [];
  const runs = recordedRuns.filter((run) => run?.activity !== "ai_review" && !["failed", "blocked"].includes(run?.status));
  const tide = recordedRuns.length || ["failed", "blocked"].includes(feed?.tide?.status) ? null : feed?.tide;
  return [tide?.finished_at, tide?.started_at, ...runs.map((run) => run?.finished_at)]
    .map((value) => typeof value === "string" || typeof value === "number" ? parseDate(value) : null)
    .reduce((latest, date) => date && (!latest || date > latest) ? date : latest, null);
}

function formatElapsedTime(ageMs) {
  const age = Math.max(0, Number(ageMs) || 0);
  if (age < MINUTE_MS) return "just now";
  if (age >= 30 * DAY_MS) return "more than 1 month";
  const [unit, size] = age < HOUR_MS ? ["minute", MINUTE_MS]
    : age < DAY_MS ? ["hour", HOUR_MS]
    : age < 7 * DAY_MS ? ["day", DAY_MS] : ["week", 7 * DAY_MS];
  const count = Math.floor(age / size);
  return `${count} ${unit}${count === 1 ? "" : "s"} ago`;
}

function freshnessBandPosition(ageMs) {
  const age = Math.max(0, Number(ageMs) || 0);
  for (let i = 1; i < FRESHNESS_TIME_STOPS.length; i++) {
    const previous = FRESHNESS_TIME_STOPS[i - 1];
    const next = FRESHNESS_TIME_STOPS[i];
    if (age <= next[0]) {
      const fraction = (age - previous[0]) / (next[0] - previous[0]);
      return previous[1] + fraction * (next[1] - previous[1]);
    }
  }
  return 1;
}

function freshnessRGB(ageMs) {
  const position = freshnessBandPosition(ageMs);
  for (let i = 1; i < FRESHNESS_COLOR_STOPS.length; i++) {
    const previous = FRESHNESS_COLOR_STOPS[i - 1];
    const next = FRESHNESS_COLOR_STOPS[i];
    if (position <= next[0]) {
      const fraction = (position - previous[0]) / (next[0] - previous[0]);
      return [1, 2, 3].map((channel) => previous[channel] + fraction * (next[channel] - previous[channel]));
    }
  }
  return FRESHNESS_COLOR_STOPS[FRESHNESS_COLOR_STOPS.length - 1].slice(1);
}

function freshnessColor(ageMs) {
  return `rgb(${freshnessRGB(ageMs).join(", ")})`;
}

function updateFooter(nowMs = Date.now()) {
  const status = $("#updated-status");
  const time = $("#updated-time");
  const relative = $("#relative-time");
  const dot = $("#freshness-dot");
  const checkedAt = latestSourceCheckTime(state.feed);
  status.dataset.cleaned = String(cleanApplies(state.feed, state.cleanMarker));
  status.hidden = !checkedAt;
  if (!checkedAt) {
    time.textContent = "";
    time.removeAttribute("datetime");
    relative.textContent = "";
    dot.style.removeProperty("background-color");
    return;
  }
  const age = Math.max(0, nowMs - checkedAt.getTime());
  relative.textContent = formatElapsedTime(age);
  time.textContent = formatDate(checkedAt, true);
  time.dateTime = checkedAt.toISOString();
  dot.style.backgroundColor = freshnessColor(age);
}

function refreshFooterWhileVisible() {
  if (!document.hidden) updateFooter();
}

function sortTime(item) {
  return parseDate(item.published_at || item.first_seen_at)?.getTime() || 0;
}

function timelineTime(item) {
  if (item.published_at) return formatDate(item.published_at);
  const firstSeen = formatDate(item.first_seen_at);
  return firstSeen ? `Added ${firstSeen}` : "";
}

function itemTitle(item) {
  return (item.kind === "answer" && text(item.question?.title)) || text(item.title) || "Untitled";
}

function authorKey(platform, author) {
  return `${platform}:${String(author?.id || author?.name || "")}`;
}

function collectAuthors(feed) {
  const authors = new Map();
  function add(platform, author) {
    if (!["bilibili", "zhihu"].includes(platform) || !author || (!author.id && !author.name)) return;
    const key = authorKey(platform, author);
    if (!authors.has(key)) authors.set(key, { key, platform, id: String(author.id || ""), name: text(author.name) || String(author.id) });
  }
  (Array.isArray(feed.authors) ? feed.authors : []).forEach((author) => add(author.platform, author));
  state.items.forEach((item) => add(item.platform, item.author));
  (Array.isArray(feed.sources) ? feed.sources : []).forEach((source) => add(source.platform, source.author));
  return [...authors.values()].sort((a, b) => a.name.localeCompare(b.name, "zh-CN"));
}

function activeItems() {
  if (state.stream) return state.items;
  return cleanApplies(state.feed, state.cleanMarker) ? [] : state.items.filter((item) => state.tideIds.has(item.id));
}

function renderDirectory(items) {
  const counts = new Map();
  items.forEach((item) => {
    const key = authorKey(item.platform, item.author);
    counts.set(key, (counts.get(key) || 0) + 1);
  });
  if (state.author && !counts.get(state.author)) state.author = null;
  $("#directory-tree").innerHTML = `<ul class="platform-tree">${PLATFORMS.map((platform) => {
    const authors = state.authors.filter((author) => author.platform === platform.id && counts.get(author.key) > 0);
    const selected = state.platform === platform.id && state.author === null;
    return `<li class="platform-branch"><button class="platform-button" type="button" data-platform="${platform.id}" aria-current="${selected}"><span class="platform-letter" aria-hidden="true">${platform.letter}</span><span>${platform.name}</span></button><ul class="author-tree">${authors.map((author) => `<li><button class="author-button" type="button" data-author="${escapeHTML(author.key)}" data-platform="${platform.id}" aria-current="${state.author === author.key}">${escapeHTML(author.name)}<span class="author-count"> (${counts.get(author.key) || 0})</span></button></li>`).join("")}</ul></li>`;
  }).join("")}</ul>`;
}

function renderTimeline() {
  const list = $("#timeline-list");
  const scroll = list.scrollTop;
  state.timelineElements.clear();
  list.setAttribute("aria-busy", String(state.loading && !state.feed));
  if (!state.feed && state.loading) {
    list.innerHTML = '<div class="list-empty">Loading...</div>';
    return;
  }
  if (!state.visible.length) {
    list.innerHTML = '<div class="list-empty">Empty</div>';
    return;
  }
  list.innerHTML = state.visible.map((item) => {
    const date = timelineTime(item);
    const typeLabel = ITEM_TYPE_LABELS[item.kind] || "";
    const typeTag = typeLabel ? `<span class="entry-type">${typeLabel}</span>` : "";
    return `<button class="timeline-entry" type="button" data-item="${escapeHTML(item.id)}" aria-current="${state.selectedId === item.id}"><span class="entry-title">${typeTag}${escapeHTML(itemTitle(item))}</span>${date ? `<time class="entry-time">${escapeHTML(date)}</time>` : ""}</button>`;
  }).join("");
  state.timelineElements = new Map($$("button[data-item]", list).map((button) => [button.dataset.item, button]));
  list.scrollTop = scroll;
}

function sanitizeHTML(input, base) {
  const parsed = new DOMParser().parseFromString(input, "text/html");
  const output = document.createElement("div");
  const allowed = new Set(["P", "DIV", "SPAN", "BR", "HR", "H1", "H2", "H3", "H4", "H5", "H6", "BLOCKQUOTE", "UL", "OL", "LI", "A", "STRONG", "B", "EM", "I", "U", "S", "DEL", "CODE", "PRE", "TABLE", "CAPTION", "THEAD", "TBODY", "TFOOT", "TR", "TH", "TD", "FIGURE", "FIGCAPTION", "IMG", "SUB", "SUP", "DL", "DT", "DD", "DETAILS", "SUMMARY"]);
  const blocked = new Set(["SCRIPT", "STYLE", "IFRAME", "OBJECT", "EMBED", "VIDEO", "AUDIO", "SOURCE", "FORM", "INPUT", "BUTTON", "TEXTAREA", "SELECT", "LINK", "META", "BASE", "SVG", "CANVAS", "NOSCRIPT"]);
  function copy(node, parent) {
    if (node.nodeType === Node.TEXT_NODE) { parent.append(document.createTextNode(node.textContent)); return; }
    if (node.nodeType !== Node.ELEMENT_NODE || blocked.has(node.tagName)) return;
    if (!allowed.has(node.tagName)) { [...node.childNodes].forEach((child) => copy(child, parent)); return; }
    const clean = document.createElement(node.tagName.toLowerCase());
    if (node.tagName === "A") {
      const href = safeURL(node.getAttribute("href"), base);
      if (href) { clean.href = href; clean.target = "_blank"; clean.rel = "noopener noreferrer"; }
    }
    if (node.tagName === "IMG") {
      const value = node.getAttribute("src") || node.getAttribute("data-src") || node.getAttribute("data-original");
      const local = /^(\.\/|assets\/|media\/|data\/)/.test(value || "");
      const src = safeURL(value, local ? window.location.href : base);
      if (!src) return;
      clean.src = src;
      clean.alt = node.getAttribute("alt") || "";
      clean.loading = "lazy";
      clean.referrerPolicy = "no-referrer";
      if ((node.getAttribute("data-tex") || "").trim() || (node.getAttribute("class") || "").includes("math")) clean.className = "formula";
    }
    if (["TH", "TD"].includes(node.tagName)) {
      ["colspan", "rowspan"].forEach((attribute) => {
        const value = node.getAttribute(attribute);
        if (/^\d{1,2}$/.test(value || "")) clean.setAttribute(attribute, value);
      });
    }
    if (node.tagName === "OL" && /^\d{1,5}$/.test(node.getAttribute("start") || "")) clean.setAttribute("start", node.getAttribute("start"));
    [...node.childNodes].forEach((child) => copy(child, clean));
    parent.append(clean);
  }
  [...parsed.body.childNodes].forEach((node) => copy(node, output));
  return output;
}

function officialEmbed(item) {
  if (item.platform !== "bilibili" || !item.video) return "";
  let supplied = null;
  try {
    const candidate = new URL(item.video.embed_url || "https://player.bilibili.com/player.html");
    if (candidate.protocol === "https:" && candidate.hostname === "player.bilibili.com" && candidate.pathname === "/player.html") supplied = candidate;
  } catch (_) { /* Invalid player URLs are not embedded. */ }
  const bvid = String(item.video.bvid || supplied?.searchParams.get("bvid") || "");
  const aid = supplied?.searchParams.get("aid") || "";
  const url = new URL("https://player.bilibili.com/player.html");
  if (/^BV[a-zA-Z0-9]{10}$/.test(bvid)) url.searchParams.set("bvid", bvid);
  else if (/^\d+$/.test(aid)) url.searchParams.set("aid", aid);
  else return "";
  const cid = String(item.video.cid || supplied?.searchParams.get("cid") || "");
  const page = String(item.video.p || supplied?.searchParams.get("p") || "1");
  if (/^\d+$/.test(cid) && Number(cid) > 0) url.searchParams.set("cid", cid);
  if (/^\d+$/.test(page) && Number(page) > 0) url.searchParams.set("p", page);
  url.searchParams.set("autoplay", "0");
  url.searchParams.set("danmaku", "0");
  return url.href;
}

function imageKey(value) {
  try { const url = new URL(value, window.location.href); return `${url.hostname}${url.pathname.split("@")[0]}`; } catch (_) { return value; }
}

function renderImages(item, bodyNode) {
  const seen = new Set($$("img", bodyNode).map((image) => imageKey(image.src)));
  const images = (Array.isArray(item.images) ? item.images : []).filter((image) => {
    const url = safeURL(image.url);
    if (!url || seen.has(imageKey(url)) || (image.source_url && seen.has(imageKey(image.source_url)))) return false;
    seen.add(imageKey(url));
    return true;
  });
  if (!images.length) return "";
  return `<div class="images">${images.map((image) => `<figure><img src="${escapeHTML(safeURL(image.url))}" alt="${escapeHTML(image.alt || "")}" loading="lazy" referrerpolicy="no-referrer">${image.alt ? `<figcaption>${escapeHTML(image.alt)}</figcaption>` : ""}</figure>`).join("")}</div>`;
}

function reviewDivider(label, id) {
  return `<h2 class="review-divider" id="${escapeHTML(id)}"><span>${escapeHTML(label)}</span></h2>`;
}

function commentIndex(threads) {
  const index = new Map();
  const pending = [...threads];
  while (pending.length) {
    const comment = pending.pop();
    if (!comment || typeof comment !== "object" || index.has(String(comment.id))) continue;
    index.set(String(comment.id), comment);
    if (Array.isArray(comment.replies)) for (const reply of comment.replies) pending.push(reply);
  }
  return index;
}

function commentTime(comment) {
  const exact = parseDate(comment.created_at);
  const dateOnly = /^\d{4}-\d{2}-\d{2}$/.test(String(comment.created_at));
  const label = text(comment.created_display) || (exact ? (dateOnly ? formatDate(comment.created_at) : formatExactDate(comment.created_at)) : "");
  return label ? `<time class="comment-date"${exact ? ` datetime="${escapeHTML(dateOnly ? comment.created_at : exact.toISOString())}"` : ""}>${escapeHTML(label)}</time>` : "";
}

function renderCommentImages(comment) {
  const seen = new Set();
  const images = (Array.isArray(comment.images) ? comment.images : []).map((entry) => {
    const url = safeURL(entry?.url);
    if (!url || seen.has(imageKey(url))) return "";
    seen.add(imageKey(url));
    return `<img src="${escapeHTML(url)}" alt="${escapeHTML(text(entry.alt))}" loading="lazy" referrerpolicy="no-referrer">`;
  }).filter(Boolean);
  return images.length ? `<div class="comment-images">${images.join("")}</div>` : "";
}

function renderComment(comment, context, depth = 0, parent = null, ancestors = new Set()) {
  const output = [];
  const active = new Set(ancestors);
  const pending = [{ comment, depth, parent, close: false }];
  while (pending.length) {
    const frame = pending.pop();
    const value = frame.comment;
    if (frame.close) {
      output.push(frame.hasReplies ? "</div></div>" : "</div>");
      active.delete(value);
      continue;
    }
    if (!value || typeof value !== "object" || active.has(value)) continue;
    active.add(value);
    const author = text(value.author?.name);
    const creator = String(value.author?.id || "") === context.creatorId;
    const targetId = value.reply_to_id || value.parent_id;
    const target = targetId ? context.index.get(String(targetId)) : frame.parent;
    const targetName = text(value.reply_to_name) || text(target?.author?.name);
    const replyTo = frame.depth > 0 && targetName ? `<span class="comment-reply-to">Reply to ${escapeHTML(targetName)}</span>` : "";
    const replies = (Array.isArray(value.replies) ? value.replies : []).filter((reply) => reply && typeof reply === "object" && !active.has(reply));
    output.push(`<div class="comment" data-comment-id="${escapeHTML(value.id || "")}"><div class="comment-meta"><span class="comment-author${creator ? " comment-creator" : ""}">${escapeHTML(author)}</span>${commentTime(value)}${replyTo}</div>${text(value.text) ? `<div class="comment-text">${escapeHTML(value.text)}</div>` : ""}${renderCommentImages(value)}`);
    if (replies.length) output.push(`<div class="comment-replies${frame.depth >= 1 ? " comment-replies-flat" : ""}">`);
    pending.push({ comment: value, close: true, hasReplies: replies.length > 0 });
    for (let index = replies.length - 1; index >= 0; index--) pending.push({ comment: replies[index], depth: frame.depth + 1, parent: value, close: false });
  }
  return output.join("");
}

function renderDiscussion(item) {
  const comments = item.comments;
  if (item.platform !== "bilibili" || !["full", "uploader_selected"].includes(comments?.scope)
      || (item.stale_components || []).includes("comments")) return "";
  const threads = Array.isArray(comments.threads) ? comments.threads : [];
  if (!threads.length) return "";
  const context = { creatorId: String(item.author?.id || ""), index: commentIndex(threads) };
  return `<section class="review-section discussion" aria-labelledby="reviews-heading">${reviewDivider("Reviews", "reviews-heading")}<div class="review-content">${threads.map((thread) => renderComment(thread, context)).join("")}</div></section>`;
}

function reviewParagraphs(value) {
  return text(value).split(/\n\s*\n/).map((paragraph) => paragraph.trim()).filter(Boolean)
    .map((paragraph) => `<p>${escapeHTML(paragraph)}</p>`).join("");
}

function renderAIReview(item) {
  const review = item.ai_review;
  const stale = item.stale_components || [];
  const imagesIncomplete = Array.isArray(item.images) && item.images.length > 0 && item.status?.images !== "ready";
  if (review?.status !== "ready" || item.status?.body !== "ready"
      || stale.includes("body") || stale.includes("images") || imagesIncomplete) return "";
  const sections = [["Summary", review.summary], ["Interpretation", review.interpretation], ["Critique", review.critique]]
    .filter(([, value]) => text(value).trim());
  if (!sections.length) return "";
  const references = (Array.isArray(review.references) ? review.references : []).map((reference) => {
    const url = safeURL(reference.url);
    return url ? `<li><a href="${escapeHTML(url)}" target="_blank" rel="noopener noreferrer">${escapeHTML(text(reference.label) || url)}</a></li>` : "";
  }).filter(Boolean);
  return `<section class="review-section ai-review" aria-labelledby="ai-review-heading">${reviewDivider("AI Review", "ai-review-heading")}<div class="review-content">${sections.map(([label, value]) => `<section class="review-block"><h3 class="review-block-title">${label}</h3><div class="review-prose">${reviewParagraphs(value)}</div></section>`).join("")}${references.length ? `<section class="review-block review-references"><h3 class="review-block-title">References</h3><ol>${references.join("")}</ol></section>` : ""}</div></section>`;
}

function publicItemReference(item) {
  const reference = item.content_ref;
  const match = typeof reference?.path === "string" ? /^items\/([0-9a-f]{64})\.json$/.exec(reference.path) : null;
  if (!match || match[0] !== reference.path || reference.sha256 !== match[1] || Object.keys(reference).length !== 2) throw new Error("Invalid public item reference");
  return reference;
}

function sameJSONValue(left, right) {
  if (left === right) return true;
  if (!left || !right || typeof left !== "object" || typeof right !== "object" || Array.isArray(left) !== Array.isArray(right)) return false;
  const keys = Object.keys(left);
  return keys.length === Object.keys(right).length && keys.every((key) => Object.prototype.hasOwnProperty.call(right, key) && sameJSONValue(left[key], right[key]));
}

function validatedPublicItem(metadata, item) {
  if (!item || typeof item !== "object" || Array.isArray(item) || "content_ref" in item) throw new Error("Invalid public item");
  const expected = Object.fromEntries(Object.entries(metadata).filter(([key]) => key !== "content_ref" && !PUBLIC_INDEX_FIELDS.has(key)));
  const actual = Object.fromEntries(Object.entries(item).filter(([key]) => !PUBLIC_CONTENT_FIELDS.has(key) && !PUBLIC_INDEX_FIELDS.has(key)));
  if (!sameJSONValue(expected, actual)) throw new Error("Public item metadata mismatch");
  return {
    ...Object.fromEntries(Object.entries(item).filter(([key]) => !PUBLIC_INDEX_FIELDS.has(key))),
    ...Object.fromEntries(Object.entries(metadata).filter(([key]) => PUBLIC_INDEX_FIELDS.has(key)))
  };
}

function cachedPublicItem(digest) {
  const item = state.itemContents.get(digest);
  if (item !== undefined) {
    state.itemContents.delete(digest);
    state.itemContents.set(digest, item);
  }
  return item;
}

function cachePublicItem(digest, item, bytes) {
  if (state.itemContents.has(digest)) {
    state.itemContents.delete(digest);
    state.itemCacheBytes -= state.itemContentSizes.get(digest) || 0;
    state.itemContentSizes.delete(digest);
  }
  if (bytes > ITEM_CACHE_MAX_BYTES) return;
  while (state.itemContents.size >= ITEM_CACHE_MAX_ITEMS || state.itemCacheBytes + bytes > ITEM_CACHE_MAX_BYTES) {
    const oldest = state.itemContents.keys().next().value;
    state.itemContents.delete(oldest);
    state.itemCacheBytes -= state.itemContentSizes.get(oldest) || 0;
    state.itemContentSizes.delete(oldest);
  }
  state.itemContents.set(digest, item);
  state.itemContentSizes.set(digest, bytes);
  state.itemCacheBytes += bytes;
}

function cancelOtherItemLoads(digest = null) {
  for (const [key, controller] of state.itemLoadControllers) {
    if (key === digest) continue;
    state.itemLoadControllers.delete(key);
    state.itemLoads.delete(key);
    controller.abort();
  }
}

async function loadPublicItem(metadata) {
  const reference = publicItemReference(metadata);
  const cached = cachedPublicItem(reference.sha256);
  if (cached !== undefined) return validatedPublicItem(metadata, cached);
  let pending = state.itemLoads.get(reference.sha256);
  if (!pending) {
    const controller = new AbortController();
    state.itemLoadControllers.set(reference.sha256, controller);
    pending = (async () => {
      const timeout = setTimeout(() => controller.abort(), 15000);
      try {
        const url = new URL(reference.path, new URL("./data/feed.json", window.location.href));
        if (url.origin !== new URL(window.location.href).origin) throw new Error("Invalid public item origin");
        const response = await fetch(url, { cache: "force-cache", signal: controller.signal });
        if (!response.ok) throw new Error(`Public item request failed: ${response.status}`);
        const bytes = await response.arrayBuffer();
        const digest = [...new Uint8Array(await crypto.subtle.digest("SHA-256", bytes))].map((value) => value.toString(16).padStart(2, "0")).join("");
        if (digest !== reference.sha256) throw new Error("Public item checksum mismatch");
        const item = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
        validatedPublicItem(metadata, item);
        if (controller.signal.aborted) throw new Error("Public item request was cancelled");
        cachePublicItem(reference.sha256, item, bytes.byteLength);
        return item;
      } finally { clearTimeout(timeout); }
    })();
    state.itemLoads.set(reference.sha256, pending);
  }
  try { return validatedPublicItem(metadata, await pending); }
  finally {
    if (state.itemLoads.get(reference.sha256) === pending) {
      state.itemLoads.delete(reference.sha256);
      state.itemLoadControllers.delete(reference.sha256);
    }
  }
}

function renderReader() {
  const metadata = state.visible.find((entry) => entry.id === state.selectedId);
  const request = ++state.readerRequest;
  if (!metadata || !("content_ref" in metadata)) { cancelOtherItemLoads(); renderReaderItem(metadata); return Promise.resolve(); }
  try {
    const reference = publicItemReference(metadata);
    cancelOtherItemLoads(reference.sha256);
    const cached = cachedPublicItem(reference.sha256);
    if (cached !== undefined) {
      renderReaderItem(validatedPublicItem(metadata, cached));
      return Promise.resolve();
    }
  } catch (error) {
    cancelOtherItemLoads();
    renderReaderItem(unavailablePublicItem(metadata));
    return Promise.resolve();
  }
  renderReaderItem(metadata, true);
  return loadPublicItem(metadata).then((item) => {
    if (request === state.readerRequest && state.selectedId === metadata.id) renderReaderItem(item);
  }).catch((error) => {
    if (request === state.readerRequest && state.selectedId === metadata.id) renderReaderItem(unavailablePublicItem(metadata));
  });
}

function unavailablePublicItem(metadata) {
  return { ...metadata, status: { ...metadata.status, body: "missing", images: "missing" } };
}

function renderReaderItem(item, pending = false) {
  const content = $("#reader-content");
  content.setAttribute("aria-busy", String(pending));
  if (!item) { content.replaceChildren(); return; }
  const stale = new Set(Array.isArray(item.stale_components) ? item.stale_components : []);
  const bodyReady = item.status?.body === "ready" && !stale.has("body");
  const imagesReady = item.status?.images === "ready" && !stale.has("images");
  const bodyNode = bodyReady && text(item.body?.html).trim() ? sanitizeHTML(item.body.html, safeURL(item.url) || window.location.href) : document.createElement("div");
  if (bodyReady && !bodyNode.childNodes.length && text(item.body?.text).trim()) { bodyNode.className = "plain-content"; bodyNode.textContent = item.body.text; }
  if (!imagesReady) $$("img", bodyNode).forEach((image) => image.remove());
  const hasBody = Boolean(bodyNode.textContent.trim() || bodyNode.querySelector("img"));
  const body = pending ? '<div class="unaccessible">Loading...</div>' : hasBody ? `<div class="prose${bodyNode.className ? ` ${bodyNode.className}` : ""}">${bodyNode.innerHTML}</div>` : item.status?.body === "not_applicable" && !stale.has("body") ? "" : '<div class="unaccessible">Unaccessible</div>';
  const published = formatDate(item.published_at);
  const edited = formatDate(item.edited_at);
  const dates = `${published ? `<time>${escapeHTML(published)}</time>` : ""}${edited ? `<time>Edited ${escapeHTML(edited)}</time>` : ""}`;
  const video = !pending && officialEmbed(item) ? '<div class="video-shell" id="video-shell"><button class="play-button" id="play-button" type="button">Play</button></div>' : "";
  content.innerHTML = `<article class="reader-article"><header class="reader-header"><h1 class="reader-title">${escapeHTML(itemTitle(item))}</h1>${item.author?.name ? `<p class="reader-author">${escapeHTML(item.author.name)}</p>` : ""}${dates ? `<div class="reader-date">${dates}</div>` : ""}</header>${video}${body}${imagesReady ? renderImages(item, bodyNode) : ""}${renderAIReview(item)}${renderDiscussion(item)}</article>`;
  $$("img", content).forEach((image) => image.addEventListener("error", () => {
    const replacement = document.createElement("div");
    replacement.className = "image-unaccessible";
    replacement.textContent = "Unaccessible";
    image.replaceWith(replacement);
  }, { once: true }));
}

function stopHiddenPlayer() {
  const shell = $("#video-shell");
  if (shell?.querySelector("iframe")) shell.innerHTML = '<button class="play-button" id="play-button" type="button">Play</button>';
}

function updateView(view) {
  if (view !== "reader") stopHiddenPlayer();
  state.view = view;
  $("#workspace").dataset.view = view;
}

function render() {
  const items = activeItems();
  renderDirectory(items);
  state.visible = items.filter((item) => item.platform === state.platform && (!state.author || authorKey(item.platform, item.author) === state.author));
  if (!state.visible.some((item) => item.id === state.selectedId)) state.selectedId = state.visible[0]?.id || null;
  if (!state.selectedId && state.view === "reader") updateView("timeline");
  $("#mode-switch").checked = state.stream;
  $("#mode-label").textContent = state.stream ? "Stream" : "Tide";
  renderTimeline();
  renderReader();
  updateFooter();
}

function selectDirectory(platform, author = null) {
  state.platform = platform;
  state.author = author;
  state.selectedId = null;
  updateView("timeline");
  render();
  $("#timeline-list").scrollTop = 0;
  $("#reader-pane").scrollTop = 0;
}

function openItem(id) {
  if (!state.visible.some((item) => item.id === id)) return;
  const previousId = state.selectedId;
  state.selectedId = id;
  state.timelineElements.get(previousId)?.setAttribute("aria-current", "false");
  state.timelineElements.get(id)?.setAttribute("aria-current", "true");
  renderReader();
  updateView("reader");
  $("#reader-pane").scrollTop = 0;
}

function launchPlayer() {
  const item = state.visible.find((entry) => entry.id === state.selectedId);
  const shell = $("#video-shell");
  const url = item ? officialEmbed(item) : "";
  if (!shell || !url) return;
  const iframe = document.createElement("iframe");
  iframe.src = url;
  iframe.title = itemTitle(item);
  iframe.allow = "fullscreen";
  iframe.allowFullscreen = true;
  iframe.referrerPolicy = "strict-origin-when-cross-origin";
  shell.replaceChildren(iframe);
}

async function loadPublishedData() {
  if (state.loading || state.feed) return;
  state.loading = true;
  state.cleanMarker = latestCleanMarker(state.cleanMarker, readStoredCleanMarker());
  if (!state.feed) render();
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 15000);
  try {
    const response = await fetch(new URL("./data/feed.json", window.location.href), { cache: "no-store", signal: controller.signal });
    if (!response.ok) throw new Error(`Published data returned ${response.status}`);
    const feed = await response.json();
    if (!feed || !Array.isArray(feed.items)) throw new Error("Invalid published data");
    if (feed.storage_format !== undefined && feed.storage_format !== PUBLIC_BUNDLE_FORMAT) throw new Error("Unknown public bundle format");
    if (feed.storage_format === PUBLIC_BUNDLE_FORMAT) feed.items.forEach(publicItemReference);
    state.feed = feed;
    state.items = feed.items.filter((item) => item && typeof item.id === "string").sort((a, b) => sortTime(b) - sortTime(a));
    state.tideIds = new Set((Array.isArray(feed.tide?.item_ids) ? feed.tide.item_ids : []).filter((id) => typeof id === "string"));
    state.authors = collectAuthors(feed);
    if (state.author && !state.authors.some((author) => author.key === state.author)) state.author = null;
    render();
  } catch (error) {
    console.error("Unable to load the published data", error);
    $("#announcement").textContent = "The published data could not be loaded.";
    if (!state.feed) {
      $("#timeline-list").innerHTML = '<div class="list-empty">Unaccessible</div>';
      $("#timeline-list").setAttribute("aria-busy", "false");
    }
  } finally {
    clearTimeout(timeout);
    state.loading = false;
    $("#timeline-list").setAttribute("aria-busy", "false");
  }
}

function startReader() {
  $("#directory-tree").addEventListener("click", (event) => {
    const button = event.target.closest("button[data-platform]");
    if (button) selectDirectory(button.dataset.platform, button.dataset.author || null);
  });
  $("#timeline-list").addEventListener("click", (event) => {
    const button = event.target.closest("button[data-item]");
    if (button) openItem(button.dataset.item);
  });
  $("#reader-content").addEventListener("click", (event) => {
    if (event.target.closest("#play-button")) launchPlayer();
  });
  $("#mode-switch").addEventListener("change", (event) => {
    state.stream = event.target.checked;
    render();
    $("#timeline-list").scrollTop = 0;
    $("#reader-pane").scrollTop = 0;
  });
  $("#clean-button")?.addEventListener("dblclick", cleanTide);
  $$('[data-back]').forEach((button) => button.addEventListener("click", () => updateView(button.dataset.back)));
  document.addEventListener("visibilitychange", refreshFooterWhileVisible);
  window.addEventListener("pageshow", refreshFooterWhileVisible);
  window.addEventListener("storage", handleCleanStorage);
  setInterval(refreshFooterWhileVisible, 30 * 1000);
  loadPublishedData();
}

startReader();
