"use strict";

const T = {
  skipToFeed: "\u8df3\u8f6c\u5230\u66f4\u65b0\u5217\u8868",
  brandSubtitle: "\u5173\u6ce8\u66f4\u65b0\uff0c\u96c6\u4e2d\u9605\u8bfb",
  headerMotto: "\u628a\u6ce8\u610f\u529b\uff0c\u7559\u7ed9\u503c\u5f97\u9605\u8bfb\u7684\u5185\u5bb9",
  loading: "\u6b63\u5728\u8bfb\u53d6",
  reloadData: "\u91cd\u65b0\u8bfb\u53d6\u5df2\u4fdd\u5b58\u7684\u66f4\u65b0",
  howToFollow: "\u5982\u4f55\u8ddf\u8fdb",
  libraryTitle: "\u6211\u7684\u5173\u6ce8",
  libraryDescription: "\u559c\u6b22\u7684\u4f5c\u8005\uff0c\u503c\u5f97\u8ba4\u771f\u8bfb\u3002",
  allUpdates: "\u5168\u90e8\u66f4\u65b0",
  all: "\u5168\u90e8",
  bilibili: "B \u7ad9",
  zhihu: "\u77e5\u4e4e",
  filterHeading: "\u7b5b\u9009\u5185\u5bb9",
  author: "\u4f5c\u8005",
  allAuthors: "\u6240\u6709\u4f5c\u8005",
  contentType: "\u5185\u5bb9\u7c7b\u578b",
  allTypes: "\u6240\u6709\u7c7b\u578b",
  video: "\u89c6\u9891",
  dynamic: "\u52a8\u6001",
  text_post: "\u6587\u5b57\u52a8\u6001",
  image_post: "\u56fe\u6587\u52a8\u6001",
  repost: "\u8f6c\u53d1\u52a8\u6001",
  answer: "\u56de\u7b54",
  article: "\u6587\u7ae0",
  availability: "\u83b7\u53d6\u60c5\u51b5",
  allAvailability: "\u6240\u6709\u8bb0\u5f55",
  bodyReadable: "\u5df2\u6709\u6b63\u6587",
  needsCompletion: "\u4ecd\u6709\u5f85\u8865\u9879",
  allAcquired: "\u5404\u9879\u5df2\u83b7\u53d6",
  resetFilters: "\u91cd\u7f6e\u7b5b\u9009",
  deviceLocalNote: "\u5df2\u8bfb\u6807\u8bb0\u4ec5\u4fdd\u5b58\u5728\u672c\u8bbe\u5907",
  timelineEyebrow: "\u6709\u5e8f\u8ddf\u8fdb\uff0c\u4ece\u5bb9\u9605\u8bfb",
  timelineTitle: "\u66f4\u65b0\u65f6\u95f4\u7ebf",
  filters: "\u7b5b\u9009",
  searchPlaceholder: "\u641c\u7d22\u6807\u9898\u3001\u4f5c\u8005\u6216\u6b63\u6587",
  newestFirst: "\u6700\u65b0\u5728\u524d",
  helpIntro: "\u5728\u8fd9\u4e2a\u9879\u76ee\u7684\u5bf9\u8bdd\u4e2d\uff0c\u8bf7\u52a9\u624b\u68c0\u67e5\u5df2\u914d\u7f6e\u7684\u5173\u6ce8\u6e90\u3002\u8fd9\u91cc\u8d1f\u8d23\u5448\u73b0\u5df2\u4fdd\u5b58\u7684\u7ed3\u679c\u3002",
  followCommand: "\u8ddf\u8fdb",
  completeCommand: "\u8865\u9f50\u8fd9\u6761\uff1a",
  completeCommandExample: "\u8865\u9f50\u8fd9\u6761\uff1a\uff08\u7c98\u8d34\u539f\u6587\u94fe\u63a5\uff09",
  followDescription: "\u68c0\u67e5\u65b0\u53d1\u5e03\u548c\u5df2\u6536\u5f55\u5185\u5bb9\u7684\u53d8\u5316\uff0c\u5e76\u8bb0\u5f55\u5b9e\u9645\u68c0\u67e5\u8303\u56f4\u3002",
  completeDescription: "\u9644\u4e0a\u539f\u6587\u94fe\u63a5\uff0c\u6307\u5b9a\u8981\u8865\u9f50\u6b63\u6587\u3001\u56fe\u7247\u6216\u8bc4\u8bba\u7684\u8bb0\u5f55\u3002",
  refreshExplanation: "\u53f3\u4e0a\u89d2\u5237\u65b0\u4ec5\u91cd\u8bfb\u5df2\u4fdd\u5b58\u6570\u636e\uff0c\u4e0d\u4f1a\u5728\u539f\u7f51\u7ad9\u6267\u884c\u68c0\u67e5\u3002",
  coverageExplanation: "\u201c\u90e8\u5206\u8986\u76d6\u201d\u8868\u793a\u53ea\u6838\u5bf9\u4e86\u90e8\u5206\u5185\u5bb9\uff1b\u672a\u83b7\u53d6\u7684\u90e8\u5206\u4f1a\u660e\u786e\u6807\u4e3a\u5f85\u8865\u9f50\u3002",
  playbackExplanation: "\u89c6\u9891\u4f7f\u7528 B \u7ad9\u5b98\u65b9\u5916\u94fe\u64ad\u653e\u5668\uff0c\u672c\u9875\u4e0d\u4e0b\u8f7d\u89c6\u9891\u3002",
  copy: "\u590d\u5236",
  copied: "\u5df2\u590d\u5236\uff0c\u53ef\u7c98\u8d34\u5230\u9879\u76ee\u5bf9\u8bdd",
  copyFailed: "\u672a\u80fd\u81ea\u52a8\u590d\u5236\uff0c\u8bf7\u624b\u52a8\u590d\u5236\u8fd9\u6761\u6307\u4ee4",
  understood: "\u77e5\u9053\u4e86",
  pending: "\u5f85\u8865\u9f50",
  unknown: "\u672a\u786e\u8ba4",
  metadata: "\u57fa\u672c\u4fe1\u606f",
  body: "\u6b63\u6587",
  images: "\u56fe\u7247",
  comments: "\u8bc4\u8bba",
  ready: "\u5df2\u83b7\u53d6",
  partial: "\u90e8\u5206",
  notApplicable: "\u65e0\u6b64\u9879",
  new: "\u65b0\u6536\u5f55",
  edited: "\u6709\u7f16\u8f91",
  supplement: "\u5df2\u8865\u5145",
  editorialTitle: "\u6574\u7406\u6807\u9898",
  staleNotice: "\u4ee5\u4e0b\u5185\u5bb9\u6cbf\u7528\u6b64\u524d\u83b7\u53d6\u7684\u7248\u672c\uff0c\u5f85\u91cd\u65b0\u6838\u5bf9\uff1a",
  titlePending: "\u6807\u9898\u5f85\u8865\u9f50",
  authorPending: "\u4f5c\u8005\u5f85\u8865\u9f50",
  bodyPending: "\u6b63\u6587\u5f85\u8865\u9f50",
  bodyPendingDescription: "\u8fd9\u6761\u8bb0\u5f55\u5df2\u6536\u5f55\uff0c\u5b8c\u6574\u6b63\u6587\u5c1a\u672a\u83b7\u53d6\u3002\u53ef\u4ee5\u6253\u5f00\u539f\u6587\uff0c\u6216\u8bf7\u52a9\u624b\u7ee7\u7eed\u8865\u9f50\u3002",
  copyCompletion: "\u590d\u5236\u8865\u9f50\u6307\u4ee4",
  partialBodyNotice: "\u5f53\u524d\u6b63\u6587\u4ec5\u90e8\u5206\u83b7\u53d6\uff0c\u4ee5\u4e0b\u4fdd\u7559\u5df2\u53d6\u5f97\u7684\u539f\u59cb\u5185\u5bb9\u3002",
  videoDescription: "\u89c6\u9891\u7b80\u4ecb",
  dynamicBody: "\u52a8\u6001\u6b63\u6587",
  repostBody: "\u8f6c\u53d1\u6b63\u6587",
  answerBody: "\u56de\u7b54\u6b63\u6587",
  articleBody: "\u6587\u7ae0\u6b63\u6587",
  openQuestion: "\u67e5\u770b\u539f\u95ee\u9898",
  openSource: "\u6253\u5f00\u539f\u6587",
  backToFeed: "\u8fd4\u56de\u5217\u8868",
  published: "\u53d1\u5e03",
  editedAt: "\u7f16\u8f91\u4e8e",
  timePending: "\u53d1\u5e03\u65f6\u95f4\u5f85\u8865\u9f50",
  datePending: "\u65f6\u95f4\u5f85\u8865\u9f50",
  loadPlayer: "\u8f7d\u5165 B \u7ad9\u64ad\u653e\u5668",
  remotePlayback: "\u6309\u9700\u8f7d\u5165\uff0c\u76f4\u63a5\u4ece B \u7ad9\u64ad\u653e",
  playerNote: "\u64ad\u653e\u4e0e\u6e05\u6670\u5ea6\u7531 B \u7ad9\u64ad\u653e\u5668\u63d0\u4f9b",
  playerFallback: "\u65e0\u6cd5\u64ad\u653e\uff1f\u6253\u5f00\u539f\u89c6\u9891",
  playerPending: "\u64ad\u653e\u4fe1\u606f\u5f85\u8865\u9f50\uff0c\u53ef\u4ee5\u901a\u8fc7\u539f\u6587\u94fe\u63a5\u67e5\u770b\u3002",
  hasPlayer: "\u5b98\u65b9\u64ad\u653e\u5165\u53e3",
  imageUnavailable: "\u56fe\u7247\u6682\u4e0d\u53ef\u7528",
  imageLabel: "\u539f\u6587\u56fe\u7247",
  references: "\u76f8\u5173\u94fe\u63a5",
  authorDiscussion: "\u4f5c\u8005\u53c2\u4e0e\u7684\u8ba8\u8bba",
  upBadge: "UP\u4e3b",
  authorBadge: "\u4f5c\u8005",
  commentsPending: "\u8bc4\u8bba\u5f85\u8865\u9f50\uff0c\u5c1a\u672a\u8bb0\u5f55\u5df2\u6838\u5bf9\u7684\u8ba8\u8bba\u3002",
  commentsEmpty: "\u5f53\u524d\u5df2\u6838\u5bf9\u8303\u56f4\u5185\uff0c\u672a\u8bb0\u5f55\u76f8\u5173\u8ba8\u8bba\u3002",
  commentTextPending: "\u8bc4\u8bba\u6b63\u6587\u5f85\u8865\u9f50",
  coverageComplete: "\u5df2\u6838\u5bf9\u8303\u56f4\u5b8c\u6574",
  coveragePartial: "\u90e8\u5206\u8986\u76d6",
  coverageNotChecked: "\u5c1a\u672a\u6838\u5bf9",
  coverageBlocked: "\u68c0\u67e5\u53d7\u963b",
  coverageFailed: "\u68c0\u67e5\u672a\u5b8c\u6210",
  coverageTitle: "\u68c0\u67e5\u8303\u56f4",
  coverageDetails: "\u67e5\u770b\u5404\u5173\u6ce8\u6e90",
  coverageNoRun: "\u5c1a\u65e0\u68c0\u67e5\u8bb0\u5f55\uff0c\u4e0d\u4ee3\u8868\u539f\u7ad9\u6ca1\u6709\u66f4\u65b0\u3002",
  coveragePartialCopy: "\u4ee5\u4e0b\u4e3a\u5df2\u6838\u5bf9\u7684\u5185\u5bb9\uff0c\u4ecd\u6709\u8303\u56f4\u672a\u5b8c\u6210\u68c0\u67e5\u3002",
  coverageCompleteCopy: "\u5df2\u5b8c\u6210\u8bb0\u5f55\u8303\u56f4\u7684\u68c0\u67e5\uff1b\u6bcf\u6761\u5185\u5bb9\u7684\u83b7\u53d6\u60c5\u51b5\u5355\u72ec\u6807\u6ce8\u3002",
  unnamedSource: "\u5173\u6ce8\u6e90",
  updatedData: "\u6570\u636e\u66f4\u65b0",
  recorded: "\u5df2\u6536\u5f55",
  records: "\u6761\u8bb0\u5f55",
  matched: "\u6761\u7b26\u5408\u7b5b\u9009",
  timezone: "\u5317\u4eac\u65f6\u95f4 UTC+8",
  provenance: "\u8bb0\u5f55\u4fe1\u606f\u4e0e\u6765\u6e90",
  firstSeen: "\u9996\u6b21\u6536\u5f55",
  collectedAt: "\u6536\u5f55\u4e8e",
  lastChecked: "\u6700\u540e\u6838\u5bf9",
  version: "\u8bb0\u5f55\u7248\u672c",
  recordId: "\u8bb0\u5f55\u7f16\u53f7",
  contentHash: "\u5185\u5bb9\u6821\u9a8c",
  timeZoneLabel: "\u663e\u793a\u65f6\u533a",
  sourceUrlLabel: "\u539f\u6587\u94fe\u63a5",
  emptyTitle: "\u8fd9\u91cc\u7b49\u5f85\u65b0\u7684\u5185\u5bb9",
  emptyDescription: "\u5f53\u524d\u8fd8\u6ca1\u6709\u6536\u5f55\u8bb0\u5f55\u3002\u5728\u9879\u76ee\u5bf9\u8bdd\u4e2d\u8bf4\u201c\u8ddf\u8fdb\u201d\uff0c\u5f00\u59cb\u68c0\u67e5\u5173\u6ce8\u6e90\u3002",
  noMatchTitle: "\u6ca1\u6709\u7b26\u5408\u6761\u4ef6\u7684\u8bb0\u5f55",
  noMatchDescription: "\u6362\u4e2a\u5173\u952e\u8bcd\uff0c\u6216\u6e05\u9664\u7b5b\u9009\u518d\u770b\u770b\u3002",
  readerEmptyTitle: "\u9009\u4e00\u6761\uff0c\u6162\u6162\u8bfb",
  readerEmptyDescription: "\u4ece\u65f6\u95f4\u7ebf\u6253\u5f00\u4e00\u6761\u66f4\u65b0\u3002\u539f\u6587\u3001\u6765\u6e90\u548c\u83b7\u53d6\u8fdb\u5ea6\uff0c\u90fd\u5728\u8fd9\u91cc\u3002",
  loadErrorTitle: "\u6682\u65f6\u65e0\u6cd5\u8bfb\u53d6\u66f4\u65b0",
  loadErrorDescription: "\u6570\u636e\u5c1a\u672a\u53ef\u7528\uff0c\u6216\u8fde\u63a5\u51fa\u73b0\u4e86\u95ee\u9898\u3002\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002",
  retry: "\u91cd\u65b0\u8bfb\u53d6",
  reloaded: "\u5df2\u8bfb\u53d6\u6700\u65b0\u4fdd\u5b58\u7684\u6570\u636e",
  read: "\u672c\u8bbe\u5907\u5df2\u8bfb",
  unread: "\u672c\u8bbe\u5907\u672a\u8bfb",
  previous: "\u4e0a\u4e00\u6761",
  next: "\u4e0b\u4e00\u6761"
};

