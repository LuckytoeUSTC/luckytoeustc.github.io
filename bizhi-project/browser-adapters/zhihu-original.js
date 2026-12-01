(function collectZhihuOriginal(expectedUrl) {
  const cards = Array.from(document.querySelectorAll('.AnswerItem, article.Post-Main'));
  const card = cards.find(element => Array.from(element.querySelectorAll('meta[itemprop="url"]'))
    .some(meta => meta.getAttribute('content') === expectedUrl));
  if (!card) return { url: expectedUrl, error: 'Target original not rendered' };

  const body = card.querySelector('.RichText.ztext');
  const author = card.querySelector('.AuthorInfo-name a');
  const escape = value => String(value || '').replace(/&/g, '&amp;')
    .replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  const allowed = new Set(('p div span br hr h1 h2 h3 h4 h5 h6 strong b em i u s '
    + 'code pre blockquote ul ol li a img table thead tbody tfoot tr th td caption '
    + 'sup sub figure figcaption').split(' '));
  const omitted = [];
  const imageUrl = node => node.getAttribute('data-actualsrc') || node.currentSrc
    || node.getAttribute('src');

  function serialize(node) {
    if (node.nodeType === 3) return escape(node.textContent);
    if (node.nodeType !== 1) return '';
    const tag = node.tagName.toLowerCase();
    if (['script', 'style', 'svg', 'button', 'noscript'].includes(tag)) return '';
    if (['iframe', 'video', 'audio', 'object', 'embed', 'math'].includes(tag)) {
      omitted.push({ tag, text: node.textContent, src: node.getAttribute('src') });
      return escape(node.textContent);
    }
    if (tag === 'a' && node.classList.contains('LinkCard')) {
      const label = node.querySelector('.LinkCard-title')?.textContent
        || node.getAttribute('data-text') || node.textContent;
      return '<p><a href="' + escape(node.href) + '">' + escape(label) + '</a></p>';
    }
    const children = Array.from(node.childNodes).map(serialize).join('');
    if (!allowed.has(tag)) return children;
    if (tag === 'a') {
      if (node.classList.contains('RichContent-EntityWord') || !/^https:\/\//.test(node.href || '')) {
        return children;
      }
      return '<a href="' + escape(node.href) + '">' + children + '</a>';
    }
    if (tag === 'img') {
      const src = imageUrl(node);
      if (!src || !/^https:\/\//.test(src)) {
        omitted.push({ tag, src, alt: node.getAttribute('alt') });
        return '';
      }
      const tex = node.getAttribute('data-tex');
      return '<img src="' + escape(src) + '" alt="' + escape(node.getAttribute('alt'))
        + '"' + (tex ? ' data-tex="' + escape(tex) + '"' : '') + '>';
    }
    const attributes = ['td', 'th'].includes(tag) ? ['colspan', 'rowspan'].map(key =>
      node.getAttribute(key) ? ' ' + key + '="' + escape(node.getAttribute(key)) + '"' : '').join('') : '';
    return '<' + tag + attributes + '>' + children + (['br', 'hr'].includes(tag) ? '' : '</' + tag + '>');
  }

  return {
    url: expectedUrl,
    observed_at: new Date().toISOString(),
    author: { name: author?.textContent?.trim(), url: author?.href },
    title: document.querySelector('h1')?.textContent?.trim(),
    published_at: card.querySelector('meta[itemprop="dateCreated"],meta[itemprop="datePublished"]')
      ?.getAttribute('content'),
    edited_at: card.querySelector('meta[itemprop="dateModified"]')?.getAttribute('content'),
    time_label: card.querySelector('.ContentItem-time')?.textContent,
    collapsed: !!card.querySelector('.RichContent.is-collapsed'),
    body: body ? {
      format: 'html',
      html: Array.from(body.childNodes).map(serialize).join(''),
      text: body.innerText
    } : null,
    images: body ? Array.from(body.querySelectorAll('img')).filter(node => !node.closest('.LinkCard'))
      .map(node => ({ url: imageUrl(node), alt: node.getAttribute('alt') || '', source_url: expectedUrl })) : [],
    references: body ? Array.from(body.querySelectorAll('a[href]'))
      .filter(node => !node.classList.contains('RichContent-EntityWord') && /^https:\/\//.test(node.href))
      .map(node => ({ url: node.href, label: node.querySelector('.LinkCard-title')?.textContent
        || node.textContent || node.href })) : [],
    omitted
  };
})
