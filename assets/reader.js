/* Small, optional enhancements. The corpus and chapter links work without JS. */
(() => {
  'use strict';

  const SETTINGS_KEY = 'path-to-moksha:reader-settings:1';
  const BOOKMARK_KEY = 'path-to-moksha:bookmark:1';
  const RAMAYANA_LAYERS_KEY = 'path-to-moksha:ramayana-layers:2';
  const sizes = ['standard', 'large', 'extra-large'];
  const labels = ['Standard', 'Large', 'Extra large'];
  const chapterPath = /^\/mahabharata\/sarit\/(?:[1-9]|1[0-8])\/section-[1-9]\d*\/$/;

  function element(tag, attrs = {}, text) {
    const node = document.createElement(tag);
    for (const [name, value] of Object.entries(attrs)) node.setAttribute(name, value);
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function readLocal(key) {
    try { return JSON.parse(window.localStorage.getItem(key)); }
    catch { return null; }
  }

  function writeLocal(key, value) {
    try {
      if (value === null) window.localStorage.removeItem(key);
      else window.localStorage.setItem(key, JSON.stringify(value));
      return true;
    } catch { return false; }
  }

  function validatedBookmark() {
    const data = readLocal(BOOKMARK_KEY);
    if (!data || typeof data.title !== 'string' || !data.title || data.title.length > 180
        || typeof data.url !== 'string' || !data.url.startsWith('/') || data.url.length > 360) return null;
    try {
      const url = new URL(data.url, location.origin);
      return url.origin === location.origin && !url.search && chapterPath.test(url.pathname)
        ? { title: data.title, url: url.pathname + url.hash }
        : null;
    } catch { return null; }
  }

  function normalize(text) {
    return text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
      .replace(/[०-९]/g, digit => String(digit.charCodeAt(0) - 0x0966))
      .replace(/\s+/g, ' ').trim();
  }

  function enhanceChapterIndex(grid, index, single) {
    const entries = Array.from(grid.children).filter(entry => entry.querySelector(':scope > a[href]'));
    if (entries.length < 5) return;
    const titles = entries.map(entry => {
      const link = entry.querySelector('a').cloneNode(true);
      link.querySelectorAll('[aria-hidden="true"], small').forEach(node => node.remove());
      return normalize(link.textContent + ' ' + (link.dataset.searchTerms || ''));
    });
    const suffix = index === 0 ? '' : '-' + (index + 1);
    const filterID = 'chapter-filter' + suffix;
    const statusID = 'chapter-filter-status' + suffix;
    const section = grid.closest('section');
    const name = single ? '' : grid.dataset.indexName || section?.querySelector('h2')?.textContent?.trim() || '';
    const entryType = grid.dataset.indexType || (/sarga/i.test(name) ? 'sarga' : 'chapter');
    const numberOf = value => value.match(new RegExp(`^(?:${entryType}\\s+)?0*([1-9]\\d*)(?:\\s+[—–-].*)?$`))?.[1];
    const chapterNumbers = entries.map((entry, index) =>
      numberOf(normalize(entry.querySelector('a > span:first-child')?.textContent || titles[index])));
    const field = element('input', {
      id: filterID, type: 'search', spellcheck: 'false', autocomplete: 'off',
      placeholder: 'e.g. 25 or Draupadī', class: 'chapter-filter-input', 'aria-describedby': statusID,
    });
    const clear = element('button', { type: 'button', class: 'reader-action' }, 'Clear');
    clear.disabled = true;
    const group = element('div', { class: 'chapter-filter', role: 'search', 'aria-label': name ? name + ' ' + entryType + ' index' : entryType + ' index' });
    const controls = element('div', { class: 'chapter-filter-controls' });
    const status = element('p', { id: statusID, role: 'status' }, entries.length + ' entries');
    const empty = element('p', { class: 'chapter-filter-empty', hidden: '' }, `No ${entryType}s match. Try a ${entryType} number or clear the filter.`);
    group.append(element('label', { for: field.id }, name ? 'Find a ' + entryType + ' in ' + name : 'Find a ' + entryType), controls, status);
    controls.append(field, clear);
    grid.before(group, empty);
    function update() {
      const query = normalize(field.value);
      const chapter = numberOf(query);
      let shown = 0;
      entries.forEach((entry, index) => {
        const number = chapterNumbers[index];
        const match = !query || (chapter !== undefined
          ? (number === chapter || (number === undefined && titles[index].includes(query)))
          : titles[index].includes(query));
        entry.hidden = !match;
        if (match) shown++;
      });
      /* Non-index entries should not hide the no-results state. */
      grid.querySelectorAll('.chapter-frontmatter').forEach(entry => { entry.hidden = Boolean(query); });
      clear.disabled = !field.value;
      empty.hidden = shown !== 0;
      status.textContent = query ? shown + (shown === 1 ? ' matching entry' : ' matching entries') : entries.length + ' entries';
    }
    field.addEventListener('input', update);
    clear.addEventListener('click', () => { field.value = ''; update(); field.focus(); });
    field.addEventListener('keydown', event => {
      if (event.key === 'Escape' && field.value) {
        event.preventDefault(); field.value = ''; update();
      }
    });
    update();
  }

  function enhanceUpanishadIndex() {
    const list = document.querySelector('.upanishad-list');
    if (!list) return;
    const entries = Array.from(list.children);
    const field = element('input', {
      id: 'upanishad-filter', type: 'search', spellcheck: 'false', autocomplete: 'off',
      placeholder: 'Name, Sanskrit, Veda or number', class: 'chapter-filter-input',
      'aria-describedby': 'upanishad-filter-status',
    });
    const clear = element('button', { type: 'button', class: 'reader-action' }, 'Clear');
    clear.disabled = true;
    const controls = element('div', { class: 'chapter-filter-controls' });
    controls.append(field, clear);
    const group = element('div', { class: 'chapter-filter', role: 'search', 'aria-label': 'Search the Muktikā Upaniṣads' });
    const status = element('p', { id: 'upanishad-filter-status', role: 'status' }, entries.length + ' texts');
    const empty = element('p', { class: 'chapter-filter-empty', hidden: '' }, 'No Upaniṣads match. Try another name, Veda or number.');
    group.append(element('label', { for: field.id }, 'Find an Upaniṣad'), controls, status);
    list.before(group, empty);
    function update() {
      const query = normalize(field.value);
      const matches = query ? entries.filter(entry => normalize(entry.dataset.search + ' ' + entry.textContent).includes(query)) : entries;
      entries.forEach(entry => { entry.hidden = !matches.includes(entry); });
      clear.disabled = !field.value;
      empty.hidden = matches.length !== 0;
      status.textContent = query ? matches.length + (matches.length === 1 ? ' matching text' : ' matching texts') : entries.length + ' texts';
    }
    field.addEventListener('input', update);
    clear.addEventListener('click', () => { field.value = ''; update(); field.focus(); });
    field.addEventListener('keydown', event => {
      if (event.key === 'Escape' && field.value) { event.preventDefault(); field.value = ''; update(); }
    });
  }


  function enhanceHomepage() {
    const actions = document.querySelector('.library-intro .actions');
    if (!actions) return;
    const initial = validatedBookmark();
    if (!initial) return;
    const container = element('div', { class: 'saved-reading' });
    const link = element('a', { href: initial.url, class: 'saved-reading-link' }, 'Resume ' + initial.title);
    const clear = element('button', { type: 'button', class: 'reader-action' }, 'Clear saved chapter');
    const status = element('span', { class: 'reader-status', role: 'status' });
    container.append(link, clear, status);
    actions.after(container);
    clear.addEventListener('click', () => {
      if (!writeLocal(BOOKMARK_KEY, null)) {
        status.textContent = 'Could not clear the saved chapter.';
        return;
      }
      const primary = actions.querySelector('.primary');
      if (primary) primary.focus();
      link.remove();
      clear.remove();
      status.textContent = 'Saved chapter cleared.';
    });
  }

  function passageFinder(reader, switches) {
    const finder = element('div', {
      class: 'chapter-filter passage-finder', role: 'search', 'aria-label': 'In this chapter',
    });
    const field = element('input', {
      id: 'passage-query', type: 'search', maxlength: '100', autocomplete: 'off',
      spellcheck: 'false', class: 'chapter-filter-input', placeholder: 'e.g. 1 or dharma',
      'aria-describedby': 'passage-help passage-status',
    });
    const help = element('p', { id: 'passage-help' }, 'Find verse groups in this chapter by ID, number, Sanskrit, transliteration or available English.');
    const status = element('p', { id: 'passage-status', role: 'status' });
    const results = element('ol', { class: 'passage-results', hidden: '' });
    finder.append(element('label', { for: field.id }, 'Find a passage'), field, help, status, results);

    let index;
    function passages() {
      if (index) return index;
      index = Array.from(reader.querySelectorAll('.reading-text article.verse[id]'), node => ({
        id: node.id,
        layers: [
          ['sa', 'Sanskrit', node.querySelector(':scope > .sanskrit')],
          ['iast', 'Transliteration', node.querySelector(':scope > .iast')],
          ['english', 'English draft', node.querySelector(':scope > .study h3:last-of-type + p')],
        ].map(([key, label, content]) => [key, label, normalize(content?.textContent || '')]),
      }));
      return index;
    }
    function update() {
      const query = normalize(field.value);
      results.replaceChildren();
      results.hidden = true;
      const number = /^\d+$/.test(query) ? String(Number(query)) : null;
      if (!query || (number === null && query.length < 2)) {
        status.textContent = query ? 'Enter at least two characters.' : '';
        return;
      }
      const entries = passages();
      const exact = entries.find(passage => passage.id.toLowerCase() === query);
      let count = 0;
      for (const passage of exact ? [exact] : entries) {
        const referenceMatch = number !== null ? passage.id.split('-').at(-1) === number
          : normalize(passage.id).includes(query);
        const layer = number === null && passage.layers.find(([, , value]) => value.includes(query));
        if (!referenceMatch && !layer) continue;
        count++;
        if (count > 12) continue;
        const link = element('a', { href: '#' + encodeURIComponent(passage.id) }, passage.id);
        const item = element('li');
        item.append(link);
        if (layer && !referenceMatch) item.append(' · ' + layer[1]);
        results.append(item);
        link.addEventListener('click', () => {
          if (layer && switches[layer[0]]) switches[layer[0]].checked = true;
          const target = document.getElementById(passage.id);
          if (!target) return;
          target.tabIndex = -1;
          requestAnimationFrame(() => target.focus({ preventScroll: true }));
        });
      }
      results.hidden = count === 0;
      status.textContent = count === 0 ? 'No passages match.'
        : count > 12 ? 'Showing 12 of ' + count + ' matching passages. Refine your search for more.'
        : count + (count === 1 ? ' matching passage.' : ' matching passages.');
    }
    field.addEventListener('input', update);
    field.addEventListener('keydown', event => {
      if (event.key === 'Escape' && field.value) {
        event.preventDefault();
        field.value = '';
        update();
      }
    });
    return finder;
  }

  function enhanceReader() {
    const reader = document.querySelector('.chapter-reader');
    const layers = reader?.querySelector('.layers');
    if (!reader || !layers || !chapterPath.test(location.pathname)) return;
    const heading = reader.querySelector('.reader-title h1')?.textContent?.trim();
    const parva = reader.querySelector('.crumbs a:last-of-type')?.textContent?.trim();
    const title = [parva, heading].filter(Boolean).join(' · ').slice(0, 180);
    const isSourceOnly = !reader.querySelector('.reading-text .study');
    const switches = {};
    for (const key of ['sa', 'iast', 'words']) {
      const field = layers.querySelector('#show-' + key);
      if (field instanceof HTMLInputElement) switches[key] = field;
    }
    const initial = readLocal(SETTINGS_KEY);
    const saved = initial && typeof initial === 'object' ? initial : {};
    for (const [key, field] of Object.entries(switches)) {
      if (typeof saved[key] === 'boolean') field.checked = saved[key];
    }
    let currentSize = sizes.includes(saved.size) ? saved.size : sizes[0];

    const toolbar = element('div', { class: 'reader-tools', role: 'group', 'aria-label': 'Reading tools' });
    const font = element('select', { id: 'reader-text-size' });
    sizes.forEach((value, index) => font.append(element('option', { value }, labels[index])));
    const fontControl = element('label', { class: 'reader-tool-font', for: font.id }, 'Text size');
    const save = element('button', { type: 'button', class: 'reader-action' }, 'Save chapter');
    const copy = element('button', { type: 'button', class: 'reader-action' }, 'Copy reading link');
    const status = element('p', { class: 'reader-status', role: 'status' });
    const fallback = element('input', {
      type: 'url', class: 'reader-copy-fallback', readonly: '', hidden: '', 'aria-label': 'Reading link',
    });
    fontControl.append(font);
    toolbar.append(fontControl, save, copy, status, fallback);
    const drawer = element('details', { class: 'reader-tools-drawer' });
    const drawerLabel = element('summary', {}, 'Reading tools');
    drawerLabel.append(element('span', {}, 'Find, text size, save and share'));
    drawer.append(drawerLabel, toolbar, passageFinder(reader, switches));
    layers.after(drawer);
    font.value = currentSize;
    reader.dataset.textSize = currentSize;
    const currentURL = () => location.pathname + location.hash;
    const updateSavedUI = () => {
      const entry = validatedBookmark();
      save.setAttribute('aria-pressed', String(Boolean(entry && entry.url === currentURL())));
    };
    updateSavedUI();
    window.addEventListener('hashchange', updateSavedUI);
    window.addEventListener('storage', event => {
      if (event.key === BOOKMARK_KEY) updateSavedUI();
    });
    function ensureContent(changed) {
      /* With no English or source layer selected, keep one usable reading mode. */
      if (isSourceOnly && switches.sa && switches.iast && !switches.sa.checked && !switches.iast.checked) {
        const fallbackLayer = changed === switches.sa ? switches.iast : switches.sa;
        fallbackLayer.checked = true;
        if (changed) status.textContent = 'Kept ' + (fallbackLayer === switches.sa ? 'Sanskrit' : 'Roman transliteration') + ' visible.';
      }
    }
    ensureContent();
    function storeSettings() {
      const value = { ...saved, size: currentSize };
      for (const [key, field] of Object.entries(switches)) value[key] = field.checked;
      writeLocal(SETTINGS_KEY, value);
    }
    for (const control of Object.values(switches)) {
      control.addEventListener('change', () => {
        status.textContent = '';
        ensureContent(control);
        storeSettings();
      });
    }
    font.addEventListener('change', () => {
      if (!sizes.includes(font.value)) return;
      currentSize = font.value;
      reader.dataset.textSize = currentSize;
      storeSettings();
    });
    save.addEventListener('click', () => {
      const entry = validatedBookmark();
      const isSaved = entry?.url === currentURL();
      if (!title || !writeLocal(BOOKMARK_KEY, isSaved ? null : { title, url: currentURL() })) {
        status.textContent = 'This browser could not save your chapter.';
        return;
      }
      updateSavedUI();
      status.textContent = isSaved ? 'Saved chapter removed.' : 'Chapter saved in this browser.';
    });
    copy.addEventListener('click', async () => {
      const url = location.origin + currentURL();
      try {
        await navigator.clipboard.writeText(url);
        fallback.hidden = true;
        status.textContent = 'Reading link copied.';
      } catch {
        fallback.value = url;
        fallback.hidden = false;
        fallback.focus();
        fallback.select();
        status.textContent = 'Copy the selected reading link.';
      }
    });
  }

  function enhanceRamayanaLayers() {
    const reader = document.querySelector('.ramayana-reader');
    if (!reader) return;
    const controls = ['sa', 'iast', 'glosses', 'english']
      .map(key => reader.querySelector('#show-' + key));
    if (controls.some(control => !control)) return;
    const status = reader.querySelector('.reader-layer-status');
    const saved = readLocal(RAMAYANA_LAYERS_KEY);
    if (saved && controls.every((_, index) => typeof saved[['sa', 'iast', 'glosses', 'english'][index]] === 'boolean')) {
      controls.forEach((control, index) => { control.checked = saved[['sa', 'iast', 'glosses', 'english'][index]]; });
    }
    if (!saved) {
      controls[0].checked = true;
      controls[1].checked = false;
      controls[2].checked = true;
      controls[3].checked = true;
    }
    const store = () => writeLocal(RAMAYANA_LAYERS_KEY, Object.fromEntries(
      controls.map((control, index) => [['sa', 'iast', 'glosses', 'english'][index], control.checked]),
    ));
    controls.forEach(control => control.addEventListener('change', () => {
      if (!controls.some(item => item.checked)) {
        controls[3].checked = true;
        if (status) status.textContent = 'Keep at least one reading layer visible. English has been turned back on.';
      } else if (status) {
        status.textContent = '';
      }
      store();
    }));
  }

  const chapterGrids = document.querySelectorAll('.chapter-grid');
  chapterGrids.forEach((grid, index) => enhanceChapterIndex(grid, index, chapterGrids.length === 1));
  enhanceHomepage();
  enhanceUpanishadIndex();
  enhanceRamayanaLayers();
  enhanceReader();
})();