const ICONS = {
  book: '<svg viewBox="0 0 24 24"><path d="M12 6c-3-2-6-2-9-1v14c3-1 6-1 9 1 3-2 6-2 9-1V5c-3-1-6-1-9 1ZM12 6v14"/><path d="M6 9h3M6 12h3M15 9h3M15 12h3"/></svg>',
  document: '<svg viewBox="0 0 24 24"><path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9l-6-6Z"/><path d="M14 3v6h6M8 13h8M8 17h5"/></svg>',
  search: '<svg viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4 4"/></svg>',
  external: '<svg viewBox="0 0 24 24"><path d="M14 4h6v6M20 4 10 14"/><path d="M10 4H5a1 1 0 0 0-1 1v14a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-5"/></svg>',
  left: '<svg viewBox="0 0 24 24"><path d="m14 6-6 6 6 6"/></svg>',
  right: '<svg viewBox="0 0 24 24"><path d="m10 6 6 6-6 6"/></svg>',
  copy: '<svg viewBox="0 0 24 24"><rect x="8" y="8" width="12" height="13" rx="2"/><path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/></svg>',
  play: '<svg viewBox="0 0 24 24"><path d="M7 4v16l13-8L7 4Z"/></svg>',
  check: '<svg class="read-icon" viewBox="0 0 24 24"><path d="m5 12 4 4L19 6"/></svg>'
};

