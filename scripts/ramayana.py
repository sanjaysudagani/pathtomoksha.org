"""Build the public, translation-only Vālmīki Rāmāyaṇa reader."""
from html import escape
import gzip
from hashlib import sha256
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / 'assets/ramayana'
DATA_FILES = (
    ('bala', '7546ee13bc95d4f9b2bf2f364cff5350dd12166c8a586a08bc733877758a0fdd'),
    ('ayodhya', 'e6b6314cbfad6a02c5f9a1c660b40919e6f2fef64eb68ce3e1aa31d153160db5'),
    ('aranya', '24e85d24b9e12315a7befc1397d5af3f0ee3a30a103221e9d14fdebc34c61570'),
    ('kishkindha', '31ffd25b1e7b70ba549eace1ecbcad642f3ecdb2ddde2aa75847c19ab118f86a'),
    ('sundara', '353b6d3ce6616d048636be63207285662060278c563c22edd3627a582ed29915'),
    ('yuddha', '7b4a116ae68409eb88ec76add85ab4c6a6059cd1d4597fe4c2c2402554792a0a'),
    ('uttara', '0fb20463335674fdb1bef0baa9e4881bb8696782cddd748930e1b703fc46dc7c'),
)
SOURCE_NOTE = ('English translation by Sanjay Sudagani, published as a first-pass draft. '
               'It follows the Baroda Critical Edition electronic text identified in the supplied manuscript. '
               'The Sanskrit transcription and Roman transliteration are omitted here while their redistribution terms are verified. '
               'The translation has not had independent specialist review.')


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
        if segment.get('format') != 1:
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
                if (not locator.startswith(f'{slug}-{book["number"]}-{number}-')
                        or locator in locators or not passage.get('english', '').strip()):
                    raise ValueError(f'Invalid or duplicate passage locator in {slug} Sarga {number}')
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


def build_ramayana(page):
    corpus = load()
    if corpus.get('sarga_count') != 606 or corpus.get('passage_count') != 18761:
        raise ValueError('Rāmāyaṇa translation coverage changed; update release metadata')
    rows = []
    for book in corpus['books']:
        title = book['title']
        items = ''.join(
            f'<li><a href="sarga-{sarga["number"]:03}/"><span>Sarga {sarga["number"]}</span>'
            f'<span>{sarga["passage_count"]} passages</span><span aria-hidden="true">→</span></a></li>'
            for sarga in book['sargas'])
        page(f'ramayana/{book["slug"]}', f'{title} · Vālmīki Rāmāyaṇa',
             f'<nav class="crumbs" aria-label="Breadcrumb"><a href="/#library">Library</a><span aria-hidden="true">/</span>'
             f'<a href="/ramayana/">Rāmāyaṇa</a><span aria-hidden="true">/</span><span aria-current="page">{escape(title)}</span></nav>'
             f'<section class="page-intro"><p class="eyebrow">Kāṇḍa {book["number"]} of 7 · English translation</p>'
             f'<h1>{escape(title)}</h1><p>{len(book["sargas"])} sargas · {book["passage_count"]:,} passage translations</p>'
             f'<p><a class="secondary" href="/ramayana/">All seven kāṇḍas</a></p></section>'
             f'<section class="section-block ramayana-index"><h2>Read a sarga</h2><ol class="chapter-grid" role="list">{items}</ol></section>'
             f'<aside class="edition-panel"><p>{escape(SOURCE_NOTE)}</p></aside>')
        for i, sarga in enumerate(book['sargas']):
            passages = ''.join(
                f'<article class="ramayana-passage" id="{escape(unit["locator"], quote=True)}">'
                f'<small>{escape(unit["locator"])}</small><p>{escape(unit["english"])}</p></article>'
                for unit in sarga['passages'])
            previous = book['sargas'][i - 1] if i else None
            next_ = book['sargas'][i + 1] if i + 1 < len(book['sargas']) else None
            nav = []
            if previous:
                nav.append(f'<a rel="prev" href="../sarga-{previous["number"]:03}/">← Sarga {previous["number"]}</a>')
            nav.append(f'<a href="../">All {escape(title)} sargas</a>')
            if next_:
                nav.append(f'<a rel="next" href="../sarga-{next_["number"]:03}/">Sarga {next_["number"]} →</a>')
            pagenav = '<nav class="pager" aria-label="Sarga navigation">' + ''.join(nav) + '</nav>'
            page(f'ramayana/{book["slug"]}/sarga-{sarga["number"]:03}',
                 f'{title}, Sarga {sarga["number"]} · Rāmāyaṇa',
                 f'<nav class="crumbs" aria-label="Breadcrumb"><a href="/#library">Library</a><span aria-hidden="true">/</span>'
                 f'<a href="/ramayana/">Rāmāyaṇa</a><span aria-hidden="true">/</span><a href="/ramayana/{book["slug"]}/">{escape(title)}</a>'
                 f'<span aria-hidden="true">/</span><span aria-current="page">Sarga {sarga["number"]}</span></nav>'
                 f'<div class="reader-title"><p class="eyebrow">Vālmīki Rāmāyaṇa · {escape(title)}</p>'
                 f'<h1>Sarga {sarga["number"]}</h1><p class="reader-note">English translation · first-pass draft</p></div>'
                 f'{pagenav}<div class="reading-text ramayana-text">{passages}</div>{pagenav}'
                 f'<aside class="edition-panel"><h2>About this translation</h2><p>{escape(SOURCE_NOTE)}</p></aside>')
    books = ''.join(
        f'<li><a href="/ramayana/{book["slug"]}/"><span class="parva-number">{book["number"]:02}</span>'
        f'<span><strong>{escape(book["title"])}</strong><small>{len(book["sargas"])} sargas · {book["passage_count"]:,} passages</small></span>'
        f'<span class="item-arrow" aria-hidden="true">→</span></a></li>'
        for book in corpus['books'])
    page('ramayana', 'Vālmīki Rāmāyaṇa · Complete English translation',
         f'<nav class="crumbs" aria-label="Breadcrumb"><a href="/#library">Library</a><span aria-hidden="true">/</span>'
         '<span aria-current="page">Rāmāyaṇa</span></nav>'
         '<section class="page-intro ramayana-hero"><p class="eyebrow">Itihāsa · Seven kāṇḍas</p>'
         '<h1>Vālmīki Rāmāyaṇa</h1><p class="native-title" lang="sa">रामायणम्</p>'
         '<p>A complete English translation across all seven kāṇḍas, presented sarga by sarga with stable passage references.</p>'
         '<p><strong>606 sargas · 18,761 passage translations</strong></p>'
         f'<a class="primary" href="/ramayana/bala/sarga-001/">Begin with Bāla Kāṇḍa, Sarga 1 <span aria-hidden="true">→</span></a></section>'
         '<section class="section-block" aria-labelledby="ramayana-kandas"><h2 id="ramayana-kandas">The seven kāṇḍas</h2>'
         f'<ol class="parva-grid" role="list">{books}</ol></section>'
         f'<aside class="edition-panel"><p class="eyebrow">Translation &amp; source notes</p><h2>Read with context.</h2>'
         f'<p>{escape(SOURCE_NOTE)}</p><p>Structural checks confirm source coverage and preserve repeated source markers where present. They do not certify translation accuracy.</p>'
         '<a href="/sources/">Sources &amp; method →</a></aside>')
