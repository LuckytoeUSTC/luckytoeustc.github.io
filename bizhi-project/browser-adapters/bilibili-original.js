(function collectBilibiliOriginal(expectedUrl) {
  const expected = String(expectedUrl || '').match(/BV[0-9A-Za-z]{10}/)?.[0];
  const observed = location.pathname.match(/BV[0-9A-Za-z]{10}/)?.[0];
  const heading = document.querySelector('#viewbox_report h1');
  if (!expected || expected !== observed || !heading) {
    return { url: expectedUrl, error: 'Expected video page is not rendered' };
  }

  const authorLink = document.querySelector('a.up-name');
  const authorId = authorLink?.href.match(/space\.bilibili\.com\/(\d+)/)?.[1] || '';
  const description = document.querySelector('#v_desc');
  const body = description?.querySelector('.desc-info-text');
  const info = document.querySelector('#viewbox_report')?.innerText || '';
  const root = document.querySelector('bili-comments')?.shadowRoot;

  function readComment(element) {
    const shadow = element?.shadowRoot;
    const user = shadow?.querySelector('bili-comment-user-info')?.shadowRoot;
    const link = user?.querySelector('#user-name a');
    const uid = user?.querySelector('#user-name')?.getAttribute('data-user-profile-id')
      || link?.href.match(/space\.bilibili\.com\/(\d+)/)?.[1] || '';
    const content = shadow?.querySelector('bili-rich-text')?.shadowRoot?.querySelector('#contents');
    const text = content?.innerText || '';
    const date = shadow?.querySelector('bili-comment-action-buttons-renderer')
      ?.shadowRoot?.querySelector('#pubdate');
    return {
      author: { id: uid, name: link?.innerText || '', is_up: !!authorId && uid === authorId },
      text: uid === authorId ? text : Array.from(text).slice(0, 40).join('') + (Array.from(text).length > 40 ? '...' : ''),
      context_excerpt: uid !== authorId,
      displayed_time: date?.innerText || '',
      platform_comment_id: element?.getAttribute('data-rpid') || null
    };
  }

  const creatorThreads = [];
  for (const thread of root?.querySelectorAll('bili-comment-thread-renderer') || []) {
    const shadow = thread.shadowRoot;
    const parent = readComment(shadow?.querySelector('bili-comment-renderer'));
    const replyRoot = shadow?.querySelector('bili-comment-replies-renderer')?.shadowRoot;
    const replies = Array.from(replyRoot?.querySelectorAll('bili-comment-reply-renderer') || [])
      .map(readComment).filter(reply => reply.author.is_up);
    if (parent.author.is_up || replies.length) {
      creatorThreads.push({
        parent, replies,
        expansion_text: replyRoot?.querySelector('#view-more')?.innerText || ''
      });
    }
  }

  return {
    url: 'https://www.bilibili.com/video/' + observed + '/',
    observed_at: new Date().toISOString(),
    title: heading.innerText,
    author: {
      id: authorId,
      name: authorLink?.innerText || '',
      url: authorId ? 'https://space.bilibili.com/' + authorId : ''
    },
    published_display: info.match(/\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}/)?.[0] || null,
    body_text: body?.innerText ?? null,
    body_html: body?.innerHTML ?? null,
    desc_control: description?.querySelector('.toggle-btn')?.innerText || '',
    desc_container_exists: !!description,
    desc_explicitly_empty: !!description && getComputedStyle(description).display === 'none'
      && !description.textContent.trim(),
    ready_state: document.readyState,
    images: Array.from(description?.querySelectorAll('img') || [])
      .map(image => ({ url: image.currentSrc || image.src, alt: image.alt || '' })),
    creator_threads: creatorThreads,
    loaded_thread_count: root?.querySelectorAll('bili-comment-thread-renderer').length || 0,
    comment_header: root?.querySelector('bili-comments-header-renderer')?.shadowRoot
      ?.textContent.replace(/\s+/g, ' ').trim().slice(-150) || '',
    comment_coverage: 'partial'
  };
})
