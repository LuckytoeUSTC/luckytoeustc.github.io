(function collectBilibiliOriginal(expectedUrl) {
  const videoId = (value) => {
    try {
      const url = new URL(value);
      if (url.protocol !== 'https:' || url.hostname !== 'www.bilibili.com'
          || url.username || url.password || url.port) return null;
      return url.pathname.match(/^\/video\/(BV[0-9A-Za-z]{10})\/?$/)?.[1] || null;
    } catch { return null; }
  };
  const expected = videoId(expectedUrl);
  const observed = videoId(location.href);
  const heading = document.querySelector('#viewbox_report h1');
  if (!expected || expected !== observed || !heading) {
    return { url: expectedUrl, error: 'Expected video page is not rendered' };
  }

  const authorLink = document.querySelector('a.up-name');
  const authorId = authorLink?.href.match(/space\.bilibili\.com\/(\d+)/)?.[1] || '';
  const description = document.querySelector('#v_desc');
  const body = description?.querySelector('.desc-info-text');
  const info = document.querySelector('#viewbox_report')?.innerText || '';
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
    desc_control: description?.querySelector('.toggle-btn')?.innerText || '',
    desc_container_exists: !!description,
    desc_explicitly_empty: !!description && getComputedStyle(description).display === 'none'
      && !description.textContent.trim(),
    ready_state: document.readyState,
    images: Array.from(description?.querySelectorAll('img') || [])
      .map(image => ({ url: image.currentSrc || image.src, alt: image.alt || '' }))
  };
})
