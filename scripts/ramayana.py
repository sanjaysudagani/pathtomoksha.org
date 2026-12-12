"""Build the public, layered Vālmīki Rāmāyaṇa reader."""
from html import escape
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from ramayana_titles import load_sarga_titles

DATA_DIR = Path(__file__).resolve().parents[1] / 'assets/ramayana'
DATA_FILES = (
    ('bala', '0c992677d3e197b8a1a2cec514cbf50c7f7b7d94051ec6581867e415caadb32b'),
    ('ayodhya', '89b65e672c3a609e923eddb2c4d5fef3b58d73e13c0996015590070b3d69224d'),
    ('aranya', 'dc87544998c6a20bf9827d185a22be4128eb65ae7fb00f8275bbe263e8733143'),
    ('kishkindha', 'f968e829f2904c844fddf543f2043c88a671d39dcce548f8939e5395d222a0c1'),
    ('sundara', 'b47b7dd87b4dcdcd2e4fd324d7057d9c15510087afa1a56f91fcceeb7dba7539'),
    ('yuddha', '828a792dd1ffca13076feaa6f4d4ef98538eac0ec0e3768e6a9fa669f279d455'),
    ('uttara', '248c0306b1b2fec70e73bb5f8897ed65fd013714bf0d1884a0679eb08b2014a3'),
)
SOURCE_NOTE = ('English translation by Sanjay Sudagani, presented as a first-pass draft without independent specialist review. '
               'Sanskrit and Roman transliteration follow the electronic Baroda Critical Edition text identified in the supplied manuscript '
               'as the Tokunaga/Smith text; the supplied transcription has not been independently corrected.')


def load():
    expected = (
        ('bala', 76), ('ayodhya', 111), ('aranya', 71), ('kishkindha', 66),
        ('sundara', 66), ('yuddha', 116), ('uttara', 100),
    )
    books = []
    for (slug, fingerprint), (_, expected_sargas) in zip(DATA_FILES, expected):
        source = DATA_DIR / f'{slug}.json.gz'
        if sha256(source.read_bytes()).hexdigest() != fingerprint:
            raise ValueError(f'Rāmāyaṇa translation checksum mismatch for {slug}')
        with gzip.open(source, 'rt', encoding='utf-8') as stream:
            segment = json.load(stream)
        if segment.get('format') != 2:
            raise ValueError(f'Unexpected Rāmāyaṇa translation format for {slug}')
        book = segment.get('book', {})
        if book.get('slug') != slug or len(book.get('sargas', [])) != expected_sargas:
            raise ValueError(f'Unexpected Rāmāyaṇa sarga inventory for {slug}')
        locators = set()
        for number, sarga in enumerate(book['sargas'], 1):
            if sarga.get('number') != number or not sarga.get('passages'):
                raise ValueError(f'Unexpected sarga ordering in {slug}')
            for passage in sarga['passages']:
                locator = passage.get('locator', '')
                layers = ('source', 'iast', 'glosses', 'english')
                if (not locator.startswith(f'{slug}-{book["number"]}-{number}-')
                        or locator in locators or not all(passage.get(key, '').strip() for key in layers)):
                    raise ValueError(f'Invalid locator or incomplete passage layer in {slug} Sarga {number}')
                locators.add(locator)
        if len(locators) != book.get('passage_count'):
            raise ValueError(f'Rāmāyaṇa passage count mismatch for {slug}')
        books.append(book)
    data = {'format': 1, 'books': books,
            'sarga_count': sum(len(book['sargas']) for book in books),
            'passage_count': sum(book['passage_count'] for book in books)}
    if data['sarga_count'] != 606 or data['passage_count'] != 18761:
        raise ValueError('Rāmāyaṇa translation totals mismatch')
    return data


def lines(value):
    return '<br>'.join(escape(line) for line in value.splitlines())


def gloss_markup(value):
    return re.sub(r'\*([^*\n]+)\*', r'<i>\1</i>', escape(value))


def layer_controls():
    choices = (('sa', 'Sanskrit'), ('iast', 'IAST transliteration'),
               ('glosses', 'Word meanings'), ('english', 'English translation'))
    checks = ''.join(f'<label><input type="checkbox" id="show-{key}"'
                     + (' checked' if key in ('sa', 'glosses', 'english') else '')
                     + f'> <span>{label}</span></label>' for key, label in choices)
    return ('<fieldset class="layers"><legend>Choose reading layers</legend>' + checks + '</fieldset>'
            + '<p class="reader-layer-status" role="status" aria-live="polite"></p>')