const STORE = "bizhiproof.reader.v1";
const defaultFilters = { platform: "all", author: "all", type: "all", availability: "all", query: "" };
const state = { feed: null, items: [], filtered: [], selectedId: null, filters: { ...defaultFilters }, read: new Set(), loading: false, loaded: false, searchText: new Map() };
const $ = (selector, parent = document) => parent.querySelector(selector);
const $$ = (selector, parent = document) => [...parent.querySelectorAll(selector)];
const escapeHTML = (value) => String(value ?? "").replace(/[&<>"']/g, (character) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[character]));
const textValue = (value) => typeof value === "string" ? value : "";

function translatePage() {
  $$('[data-i18n]').forEach((node) => { node.textContent = T[node.dataset.i18n] || node.textContent; });
  $$('[data-placeholder-i18n]').forEach((node) => { node.placeholder = T[node.dataset.placeholderI18n] || ""; });
  $$('[data-title-i18n]').forEach((node) => { node.title = T[node.dataset.titleI18n] || ""; node.setAttribute("aria-label", node.title); });
  $("#follow-command").textContent = T.followCommand;
  $("#complete-command").textContent = T.completeCommandExample;
}

function restorePreferences() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORE) || "{}");
    if (saved.filters && typeof saved.filters === "object") state.filters = { ...defaultFilters, ...saved.filters };
    if (Array.isArray(saved.read)) state.read = new Set(saved.read.filter((value) => typeof value === "string"));
  } catch (_) { /* Device-local preferences are optional. */ }
  if (!["all", "bilibili", "zhihu"].includes(state.filters.platform)) state.filters.platform = "all";
  if (!["all", "video", "dynamic", "answer", "article"].includes(state.filters.type)) state.filters.type = "all";
  if (!["all", "readable", "incomplete", "complete"].includes(state.filters.availability)) state.filters.availability = "all";
  state.filters.query = textValue(state.filters.query);
}

function savePreferences() {
  try { localStorage.setItem(STORE, JSON.stringify({ filters: state.filters, read: [...state.read].slice(-2500) })); } catch (_) { /* Reading still works without storage. */ }
}

function parseDate(value) {
  if (value === undefined || value === null || value === "") return null;
  let input = value;
  if (typeof value === "number" || /^\d{10,13}$/.test(String(value))) {
    input = Number(value);
    if (input < 100000000000) input *= 1000;
  }
  const result = new Date(input);
  return Number.isNaN(result.getTime()) ? null : result;
}

