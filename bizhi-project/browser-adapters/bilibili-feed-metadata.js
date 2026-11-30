(function collectBilibiliFeedMetadata() {
  const cards = Array.from(document.querySelectorAll('.bili-dyn-item__main'));
  const items = cards.map((card, index) => ({
    index,
    author: card.querySelector('.bili-dyn-title__text')?.textContent?.trim() || null,
    display_time: card.querySelector('.bili-dyn-time')?.textContent?.trim() || null,
    title: card.querySelector('.bili-dyn-card-video__title')?.textContent?.trim()
      || card.querySelector('.dyn-card-opus__title')?.textContent?.trim() || null,
    url: card.querySelector('a.bili-dyn-card-video')?.href || null,
    repost: Boolean(card.querySelector('.bili-dyn-content__forw__desc'))
  }));
  return { url: location.href, observed_at: new Date().toISOString(), items };
})
