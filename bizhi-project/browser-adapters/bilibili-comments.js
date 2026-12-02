(function collectBilibiliComments(options) {
  const expected = new URL(options.url);
  const current = new URL(location.href);
  const identity = (url) => {
    if (url.protocol !== 'https:' || url.username || url.password || url.port) return null;
    if (url.hostname === 'www.bilibili.com') {
      const video = url.pathname.match(/^\/video\/(BV[0-9A-Za-z]{10})\/?$/)?.[1];
      if (video) return 'video:' + video;
      const dynamic = url.pathname.match(/^\/opus\/(\d+)\/?$/)?.[1];
      if (dynamic) return 'dynamic:' + dynamic;
    }
    if (url.hostname === 't.bilibili.com') {
      const dynamic = url.pathname.match(/^\/(\d+)\/?$/)?.[1];
      if (dynamic) return 'dynamic:' + dynamic;
    }
    return null;
  };
  if (!identity(expected)
      || identity(expected) !== identity(current)) {
    throw new Error('The rendered page does not match the requested item.');
  }
  const legacyIndices = Object.prototype.hasOwnProperty.call(options, 'expanded_root_indices');
  const previewPhase = !legacyIndices && ['initial', 'expanded'].includes(options.preview_phase)
    ? options.preview_phase : 'unknown';
  const host = document.querySelector('bili-comments');
  const root = host?.shadowRoot;
  if (!root) return {url: options.url, error: 'The comment component has not loaded.'};
  const readText = (node) => {
    if (!node) return '';
    if (node.nodeType === Node.TEXT_NODE) return node.textContent;
    if (node.nodeType !== Node.ELEMENT_NODE) return '';
    if (node.tagName === 'IMG') return node.getAttribute('alt') || '';
    if (node.tagName === 'BR') return '\n';
    return [...node.childNodes].map(readText).join('');
  };
  const visible = (node) => !!node && node.getClientRects().length > 0
    && getComputedStyle(node).display !== 'none'
    && getComputedStyle(node).visibility !== 'hidden';
  const omittedMedia = [];
  function comment(element, isPreview) {
    const shadow = element?.shadowRoot;
    const info = shadow?.querySelector('bili-comment-user-info')?.shadowRoot;
    const link = info?.querySelector('#user-name a');
    const uid = info?.querySelector('#user-name')?.getAttribute('data-user-profile-id')
      || link?.href.match(/space\.bilibili\.com\/(\d+)/)?.[1] || '';
    const content = shadow?.querySelector('bili-rich-text')?.shadowRoot?.querySelector('#contents');
    const actions = shadow?.querySelector('bili-comment-action-buttons-renderer')?.shadowRoot;
    const pubdate = actions?.querySelector('#pubdate');
    const replyTarget = /^\u56de\u590d\s*@/.test(content?.textContent || '')
      ? [...content.querySelectorAll('a[href]')]
        .find((a) => /space\.bilibili\.com\/\d+/.test(a.href)) : null;
    const picturesHost = shadow?.querySelector('bili-comment-pictures-renderer');
    const pictures = [...(picturesHost?.shadowRoot?.querySelectorAll('#content img') || [])];
    const inlinePictures = [...(content?.querySelectorAll('img') || [])]
      .filter((img) => !/^\[.+\]$/.test(img.getAttribute('alt') || '')
        && !/\/bfs\/emote\//.test(img.getAttribute('src') || ''));
    if (picturesHost && visible(picturesHost) && !pictures.length) {
      omittedMedia.push({author_id: uid, reason: 'Visible picture container has not loaded image nodes.'});
    }
    const images = [];
    for (const img of [...pictures, ...inlinePictures]) {
      const source = img.currentSrc || img.getAttribute('src');
      try {
        const url = new URL(source || '', location.href);
        if (!source || !/^https?:$/.test(url.protocol)) throw new Error('Unresolved media URL');
        images.push({url: url.href, alt: img.getAttribute('alt') || 'Comment attachment', source_url: options.url});
      } catch {
        omittedMedia.push({author_id: uid, reason: 'Image node has no usable HTTP(S) source URL.'});
      }
    }
    for (const media of [
      ...(content?.querySelectorAll('video, audio') || []),
      ...(shadow?.querySelectorAll('video, audio') || [])
    ]) {
      if (visible(media)) omittedMedia.push({author_id: uid, reason: 'Visible audio/video attachment requires separate capture.'});
    }
    return {
      platform_comment_id: element?.getAttribute('data-rpid') || null,
      author: {id: uid, name: link?.innerText?.trim() || ''},
      text: readText(content).trim(),
      images,
      created_at: null,
      created_display: pubdate?.innerText?.trim() || '',
      is_default_preview: !!isPreview,
      reply_to_name: replyTarget?.textContent?.trim().replace(/^@/, '').replace(/[:\uff1a]\s*$/, '') || '',
      reply_to_author_id: replyTarget?.href.match(/space\.bilibili\.com\/(\d+)/)?.[1] || '',
      likes_display: actions?.querySelector('#like #count')?.innerText?.trim() || '',
      replies: []
    };
  }
  const threads = [];
  const pending = [];
  const elements = [...root.querySelectorAll('bili-comment-thread-renderer')];
  for (const [index, element] of elements.entries()) {
    const shadow = element.shadowRoot;
    const top = comment(shadow?.querySelector('bili-comment-renderer'), false);
    const repliesRoot = shadow?.querySelector('bili-comment-replies-renderer')?.shadowRoot;
    const more = repliesRoot?.querySelector('#view-more');
    const moreText = visible(more) ? more.innerText.trim() : '';
    top.replies = [...(repliesRoot?.querySelectorAll('bili-comment-reply-renderer') || [])]
      .map((reply) => comment(reply, previewPhase === 'initial'));
    threads.push(top);
    if (moreText) pending.push({root_index:index, text:moreText});
  }
  const header = root.querySelector('bili-comments-header-renderer')?.shadowRoot;
  const countText = header?.querySelector('#count')?.innerText?.trim() || '';
  const total = /^\d+$/.test(countText) ? Number(countText) : null;
  const end = root.querySelector('#end');
  const endText = visible(end) ? end.innerText.trim() : '';
  const terminal = /\u6ca1\u6709\u66f4\u591a\u8bc4\u8bba/.test(endText);
  const authorLink = document.querySelector('a.up-name');
  return {
    adapter_version: 'bilibili-comments-dom-v3',
    item_id: options.item_id,
    url: options.url,
    observed_at: new Date().toISOString(),
    observed_author_id: authorLink?.href.match(/space\.bilibili\.com\/(\d+)/)?.[1] || null,
    threads,
    acquisition: {
      root_scan_complete: terminal,
      replies_complete: terminal && !pending.length
        && previewPhase === 'initial',
      total_count: total,
      root_count: null,
      omitted_media: omittedMedia,
      continuation: pending.map((x) => 'root ' + x.root_index + ': ' + x.text).join('; '),
      notes: 'Rendered DOM snapshot. Comment times retain displayed precision. '
        + (terminal ? 'The root-list terminal marker is visible. ' : 'The root-list terminal marker is not visible. ')
        + 'Expanded reply pages require separate traversal evidence.'
    },
    diagnostics: {
      preview_phase: previewPhase,
      warnings: legacyIndices ? ['Legacy root indices are ignored; capture an explicit initial preview before expansion.'] : [],
      loaded_root_count: threads.length,
      loaded_comment_count: threads.reduce((n, x) => n + 1 + x.replies.length, 0),
      pending_expansions: pending,
      end_text: endText,
      total_display: countText,
      paused: [...document.querySelectorAll('video')].every((video) => video.paused || video.ended)
    }
  };
})