function formatDate(value, mode = "full") {
  const date = parseDate(value);
  if (!date) return T.pending;
  const options = mode === "short" ? { month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" }
    : mode === "time" ? { hour: "2-digit", minute: "2-digit" }
    : mode === "group" ? { month: "long", day: "numeric", weekday: "long" }
    : { year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" };
  return new Intl.DateTimeFormat("zh-CN", { timeZone: "Asia/Shanghai", hourCycle: "h23", ...options }).format(date);
}

function eventTime(item) {
  return item.change_kind === "edited" && item.edited_at ? item.edited_at : item.published_at || item.first_seen_at || null;
}

function contentKind(item) {
  return ["dynamic", "text_post", "image_post", "repost"].includes(item.kind) ? "dynamic" : item.kind;
}

function safeURL(value, base = window.location.href) {
  if (typeof value !== "string" || !value.trim()) return "";
  try {
    const url = new URL(value, base);
    return ["https:", "http:"].includes(url.protocol) ? url.href : "";
  } catch (_) { return ""; }
}

function bodyText(item) {
  if (textValue(item.body?.text).trim()) return item.body.text.trim();
  if (textValue(item.body?.html).trim()) {
    const doc = new DOMParser().parseFromString(item.body.html, "text/html");
    doc.querySelectorAll("script,style,iframe,object,embed").forEach((node) => node.remove());
    return (doc.body.textContent || "").replace(/\s+/g, " ").trim();
  }
  return "";
}

function itemTitle(item) {
  return (item.kind === "answer" && textValue(item.question?.title)) || textValue(item.title) || T.titlePending;
}

function authorKey(item) {
  return `${item.platform || "unknown"}|${item.author?.id || item.author?.name || "unknown"}`;
}

function readKey(item) {
  return `${item.id}@${item.content_hash || item.version || item.edited_at || item.published_at || "1"}`;
}

function normalizeStatus(value) {
  const raw = typeof value === "object" && value ? value.status || value.state : value;
  if (["ready", "complete", "available", "success", "ok", "full", "acquired", "downloaded"].includes(raw)) return "ready";
  if (["partial", "truncated", "incomplete"].includes(raw)) return "partial";
  if (["not_applicable", "not_needed", "none"].includes(raw)) return "na";
  return "missing";
}

function fieldStatus(item, field) {
  if (field === "comments" && item.comments?.coverage === "partial") return "partial";
  return normalizeStatus(item.status?.[field]);
}

function isComplete(item) {
  const fields = ["metadata", "body", "images", "comments"];
  if (item.kind === "video") fields.push("video");
  return fields.every((field) => ["ready", "na"].includes(fieldStatus(item, field)));
}

function isReadable(item) {
  return Boolean(textValue(item.body?.html).trim() || textValue(item.body?.text).trim());
}

function officialEmbed(item) {
  if (item.platform !== "bilibili" || !item.video) return "";
  let supplied = null;
  try {
    const candidate = new URL(item.video.embed_url || "https://player.bilibili.com/player.html");
    if (candidate.protocol === "https:" && candidate.hostname === "player.bilibili.com" && candidate.pathname === "/player.html") supplied = candidate;
  } catch (_) { /* Only the official player is permitted. */ }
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
  url.searchParams.set("poster", "1");
  return url.href;
}

function sanitizeHTML(input, base) {
  const source = new DOMParser().parseFromString(input, "text/html");
  const output = document.createElement("div");
  const allowed = new Set(["P", "DIV", "SPAN", "BR", "HR", "H1", "H2", "H3", "H4", "H5", "H6", "BLOCKQUOTE", "UL", "OL", "LI", "A", "STRONG", "B", "EM", "I", "U", "S", "DEL", "CODE", "PRE", "TABLE", "THEAD", "TBODY", "TFOOT", "TR", "TH", "TD", "FIGURE", "FIGCAPTION", "IMG", "SUB", "SUP", "DL", "DT", "DD", "DETAILS", "SUMMARY"]);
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
      const localAsset = /^(\.\/|assets\/|media\/|data\/)/.test(value || "");
      const src = safeURL(value, localAsset ? window.location.href : base);
      if (!src) return;
      clean.src = src;
      clean.alt = node.getAttribute("alt") || T.imageLabel;
      clean.loading = "lazy";
      clean.referrerPolicy = "no-referrer";
      if ((node.getAttribute("class") || "").includes("math")) clean.className = "formula";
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
  [...source.body.childNodes].forEach((node) => copy(node, output));
  return output;
}

function platformLetter(platform) {
  return `<span class="platform-letter ${platform === "bilibili" ? "bili-letter" : "zhihu-letter"}" aria-hidden="true">${platform === "bilibili" ? "B" : "Z"}</span>`;
}

function changeBadge(item) {
  const change = ["new", "edited", "supplement"].includes(item.change_kind) ? `<span class="change-badge ${item.change_kind}">${T[item.change_kind]}</span>` : "";
  const editorial = item.title_basis === "editorial_label" ? `<span class="change-badge editorial">${T.editorialTitle}</span>` : "";
  return change + editorial;
}

function sourceLink(item, label = T.openSource, className = "source-button") {
  const url = safeURL(item.url);
  return url ? `<a class="${className}" href="${escapeHTML(url)}" target="_blank" rel="noopener noreferrer">${escapeHTML(label)}${ICONS.external}</a>` : "";
}

function updateFilterControls() {
  $$('[data-platform]').forEach((button) => {
    const selected = button.dataset.platform === state.filters.platform;
    button.classList.toggle("active", selected);
    button.setAttribute("aria-pressed", String(selected));
  });
  $("#author-filter").value = state.filters.author;
  $("#type-filter").value = state.filters.type;
  $("#availability-filter").value = state.filters.availability;
  if ($("#search-input").value !== state.filters.query) $("#search-input").value = state.filters.query;
}

function renderAuthorOptions() {
  const authors = new Map();
  state.items.forEach((item) => {
    if (state.filters.platform !== "all" && item.platform !== state.filters.platform) return;
    const key = authorKey(item);
    if (!authors.has(key)) authors.set(key, { name: item.author?.name || T.authorPending, count: 0 });
    authors.get(key).count += 1;
  });
  if (state.filters.author !== "all" && !authors.has(state.filters.author)) state.filters.author = "all";
  const options = [...authors.entries()].sort((a, b) => a[1].name.localeCompare(b[1].name, "zh-CN"));
  $("#author-filter").innerHTML = `<option value="all">${T.allAuthors}</option>` + options.map(([key, author]) => `<option value="${escapeHTML(key)}">${escapeHTML(author.name)} (${author.count})</option>`).join("");
}

function applyFilters({ keepSelection = true } = {}) {
  renderAuthorOptions();
  const query = state.filters.query.trim().toLocaleLowerCase();
  state.filtered = state.items.filter((item) => {
    if (state.filters.platform !== "all" && item.platform !== state.filters.platform) return false;
    if (state.filters.author !== "all" && authorKey(item) !== state.filters.author) return false;
    if (state.filters.type !== "all" && contentKind(item) !== state.filters.type) return false;
    if (state.filters.availability === "readable" && !isReadable(item)) return false;
    if (state.filters.availability === "incomplete" && isComplete(item)) return false;
    if (state.filters.availability === "complete" && !isComplete(item)) return false;
    return !query || (state.searchText.get(item.id) || "").includes(query);
  });
  if (!keepSelection || !state.filtered.some((item) => item.id === state.selectedId)) state.selectedId = state.filtered[0]?.id || null;
  updateFilterControls();
  renderList();
  renderReader();
  savePreferences();
}

function renderList() {
  const list = $("#feed-list");
  list.setAttribute("aria-busy", "false");
  const filtered = Object.keys(defaultFilters).some((key) => state.filters[key] !== defaultFilters[key]);
  $("#result-count").textContent = `${state.filtered.length} ${filtered ? T.matched : T.records}`;
  $("#timeline-footer").textContent = `${T.recorded} ${state.items.length} ${T.records} \u00b7 ${T.timezone}`;
  if (!state.filtered.length) {
    const hasItems = state.items.length > 0;
    list.innerHTML = `<div class="empty-state"><div class="empty-symbol">${hasItems ? ICONS.search : ICONS.book}</div><h3>${hasItems ? T.noMatchTitle : T.emptyTitle}</h3><p>${hasItems ? T.noMatchDescription : T.emptyDescription}</p><button type="button" data-action="${hasItems ? "reset" : "help"}">${hasItems ? T.resetFilters : T.howToFollow}</button></div>`;
    return;
  }
  let lastGroup = null;
  list.innerHTML = state.filtered.map((item) => {
    const event = eventTime(item);
    const dateBasis = item.change_kind === "edited" && item.edited_at ? T.editedAt : !item.published_at && item.first_seen_at ? T.collectedAt : "";
    const group = event ? `${dateBasis ? `${dateBasis} ` : ""}${formatDate(event, "group")}` : T.datePending;
    const divider = group !== lastGroup ? `<div class="date-divider">${escapeHTML(group)}</div>` : "";
    lastGroup = group;
    const read = state.read.has(readKey(item));
    const excerpt = bodyText(item);
    const meta = isReadable(item) ? T.bodyReadable : T.bodyPending;
    return `${divider}<button type="button" class="feed-card${item.id === state.selectedId ? " selected" : ""}${read ? " read" : ""}" data-item-id="${escapeHTML(item.id)}" aria-current="${item.id === state.selectedId ? "true" : "false"}"><span class="card-meta">${platformLetter(item.platform)}<span class="card-author">${escapeHTML(item.author?.name || T.authorPending)}</span><span class="card-type">${escapeHTML(T[item.kind] || T.unknown)}</span><time class="card-time">${item.published_at ? escapeHTML(formatDate(event, "time")) : "--:--"}</time></span><h3 class="card-title">${escapeHTML(itemTitle(item))}</h3>${excerpt ? `<p class="card-excerpt">${escapeHTML(excerpt)}</p>` : ""}<span class="card-bottom">${changeBadge(item)}<span class="card-state${isReadable(item) ? " readable" : ""}">${meta}</span>${read ? ICONS.check : `<span class="read-dot" title="${T.unread}"></span>`}</span></button>`;
  }).join("");
}

function runLabel(status) {
  return ({ complete: T.coverageComplete, partial: T.coveragePartial, blocked: T.coverageBlocked, failed: T.coverageFailed })[status] || T.coverageNotChecked;
}

function renderCoverage() {
  const sources = Array.isArray(state.feed?.sources) ? state.feed.sources.filter((source) => source.enabled !== false) : [];
  const runs = Array.isArray(state.feed?.runs) ? [...state.feed.runs].sort((a, b) => (parseDate(b.finished_at || b.started_at)?.getTime() || 0) - (parseDate(a.finished_at || a.started_at)?.getTime() || 0)) : [];
  const bySource = new Map();
  runs.forEach((run) => { if (!bySource.has(run.source_id)) bySource.set(run.source_id, run); });
  const allComplete = sources.length > 0 && sources.every((source) => bySource.get(source.id)?.status === "complete" && bySource.get(source.id)?.coverage?.reached_boundary !== false);
  const scopeStatus = !runs.length ? "unknown" : allComplete ? "complete" : "partial";
  const overallLabel = !runs.length ? T.coverageNotChecked : allComplete ? T.coverageComplete : T.coveragePartial;
  const latest = state.feed?.updated_at;
  $("#sync-status").innerHTML = `<span class="status-dot ${scopeStatus}"></span><span title="${escapeHTML(overallLabel)}">${latest ? `${T.updatedData} ${escapeHTML(formatDate(latest, "short"))}` : T.coverageNotChecked}</span>`;
  const displayedSources = sources.length ? sources : [...bySource.keys()].map((id) => ({ id, label: T.unnamedSource }));
  const details = displayedSources.map((source) => {
    const run = bySource.get(source.id);
    const coverage = run?.coverage || {};
    const sourceName = source.label || T[source.platform] || T.unnamedSource;
    const notes = Array.isArray(coverage.notes) ? coverage.notes.filter((note) => typeof note === "string").join("; ") : textValue(coverage.notes);
    const range = coverage.window_start || coverage.window_end ? `${formatDate(coverage.window_start)} \u2013 ${formatDate(coverage.window_end)}` : "";
    return `<div class="coverage-run"><div class="coverage-source"><strong>${escapeHTML(sourceName)}</strong><span>${escapeHTML(runLabel(run?.status))}</span></div>${run?.finished_at ? `<p>${escapeHTML(formatDate(run.finished_at))}</p>` : ""}${range ? `<p>${escapeHTML(range)}</p>` : ""}${notes ? `<p>${escapeHTML(notes)}</p>` : ""}</div>`;
  }).join("");
  $("#coverage-panel").innerHTML = `<div class="coverage-card"><div class="coverage-title"><span class="status-dot ${scopeStatus}"></span>${T.coverageTitle} \u00b7 ${overallLabel}</div><p class="coverage-copy">${!runs.length ? T.coverageNoRun : allComplete ? T.coverageCompleteCopy : T.coveragePartialCopy}</p>${details ? `<details class="coverage-details"><summary>${T.coverageDetails}</summary>${details}</details>` : ""}</div>`;
}

function renderEmptyReader() {
  $("#reader-content").innerHTML = `<div class="reader-empty"><div class="reader-empty-inner"><div class="reader-empty-art">${ICONS.book}</div><h2>${T.readerEmptyTitle}</h2><p>${T.readerEmptyDescription}</p><div class="eyebrow">LESS NOISE. MORE READING.</div></div></div>`;
  $("#reader-content").style.minHeight = "100%";
}

function statusChip(item, field) {
  const status = fieldStatus(item, field);
  const label = status === "ready" ? T.ready : status === "partial" ? T.partial : status === "na" ? T.notApplicable : T.pending;
  return `<span class="availability-chip ${status === "na" ? "ready" : status}" title="${T[field]}\uff1a${label}">${T[field]}\u00b7${label}</span>`;
}

function renderVideo(item) {
  if (item.kind !== "video" && !item.video) return "";
  const url = officialEmbed(item);
  if (!url) return `<div class="video-block"><div class="video-missing">${T.playerPending}</div></div>`;
  return `<div class="video-block"><div id="video-mount"><button class="video-placeholder" data-action="load-player" type="button"><span class="video-corner">BILIBILI / ORIGINAL PLAYER</span><span class="video-play">${ICONS.play}</span><strong>${T.loadPlayer}</strong><span>${T.remotePlayback}</span></button></div><div class="video-footnote"><span>${T.playerNote}</span>${sourceLink(item, T.playerFallback, "video-source-link")}</div></div>`;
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
  return `<div class="image-grid${images.length === 1 ? " single" : ""}">${images.map((image) => {
    const url = safeURL(image.url);
    const original = safeURL(image.source_url) || url;
    return `<figure class="image-card"><a href="${escapeHTML(original)}" target="_blank" rel="noopener noreferrer"><img src="${escapeHTML(url)}" alt="${escapeHTML(image.alt || T.imageLabel)}" loading="lazy" referrerpolicy="no-referrer"></a>${image.alt ? `<figcaption>${escapeHTML(image.alt)}</figcaption>` : ""}</figure>`;
  }).join("")}</div>`;
}

function isAuthor(comment, item) {
  return comment.author?.is_up === true || Boolean(comment.author?.id && item.author?.id && String(comment.author.id) === String(item.author.id));
}

function containsAuthor(thread, item, depth = 0) {
  return isAuthor(thread, item) || (depth < 5 && Array.isArray(thread.replies) && thread.replies.some((reply) => containsAuthor(reply, item, depth + 1)));
}

function renderComment(comment, item, depth = 0) {
  const author = comment.author?.name || T.authorPending;
  const badge = isAuthor(comment, item) ? `<span class="up-badge">${item.platform === "bilibili" ? T.upBadge : T.authorBadge}</span>` : "";
  const time = comment.created_at ? formatDate(comment.created_at, "short") : "";
  const replies = depth < 5 && Array.isArray(comment.replies) && comment.replies.length ? `<div class="comment-replies">${comment.replies.map((reply) => `<div>${renderComment(reply, item, depth + 1)}</div>`).join("")}</div>` : "";
  return `<div class="comment-author"><span>${escapeHTML(author)}</span>${badge}${time ? `<time>${escapeHTML(time)}</time>` : ""}</div><div class="comment-text">${escapeHTML(comment.text || T.commentTextPending)}</div>${replies}`;
}

function renderComments(item) {
  const comments = item.comments || {};
  const threads = Array.isArray(comments.threads) ? comments.threads : [];
  const authorThreads = threads.filter((thread) => containsAuthor(thread, item));
  const coverage = comments.coverage || "not_checked";
  const label = coverage === "complete" ? T.coverageComplete : coverage === "partial" ? T.coveragePartial : T.coverageNotChecked;
  const heading = authorThreads.length ? T.authorDiscussion : T.comments;
  const ordered = [...authorThreads, ...threads.filter((thread) => !containsAuthor(thread, item))];
  const content = ordered.length ? `<div class="thread-list">${ordered.map((thread) => `<div class="comment-thread${containsAuthor(thread, item) ? " up-thread" : ""}">${renderComment(thread, item)}</div>`).join("")}</div>` : `<p class="comment-empty">${coverage === "complete" ? T.commentsEmpty : T.commentsPending}</p>`;
  return `<section class="reader-section"><div class="comments-heading"><h2 class="section-label">${heading}</h2><span class="coverage-badge${coverage === "complete" ? " complete" : ""}">${label}</span></div>${content}</section>`;
}

function renderReferences(item) {
  const references = (Array.isArray(item.references) ? item.references : []).filter((reference) => safeURL(reference.url));
  if (!references.length) return "";
  return `<section class="reader-section"><h2 class="section-label">${T.references}</h2><div class="references-list">${references.map((reference) => `<a class="reference-link" href="${escapeHTML(safeURL(reference.url))}" target="_blank" rel="noopener noreferrer">${ICONS.external}<span>${escapeHTML(reference.label || reference.url)}</span></a>`).join("")}</div></section>`;
}

function renderProvenance(item) {
  const rows = [
    [T.published, formatDate(item.published_at)],
    [T.editedAt, formatDate(item.edited_at)],
    [T.firstSeen, formatDate(item.first_seen_at)],
    [T.lastChecked, formatDate(item.last_checked_at)],
    [T.version, item.version === undefined || item.version === null ? T.pending : String(item.version)],
    [T.recordId, item.id || T.pending],
    [T.timeZoneLabel, T.timezone]
  ];
  return `<details class="record-details"><summary>${T.provenance}</summary><dl class="metadata-grid">${rows.map(([label, value]) => `<dt>${label}</dt><dd>${escapeHTML(value)}</dd>`).join("")}${item.content_hash ? `<dt>${T.contentHash}</dt><dd><code>${escapeHTML(item.content_hash)}</code></dd>` : ""}${safeURL(item.url) ? `<dt>${T.sourceUrlLabel}</dt><dd><a href="${escapeHTML(safeURL(item.url))}" target="_blank" rel="noopener noreferrer">${escapeHTML(item.url)}</a></dd>` : ""}</dl></details>`;
}

function renderReader() {
  const item = state.filtered.find((entry) => entry.id === state.selectedId);
  if (!item) { renderEmptyReader(); return; }
  const index = state.filtered.indexOf(item);
  const authorName = item.author?.name || T.authorPending;
  const authorURL = safeURL(item.author?.url);
  const initial = Array.from(authorName)[0] || "?";
  const bodyNode = textValue(item.body?.html).trim() ? sanitizeHTML(item.body.html, safeURL(item.url) || window.location.href) : document.createElement("div");
  if (!bodyNode.childNodes.length && textValue(item.body?.text).trim()) { bodyNode.className = "plain-content"; bodyNode.textContent = item.body.text; }
  const hasBody = Boolean(bodyNode.textContent.trim() || bodyNode.querySelector("img"));
  const bodyLabel = item.kind === "repost" ? T.repostBody : ({ video: T.videoDescription, dynamic: T.dynamicBody, answer: T.answerBody, article: T.articleBody })[contentKind(item)] || T.body;
  const questionURL = safeURL(item.question?.url);
  const bodyHTML = hasBody ? `${fieldStatus(item, "body") === "partial" ? `<p class="partial-notice">${T.partialBodyNotice}</p>` : ""}<div class="prose${bodyNode.className ? ` ${bodyNode.className}` : ""}">${bodyNode.innerHTML}</div>` : `<div class="body-pending"><div class="pending-icon">${ICONS.document}</div><h3>${T.bodyPending}</h3><p>${T.bodyPendingDescription}</p>${safeURL(item.url) ? `<button class="copy-completion" type="button" data-action="copy-completion">${ICONS.copy}${T.copyCompletion}</button>` : ""}</div>`;
  $("#reader-content").style.minHeight = "";
  $("#reader-content").innerHTML = `<div class="reader-toolbar"><div class="reader-toolbar-left"><button class="reader-back" type="button" data-action="back">${ICONS.left}${T.backToFeed}</button><span class="reader-toolbar-platform">${escapeHTML(T[item.platform] || T.unknown)} / ${escapeHTML(T[item.kind] || T.unknown)}</span></div><div class="reader-toolbar-right"><span class="reader-position">${index + 1} / ${state.filtered.length}</span><div class="reader-pagination"><button class="icon-button" type="button" data-action="previous" title="${T.previous}" aria-label="${T.previous}"${index === 0 ? " disabled" : ""}>${ICONS.left}</button><button class="icon-button" type="button" data-action="next" title="${T.next}" aria-label="${T.next}"${index === state.filtered.length - 1 ? " disabled" : ""}>${ICONS.right}</button></div>${sourceLink(item)}</div></div><article class="reader-article"><div class="reader-kicker"><span class="platform-badge ${item.platform === "bilibili" ? "bilibili" : ""}">${escapeHTML(T[item.platform] || T.unknown)}</span><span class="kind-badge">${escapeHTML(T[item.kind] || T.unknown)}</span>${changeBadge(item)}</div><h1 class="reader-title">${escapeHTML(itemTitle(item))}</h1>${item.kind === "answer" && questionURL ? `<a class="question-link" href="${escapeHTML(questionURL)}" target="_blank" rel="noopener noreferrer">${T.openQuestion}${ICONS.external}</a>` : ""}<div class="reader-author-row"><div class="author-avatar" aria-hidden="true">${escapeHTML(initial)}</div><div><div class="author-name">${authorURL ? `<a href="${escapeHTML(authorURL)}" target="_blank" rel="noopener noreferrer">${escapeHTML(authorName)}</a>` : escapeHTML(authorName)}</div><div class="author-date">${item.published_at ? `${T.published}\u4e8e <time>${escapeHTML(formatDate(item.published_at))}</time>` : T.timePending}</div></div><div class="reader-version">${item.version !== undefined && item.version !== null ? `v${escapeHTML(item.version)}` : ""}${item.edited_at ? `<br>${T.editedAt} ${escapeHTML(formatDate(item.edited_at, "short"))}` : ""}</div></div><div class="availability-row">${["metadata", "body", "images", "comments"].map((field) => statusChip(item, field)).join("")}</div>${renderVideo(item)}<section class="reader-section"><h2 class="section-label">${bodyLabel}</h2>${bodyHTML}${renderImages(item, bodyNode)}</section>${renderReferences(item)}${renderComments(item)}${renderProvenance(item)}<div class="reader-endmark" aria-hidden="true"><span></span></div></article>`;
  const staleComponents = (Array.isArray(item.stale_components) ? item.stale_components : []).filter((field) => ["metadata", "body", "images", "comments", "video"].includes(field));
  if (staleComponents.length) {
    const notice = document.createElement("p");
    notice.className = "partial-notice";
    notice.textContent = T.staleNotice + staleComponents.map((field) => T[field]).join("\u3001");
    $(".availability-row", $("#reader-content")).insertAdjacentElement("afterend", notice);
  }
  $$("img", $("#reader-content")).forEach((image) => {
    image.addEventListener("error", () => {
      const notice = document.createElement("span");
      notice.className = "image-error";
      notice.textContent = `${T.imageUnavailable}${image.alt && image.alt !== T.imageLabel ? ` \u00b7 ${image.alt}` : ""}`;
      image.replaceWith(notice);
    }, { once: true });
  });
}

function openItem(id, { markRead = true, updateHash = true, showMobile = true } = {}) {
  const item = state.filtered.find((entry) => entry.id === id);
  if (!item) return;
  state.selectedId = id;
  if (markRead) { state.read.add(readKey(item)); savePreferences(); }
  renderList();
  renderReader();
  $("#reader-pane").scrollTop = 0;
  if (showMobile) document.body.classList.add("is-reading");
  if (updateHash) history.replaceState(null, "", `${window.location.pathname}${window.location.search}#item=${encodeURIComponent(id)}`);
}

function closeReader() {
  document.body.classList.remove("is-reading");
  history.replaceState(null, "", `${window.location.pathname}${window.location.search}`);
  const selected = $$(".feed-card").find((card) => card.dataset.itemId === state.selectedId);
  selected?.focus({ preventScroll: true });
}

function setFiltersOpen(open) {
  document.body.classList.toggle("filters-open", open);
  $("#filter-button").setAttribute("aria-expanded", String(open));
  if (open) $("#close-filters").focus();
}

function resetFilters() {
  state.filters = { ...defaultFilters };
  applyFilters({ keepSelection: false });
}

let toastTimer;
function toast(message) {
  $("#toast").textContent = message;
  $("#toast").classList.add("visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $("#toast").classList.remove("visible"), 3200);
}

async function copyText(text) {
  try { await navigator.clipboard.writeText(text); toast(T.copied); } catch (_) { toast(T.copyFailed); }
}

function showHelp() {
  const dialog = $("#help-dialog");
  if (!dialog.open) dialog.showModal();
}

function renderLoading() {
  $("#feed-list").setAttribute("aria-busy", "true");
  $("#feed-list").innerHTML = Array.from({ length: 5 }, () => '<div class="skeleton-card" aria-hidden="true"><div class="skeleton-line short"></div><div class="skeleton-line"></div><div class="skeleton-line medium"></div><div class="skeleton-line tiny"></div></div>').join("");
  renderEmptyReader();
}

async function loadFeed() {
  if (state.loading) return;
  const wasLoaded = state.loaded;
  state.loading = true;
  $("#refresh-button").classList.add("busy");
  $("#refresh-button").disabled = true;
  if (!wasLoaded) renderLoading();
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 15000);
  try {
    const response = await fetch(new URL("./data/feed.json", window.location.href), { cache: "no-store", signal: controller.signal });
    if (!response.ok) throw new Error(`Feed request returned ${response.status}`);
    const feed = await response.json();
    if (!feed || !Array.isArray(feed.items)) throw new Error("Invalid feed structure");
    state.feed = feed;
    state.items = feed.items.filter((item) => item && typeof item.id === "string").sort((a, b) => (parseDate(eventTime(b))?.getTime() || 0) - (parseDate(eventTime(a))?.getTime() || 0));
    state.searchText = new Map(state.items.map((item) => [item.id, [itemTitle(item), item.title, item.author?.name, item.question?.title, bodyText(item)].filter(Boolean).join(" ").toLocaleLowerCase()]));
    state.loaded = true;
    $$('[data-count]').forEach((node) => { node.textContent = String(node.dataset.count === "all" ? state.items.length : state.items.filter((item) => item.platform === node.dataset.count).length); });
    renderCoverage();
    let hashId = "";
    try { hashId = window.location.hash.startsWith("#item=") ? decodeURIComponent(window.location.hash.slice(6)) : ""; } catch (_) { /* An invalid deep link must not hide a valid feed. */ }
    if (hashId && state.items.some((item) => item.id === hashId)) state.selectedId = hashId;
    applyFilters();
    if (hashId && state.filtered.some((item) => item.id === hashId)) openItem(hashId, { markRead: false, updateHash: false });
    if (wasLoaded) toast(T.reloaded);
  } catch (error) {
    console.error("Unable to load feed", error);
    if (wasLoaded) { toast(T.loadErrorTitle); return; }
    $("#feed-list").setAttribute("aria-busy", "false");
    $("#feed-list").innerHTML = `<div class="empty-state"><div class="empty-symbol">${ICONS.document}</div><h3>${T.loadErrorTitle}</h3><p>${T.loadErrorDescription}</p><button type="button" data-action="retry">${T.retry}</button></div>`;
    $("#result-count").textContent = T.unknown;
    $("#sync-status").innerHTML = `<span class="status-dot failed"></span><span>${T.loadErrorTitle}</span>`;
    $("#timeline-footer").textContent = T.timezone;
    $("#coverage-panel").innerHTML = `<div class="coverage-card"><div class="coverage-title">${T.coverageNotChecked}</div><p class="coverage-copy">${T.coverageNoRun}</p></div>`;
  } finally {
    clearTimeout(timeout);
    state.loading = false;
    $("#refresh-button").classList.remove("busy");
    $("#refresh-button").disabled = false;
  }
}

function handleReaderAction(action) {
  const item = state.filtered.find((entry) => entry.id === state.selectedId);
  if (action === "back") { closeReader(); return; }
  if (!item) return;
  const index = state.filtered.indexOf(item);
  if (action === "previous" && index > 0) openItem(state.filtered[index - 1].id);
  if (action === "next" && index < state.filtered.length - 1) openItem(state.filtered[index + 1].id);
  if (action === "copy-completion") copyText(`${T.completeCommand}${item.url}`);
  if (action === "load-player") {
    const url = officialEmbed(item);
    const mount = $("#video-mount");
    if (!url || !mount) return;
    const container = document.createElement("div");
    container.className = "video-container";
    const iframe = document.createElement("iframe");
    iframe.src = url;
    iframe.title = `${itemTitle(item)} - Bilibili`;
    iframe.allow = "fullscreen";
    iframe.allowFullscreen = true;
    iframe.referrerPolicy = "strict-origin-when-cross-origin";
    container.append(iframe);
    mount.replaceChildren(container);
  }
}

function bindEvents() {
  $$('[data-platform]').forEach((button) => button.addEventListener("click", () => {
    state.filters.platform = button.dataset.platform;
    state.filters.author = "all";
    applyFilters({ keepSelection: false });
  }));
  [["#author-filter", "author"], ["#type-filter", "type"], ["#availability-filter", "availability"]].forEach(([selector, key]) => $(selector).addEventListener("change", (event) => { state.filters[key] = event.target.value; applyFilters({ keepSelection: false }); }));
  let searchTimer;
  $("#search-input").addEventListener("input", (event) => {
    clearTimeout(searchTimer);
    const query = event.target.value;
    searchTimer = setTimeout(() => { state.filters.query = query; applyFilters({ keepSelection: false }); }, 140);
  });
  $("#reset-filters").addEventListener("click", resetFilters);
  $("#refresh-button").addEventListener("click", loadFeed);
  $("#filter-button").addEventListener("click", () => setFiltersOpen(!document.body.classList.contains("filters-open")));
  $("#filter-scrim").addEventListener("click", () => setFiltersOpen(false));
  $("#close-filters").addEventListener("click", () => setFiltersOpen(false));
  $("#help-button").addEventListener("click", showHelp);
  $("#close-help").addEventListener("click", () => $("#help-dialog").close());
  $("#help-done").addEventListener("click", () => $("#help-dialog").close());
  $("#help-dialog").addEventListener("click", (event) => { if (event.target === $("#help-dialog")) { const box = event.target.getBoundingClientRect(); if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) event.target.close(); } });
  $$('[data-copy-command]').forEach((button) => button.addEventListener("click", () => copyText(button.dataset.copyCommand === "follow" ? T.followCommand : T.completeCommandExample)));
  $("#feed-list").addEventListener("click", (event) => {
    const card = event.target.closest("[data-item-id]");
    if (card) { openItem(card.dataset.itemId); return; }
    const action = event.target.closest("[data-action]")?.dataset.action;
    if (action === "reset") resetFilters();
    if (action === "retry") loadFeed();
    if (action === "help") showHelp();
  });
  $("#reader-content").addEventListener("click", (event) => { const button = event.target.closest("[data-action]"); if (button && !button.disabled) handleReaderAction(button.dataset.action); });
  document.addEventListener("keydown", (event) => {
    const typing = ["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName) || document.activeElement?.isContentEditable;
    if (event.key === "/" && !typing && !$("#help-dialog").open) { event.preventDefault(); if (window.innerWidth <= 760) closeReader(); $("#search-input").focus(); }
    if (event.key === "Escape" && !$("#help-dialog").open) { if (document.body.classList.contains("filters-open")) setFiltersOpen(false); else if (window.innerWidth <= 760) closeReader(); }
  });
  window.addEventListener("hashchange", () => {
    if (!window.location.hash.startsWith("#item=")) { closeReader(); return; }
    try { openItem(decodeURIComponent(window.location.hash.slice(6)), { updateHash: false }); } catch (_) { /* Ignore malformed optional deep links. */ }
  });
}

translatePage();
restorePreferences();
bindEvents();
loadFeed();
