(() => {
  const panel = document.querySelector('#discovery');
  if (!panel) return;
  const fold = text => text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')
    .replace(/[०-९]/g, digit => digit.charCodeAt(0)-2406).replace(/sh/g,'s').replace(/[\s-]/g,'');
  const titles = Array.from(document.querySelectorAll('.book-grid a.book'), card => [
    card.querySelector('.book-title').textContent, card.getAttribute('href'),
    card.querySelector('[lang=sa]').textContent
  ]);
  titles.push(['Ṛgveda','/vedas/rigveda/','Rig Veda ऋग्वेद'],
    ['Śukla Yajurveda','/vedas/shukla-yajurveda/','White Yajurveda शुक्लयजुर्वेद'],
    ['Kṛṣṇa Yajurveda','/vedas/krishna-yajurveda/','Black Yajurveda कृष्णयजुर्वेद'],
    ['Sāmaveda','/vedas/samaveda/','सामवेद'],['Atharvaveda','/vedas/atharvaveda/','अथर्ववेद']);
  titles.push(...(window.upanishadTitles || []));
  const index = titles.map(([title,url,script]) => [title,url,fold(title+' '+script+' '+url.split('/').at(-2))]);
  const input = document.createElement('input');
  input.type = 'search';
  input.placeholder = 'Search titles or enter BG 2.47';
  input.setAttribute('aria-label','Search scripture titles or Bhagavad Gītā references');
  const results = document.createElement('div');
  results.setAttribute('aria-live','polite');
  panel.append(input,results);
  if (location.hash === '#discovery') input.focus();
  document.querySelector('a[href="/#discovery"]')?.addEventListener('click', () => input.focus());
  input.oninput = () => {
    results.replaceChildren();
    const q = fold(input.value);
    if (!q) return;
    const ref = /^(?:bg|(?:bhagavad)?gita|गीता)(\d{1,2})(?:[.:](\d{1,3}))?$/.exec(q);
    const matches = index.filter(row => row[2].includes(q));
    if (ref && +ref[1] && +ref[1] <= 18) {
      const chapter = +ref[1], verse = Number(ref[2]);
      // Use verse anchors in the Kumbhakonam witness.
      const last = [47,72,43,42,29,47,30,28,34,42,55,20,35,27,20,24,28,78];
      if (ref[2] && (!verse || verse > last[chapter-1] || (chapter === 13 && verse === 27))) {
        results.textContent = 'No matching verse in this edition. Try the chapter number alone.';
        return;
      }
      const url = '/mahabharata/sarit/6/section-' + (25+chapter) + '/';
      matches.unshift(['Bhagavad Gītā · Chapter ' + chapter + (verse ? ', verse '+verse : ''),
        url + (verse ? '#bhisma-6-' + (24+chapter) + '-' + verse : '')]);
    }
    if (matches.length > 12) results.textContent = matches.length+' results. Showing the first 12. Type more to narrow your search.';
    for (const [title,url] of matches.slice(0,12)) {
      const link = document.createElement('a');
      link.href = url;
      link.textContent = title + (url.includes('/upanishads/#') ? ' · Catalogue' : '');
      results.append(link);
    }
    if (!matches.length) results.textContent = 'No matching title. Try Rāmāyaṇa, गीता or BG 2.47.';
  };
  input.onkeydown = event => {
    if (event.key === 'Enter' && !event.isComposing) results.querySelector('a')?.click();
  };
})();