def build_ramayana(page):
    corpus = load()
    sarga_titles, title_registry, narrative_episodes = load_sarga_titles(corpus)
    if corpus.get('sarga_count') != 606 or corpus.get('passage_count') != 18761:
        raise ValueError('Rāmāyaṇa translation coverage changed; update release metadata')
    rows = []
    for book_index, book in enumerate(corpus['books']):
        title = book['title']
        items = ''
        for sarga in book['sargas']:
            sarga_id = f'{book["slug"]}-{book["number"]}-{sarga["number"]}'
            title_row = sarga_titles[sarga_id]
            label = f'Sarga {sarga["number"]} — {title_row["title"]}'
            search_terms = title_row['episode_name']
            items += (f'<li><a href="sarga-{sarga["number"]:03}/" data-search-terms="{escape(search_terms, quote=True)}">'
                      f'<span class="index-number">{sarga["number"]:03}</span>'
                      f'<span><strong>{escape(label)}</strong><small>{sarga["passage_count"]} passages</small></span>'
                      f'<span class="index-arrow" aria-hidden="true">→</span></a></li>')
        page(f'ramayana/{book["slug"]}', f'{title} · Vālmīki Rāmāyaṇa',
             f'<nav class="crumbs" aria-label="Breadcrumb"><a href="/#library">Library</a><span aria-hidden="true">/</span>'
             f'<a href="/ramayana/">Rāmāyaṇa</a><span aria-hidden="true">/</span><span aria-current="page">{escape(title)}</span></nav>'
             f'<section class="page-intro ramayana-kanda-intro"><p class="eyebrow">Kāṇḍa {book["number"]:02} <span aria-hidden="true">/</span> 7</p>'
             f'<h1>{escape(title)}</h1><p>{len(book["sargas"])} sargas <span aria-hidden="true">·</span> '
             f'{book["passage_count"]:,} passages</p><p class="ramayana-breadcrumb-action">'
             f'<a class="text-link" href="/ramayana/">← All seven kāṇḍas</a></p></section>'
             f'<section class="section-block ramayana-index" aria-labelledby="sarga-index"><div class="section-title">'
             f'<div><p class="eyebrow">Kāṇḍa {book["number"]:02} of 7</p><h2 id="sarga-index">Choose a sarga</h2></div>'
             f'<p>Find a sarga by number, title or narrative episode.</p></div>'
             f'<ol class="chapter-grid ramayana-sarga-list" data-index-name="{escape(title, quote=True)}" data-index-type="sarga" role="list">{items}</ol></section>'
             f'<aside class="edition-panel"><p>{escape(SOURCE_NOTE)}</p></aside>')
        for i, sarga in enumerate(book['sargas']):
            passages = ''.join(
                f'<article class="ramayana-passage" id="{escape(unit["locator"], quote=True)}">'
                f'<div class="ramayana-layer ramayana-layer--sa" lang="sa">{lines(unit["source"])}</div>'
                f'<div class="ramayana-layer ramayana-layer--iast" lang="sa-Latn">{lines(unit["iast"])}</div>'
                f'<div class="ramayana-layer ramayana-layer--glosses"><h3>Word-to-word meanings</h3>'
                f'<p>{gloss_markup(unit["glosses"])}</p></div>'
                f'<div class="ramayana-translation-row"><small>{escape(unit["locator"])}:</small> '
                f'<span class="ramayana-layer ramayana-layer--english">{escape(unit["english"])}</span></div></article>'
                for unit in sarga['passages'])
            previous = book['sargas'][i - 1] if i else None
            next_ = book['sargas'][i + 1] if i + 1 < len(book['sargas']) else None
            nav = []
            if previous:
                previous_title = sarga_titles[f'{book["slug"]}-{book["number"]}-{previous["number"]}']['title']
                nav.append(f'<a rel="prev" href="../sarga-{previous["number"]:03}/">← Sarga {previous["number"]} — {escape(previous_title)}</a>')
            elif book_index:
                prev_book = corpus['books'][book_index - 1]
                prev_sarga = prev_book['sargas'][-1]
                last = prev_sarga['number']
                previous_title = sarga_titles[f'{prev_book["slug"]}-{prev_book["number"]}-{last}']['title']
                nav.append(f'<a rel="prev" href="../../{prev_book["slug"]}/sarga-{last:03}/">← {escape(prev_book["title"])} · Sarga {last} — {escape(previous_title)}</a>')
            nav.append(f'<a href="../">All {escape(title)} sargas</a>')
            if next_:
                next_title = sarga_titles[f'{book["slug"]}-{book["number"]}-{next_["number"]}']['title']
                nav.append(f'<a rel="next" href="../sarga-{next_["number"]:03}/">Sarga {next_["number"]} — {escape(next_title)} →</a>')
            elif book_index + 1 < len(corpus['books']):
                next_book = corpus['books'][book_index + 1]
                next_title = sarga_titles[f'{next_book["slug"]}-{next_book["number"]}-1']['title']
                nav.append(f'<a rel="next" href="../../{next_book["slug"]}/sarga-001/">{escape(next_book["title"])} · Sarga 1 — {escape(next_title)} →</a>')
            pagenav = '<nav class="pager" aria-label="Sarga navigation">' + ''.join(nav) + '</nav>'
            sarga_id = f'{book["slug"]}-{book["number"]}-{sarga["number"]}'
            title_row = sarga_titles[sarga_id]
            sarga_label = f'Sarga {sarga["number"]} — {title_row["title"]}'
            page(f'ramayana/{book["slug"]}/sarga-{sarga["number"]:03}',
                 f'{title}, {sarga_label} · Rāmāyaṇa',
                 f'<nav class="crumbs" aria-label="Breadcrumb"><a href="/#library">Library</a><span aria-hidden="true">/</span>'
                 f'<a href="/ramayana/">Rāmāyaṇa</a><span aria-hidden="true">/</span><a href="/ramayana/{book["slug"]}/">{escape(title)}</a>'
                 f'<span aria-hidden="true">/</span><span aria-current="page">{escape(sarga_label)}</span></nav>'
                 f'<div class="ramayana-reader"><div class="reader-title"><p class="eyebrow">Vālmīki Rāmāyaṇa · {escape(title)}</p>'
                 f'<h1>{escape(sarga_label)}</h1><p class="reader-note">English translation · first-pass draft</p></div>'
                 f'{pagenav}{layer_controls()}<div class="reading-text ramayana-text">{passages}</div>{pagenav.replace("Sarga navigation", "After this sarga")}'
                 f'<aside class="edition-panel"><h2>About this edition</h2><p>{escape(SOURCE_NOTE)}</p></aside></div>')
    books = ''.join(
        f'<li><a href="/ramayana/{book["slug"]}/"><span class="parva-number">{book["number"]:02}</span>'
        f'<span><strong>{escape(book["title"])}</strong><small>{len(book["sargas"])} sargas · {book["passage_count"]:,} passages</small></span>'
        f'<span class="item-arrow" aria-hidden="true">→</span></a></li>'
        for book in corpus['books'])
    page('ramayana', 'Vālmīki Rāmāyaṇa · Complete English translation',
         f'<nav class="crumbs" aria-label="Breadcrumb"><a href="/#library">Library</a><span aria-hidden="true">/</span>'
         '<span aria-current="page">Rāmāyaṇa</span></nav>'
         '<section class="page-intro ramayana-hero"><div class="ramayana-hero-copy"><p class="eyebrow">The timeless Itihāsa · Seven kāṇḍas</p>'
         '<h1>Vālmīki Rāmāyaṇa</h1><p class="native-title" lang="sa">रामायणम्</p>'
         '<p>A chapter-by-chapter journey through Rāma’s story. Read the Sanskrit, word-to-word meanings and English together, and reveal the Roman transliteration when you need it.</p>'
         '<p class="reading-index-note">Where no individual Sarga title is attested in this edition, English headings are descriptive editorial reading aids, not titles attributed to Vālmīki. Kāṇḍa and Sarga numbering follow the selected edition.</p>'
         '<div class="ramayana-hero-actions"><a class="primary" href="/ramayana/bala/sarga-001/">Begin reading <span aria-hidden="true">→</span></a>'
         '<a class="text-link" href="#ramayana-kandas">Explore the seven kāṇḍas ↓</a></div>'
         '<dl class="ramayana-stats" aria-label="Rāmāyaṇa coverage"><div><dt>Kāṇḍas</dt><dd>7</dd></div>'
         '<div><dt>Sargas</dt><dd>606</dd></div><div><dt>Passages</dt><dd>18,761</dd></div></dl></div>'
         '<figure class="ramayana-cover"><img src="/optimized/images/covers/valmiki-ramayana-400.webp" width="1024" height="1536" srcset="/optimized/images/covers/valmiki-ramayana-240.webp 240w, /optimized/images/covers/valmiki-ramayana-400.webp 400w" sizes="(max-width: 700px) 80vw, 22rem" fetchpriority="high" decoding="async" alt="Valmiki Ramayana illustrated cover"></figure></section>'
         '<section class="section-block ramayana-kanda-index" aria-labelledby="ramayana-kandas"><div class="section-title">'
         '<div><p class="eyebrow">The journey</p><h2 id="ramayana-kandas">Seven kāṇḍas</h2></div>'
         '<p>Choose a book to see its sargas.</p></div>'
         f'<ol class="parva-grid ramayana-kanda-list" role="list">{books}</ol></section>'
         f'<aside class="edition-panel"><p class="eyebrow">Translation &amp; source notes</p><h2>Read with context.</h2>'
         f'<p>{escape(SOURCE_NOTE)}</p><p>Structural checks confirm all 606 sargas and 18,761 passage records and preserve repeated source markers where present. They do not certify translation accuracy.</p>'
         '<a href="/sources/">Sources &amp; method →</a></aside>')
