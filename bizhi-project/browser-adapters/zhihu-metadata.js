(function collectZhihuMetadata() {
  const selector = '.AnswerItem, .ArticleItem';
  const cards = Array.from(document.querySelectorAll(selector));
  const items = cards.map(card => {
    const link = card.querySelector('h2 a');
    const value = name => card.querySelector(`meta[itemprop="${name}"]`)?.getAttribute('content') || null;
    return {
      title: link?.textContent?.trim() || null,
      url: link?.href || null,
      published_at: value('dateCreated') || value('datePublished'),
      edited_at: value('dateModified')
    };
  }).filter(item => item.url);
  return { url: location.href, observed_at: new Date().toISOString(), items };
})
