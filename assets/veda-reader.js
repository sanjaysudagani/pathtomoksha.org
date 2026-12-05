(() => {
  const input = document.querySelector('[data-vedic-filter]');
  if (!input) return;
  const records = [...document.querySelectorAll('.vedic-record')];
  const count = document.querySelector('[data-vedic-count]');
  const fold = value => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase();
  const update = () => {
    const query = fold(input.value.trim());
    let shown = 0;
    for (const record of records) {
      const matches = !query || fold(record.dataset.search || record.textContent).includes(query);
      record.hidden = !matches;
      if (matches) shown++;
    }
    if (count) count.textContent = query ? `${shown} of ${records.length} passages match.` : `${records.length} passages.`;
  };
  input.addEventListener('input', update);
  update();
})();
