(function (expected) {
  const target = new URL(expected);
  const current = new URL(location.href);
  const dynamicId = (url) => {
    if (url.protocol !== "https:" || url.username || url.password || url.port) return null;
    if (url.hostname === "t.bilibili.com") {
      return url.pathname.match(/^\/(\d+)\/?$/)?.[1];
    }
    if (url.hostname === "www.bilibili.com") {
      return url.pathname.match(/^\/opus\/(\d+)\/?$/)?.[1];
    }
    return null;
  };
  if (!dynamicId(target) || dynamicId(target) !== dynamicId(current)) {
    throw new Error("The open page must match the expected dynamic ID.");
  }
  const content = document.querySelector(".opus-module-content");
  if (!content) throw new Error("The inspected full Opus content selector is absent.");
  const visible = (node) => node.getClientRects().length > 0
    && getComputedStyle(node).visibility !== "hidden"
    && getComputedStyle(node).display !== "none"
    && !node.closest('[aria-hidden="true"], [hidden]');
  const escape = (value) => String(value || "").replace(/&/g, "&amp;")
    .replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const text = content.innerText;
  const imageCandidates = [];
  const seen = new Set();
  for (const node of content.querySelectorAll("img")) {
    const url = node.currentSrc || node.src;
    if (!visible(node) || !/^https:\/\//.test(url) || seen.has(url)) continue;
    seen.add(url);
    imageCandidates.push({url, alt: node.alt || "", source_url: expected});
  }
  return {
    url: expected,
    view_url: location.href,
    observed_at: new Date().toISOString(),
    author_name: document.querySelector(".opus-module-author__name")?.textContent?.trim() || "",
    author_profile_observed: null,
    title: document.querySelector(".opus-module-title__text")?.textContent?.trim() || "",
    time_label: document.querySelector(".opus-module-author__pub__text")?.textContent?.trim() || "",
    body: {format: "html", html: "<p>" + escape(text).replace(/\n/g, "<br>") + "</p>", text},
    body_complete: false,
    omitted: [],
    images: [],
    image_candidates: imageCandidates,
    references: Array.from(content.querySelectorAll("a[href]"))
      .filter((node) => visible(node) && /^https:\/\//.test(node.href))
      .map((node) => ({url: node.href, label: node.textContent || node.href})),
    content_html_length: content.innerHTML.length,
    review_required: ["Verify the full body with image viewers closed.", "Click and record the creator UID profile.", "Select image URLs from the visible enlarged image viewer."]
  };
})
