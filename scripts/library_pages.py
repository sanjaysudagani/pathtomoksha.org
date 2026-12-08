"""Make the first public reading paths clear without implying future coverage."""

from html import escape
from pathlib import Path

OPENING = '/mahabharata/sarit/1/section-4/#adi-1-1-0'
GITA = '/bhagavad-gita/'
GITA_BOOK = '/mahabharata/sarit/6/'
WORKS = (
    (
        'mahabharata', 'Mahābhārata', 'महाभारतम्', '/vyasa-ganesha.jpg', 533, 800, 'Epic · Kumbhakonam edition',
        'Read all eighteen parvas with the Sanskrit text, Roman transliteration, contextual word meanings and a complete first-pass English draft.',
        '18 parvas · full English draft', '/mahabharata/',
    ),
    (
        'gita', 'Bhagavad Gītā', 'भगवद्गीता', '/covers/bhagavad-gita.png', 1024, 1536, 'Dialogue · Within the Mahābhārata',
        'Follow the dialogue between Arjuna and Kṛṣṇa across its eighteen chapters, presented here as part of Bhīṣma Parva.',
        '18 chapters', GITA,
    ),
)
RAMAYANA_BOOKS = (
    ('Bāla Kāṇḍa', 'bala'), ('Ayodhyā Kāṇḍa', 'ayodhya'), ('Araṇya Kāṇḍa', 'aranya'),
    ('Kiṣkindhā Kāṇḍa', 'kishkindha'), ('Sundara Kāṇḍa', 'sundara'),
    ('Yuddha Kāṇḍa', 'yuddha'), ('Uttara Kāṇḍa', 'uttara'),
)
ROADMAP = (
    ('puranas', 'Mahāpurāṇas', 'महापुराणानि', '18 titles, including Garuḍa; Vāyu listed separately'),
    ('upapuranas', 'Upapurāṇas', 'उपपुराणानि', '18 minor Purāṇas'),
    ('vedas', 'Vedas & Upaniṣads', 'वेदाः · उपनिषदः', 'Vedic texts and philosophical works'),
)
GITA_THEMES = (
    'Arjuna’s dilemma', 'The self and steady wisdom', 'Action without attachment',
    'Knowledge and action', 'Renunciation and action', 'The practice of meditation',
    'Knowledge of the divine', 'Remembering the imperishable', 'The hidden teaching',
    'Manifestations of the divine', 'The universal form', 'The way of devotion',
    'The field and its knower', 'The three qualities', 'The supreme person',
    'Divine and harmful tendencies', 'Three kinds of faith', 'Freedom and surrender',
)

def collection_cards():
    available = ''.join(
        f'<li><a class="book" href="{url}"><span class="book-art"><img src="/optimized/images/{Path(image).stem}-240.webp" width="{width}" height="{height}" '
        f'srcset="/optimized/images/{Path(image).stem}-240.webp 240w, /optimized/images/{Path(image).stem}-400.webp 400w" sizes="(max-width: 700px) 45vw, 200px" '
        f'loading="lazy" decoding="async" alt=""></span><span class="book-copy">'
        f'<span class="book-meta">{escape(meta)}</span><span class="book-title">{escape(title)}</span>'
        f'<span class="book-sanskrit" lang="sa">{escape(script)}</span>'
        f'<span class="book-summary">{escape(summary)}</span><span class="book-cta">Open text '
        f'<span aria-hidden="true">→</span></span><span class="status status--readable">{escape(count)}</span>'
        '</span></a></li>'
        for _, title, script, image, width, height, meta, summary, count, url in WORKS
    )
    return available + ramayana_home_card() + purana_home_card() + garuda_home_card()


def ramayana_home_card():
    return (f'<li><a class="book book--ramayana" href="/ramayana/"><span class="book-art">'
            '<img src="/optimized/images/covers/valmiki-ramayana-240.webp" width="1024" height="1536" srcset="/optimized/images/covers/valmiki-ramayana-240.webp 240w, /optimized/images/covers/valmiki-ramayana-400.webp 400w" sizes="(max-width: 700px) 45vw, 200px" loading="lazy" decoding="async" alt="">'
            '</span><span class="book-copy">'
            '<span class="book-meta">Itihāsa · Seven kāṇḍas</span><span class="book-title">Vālmīki Rāmāyaṇa</span>'
            '<span class="book-sanskrit" lang="sa">रामायणम्</span>'
            '<span class="book-summary">Read the complete first-pass English translation. Reveal or hide Sanskrit, transliteration and word meanings as you read.</span>'
            '<span class="book-cta">Begin reading <span aria-hidden="true">→</span></span>'
            '<span class="status status--readable">606 sargas</span></span></a></li>')


def purana_home_card():
    return ('<li><a class="book book--purana" href="/puranas/"><span class="book-art">'
            '<img src="/optimized/images/covers/bhagavata-purana-240.webp" srcset="/optimized/images/covers/bhagavata-purana-240.webp 240w, /optimized/images/covers/bhagavata-purana-400.webp 400w" sizes="(max-width: 700px) 45vw, 200px" width="1024" height="1536" loading="lazy" decoding="async" alt=""></span><span class="book-copy">'
            '<span class="book-meta">Purāṇa · Sanskrit source collection</span><span class="book-title">Mahāpurāṇas</span>'
            '<span class="book-sanskrit" lang="sa">महापुराणानि</span>'
            '<span class="book-summary">Browse the 18 Mahāpurāṇas, including Garuḍa. Vāyu source records are listed separately.</span>'
            '<span class="book-cta">Explore source texts <span aria-hidden="true">→</span></span>'
            '<span class="status status--readable">6,257 source records · unverified</span></span></a></li>')


def garuda_home_card():
    return ('<li><a class="book book--garuda" href="/garuda-purana/"><span class="book-art book-art--garuda" aria-hidden="true">'
            '<span lang="sa">गरुडपुराणम्</span></span><span class="book-copy">'
            '<span class="book-meta">Purāṇa · First-pass English</span><span class="book-title">Garuḍa Purāṇa</span>'
            '<span class="book-sanskrit" lang="sa">गरुडपुराणम्</span>'
            '<span class="book-summary">Read the supplied three-section translation with Sanskrit, transliteration and selected word meanings.</span>'
            '<span class="book-cta">Begin reading <span aria-hidden="true">→</span></span>'
            '<span class="status status--readable">318 chapters · review pending</span></span></a></li>')


def shelves():
    return f'''<section class="shelf-section" aria-labelledby="catalog-title" id="library" tabindex="-1">
      <div class="section-title"><div><p class="eyebrow">01 / The collection</p><h2 id="catalog-title">Choose what to read</h2></div>
      <p>Open an edition, or start with a passage. No account required.</p></div>
      <div class="books"><section class="books-available" aria-labelledby="available-title"><h3 class="shelf-label" id="available-title">Available to read</h3>
      <ul class="book-grid" role="list">{collection_cards()}</ul></section></div></section>'''


MAHAPURANA_COVERS = (
    ('Brahma Purāṇa', 'brahma-purana', 'Divine Wisdom at Dawn', 'brahma'),
    ('Padma Purāṇa', 'padma-purana', 'Devotional cover', 'padma'),
    ('Viṣṇu Purāṇa', 'vishnu-purana', 'Vishnu Blesses Dhruva in the Forest', 'vishnu'),
    ('Śiva Purāṇa', 'shiva-purana', 'Shiva–Parvati Wedding in the Himalayas', 'shiva'),
    ('Śrīmad Bhāgavata Purāṇa', 'bhagavata-purana', 'Vishnu Rescues Gajendra', 'bhagavata'),
    ('Nārada Purāṇa', 'narada-purana', 'Devotional Riverbank Gathering', 'narada'),
    ('Mārkaṇḍeya Purāṇa', 'markandeya-purana', 'Durga’s Divine Assembly', 'markandeya'),
    ('Agni Purāṇa', 'agni-purana', 'A Divine Forest Assembly', 'agni'),
    ('Bhaviṣya Purāṇa', 'bhavishya-purana', 'Sūrya’s Celestial Chariot', 'bhavishya'),
    ('Brahmavaivarta Purāṇa', 'brahmavaivarta-purana', 'Krishna and Radha in Paradise', 'brahmavaivarta'),
    ('Liṅga Purāṇa', 'linga-purana', 'Shiva’s Cosmic Flame and Ocean Depths', 'linga'),
    ('Varāha Purāṇa', 'varaha-purana', 'Earth Rises from the Ocean', 'varaha'),
    ('Skanda Purāṇa', 'skanda-purana', 'Sacred Abhisheka by the Lotus Lake', 'skanda'),
    ('Vāmana Purāṇa', 'vamana-purana', 'Mahābalī’s Sacred Offering', 'vamana'),
    ('Kūrma Purāṇa', 'kurma-purana', 'Cosmic Churning', 'kurma'),
    ('Matsya Purāṇa', 'matsya-purana', 'Divine Ark of Preservation', 'matsya'),
    ('Garuḍa Purāṇa', 'garuda-purana', 'Divine Court', 'garuda'),
    ('Brahmāṇḍa Purāṇa', 'brahmanda-purana', 'Lalita’s Radiant Himalayan Yajna', 'brahmanda'),
)


def mahapurana_gallery():
    cards = ''.join(
        f'<li><a class="purana-cover-card" href="{href}"><img src="/optimized/images/covers/{slug}-240.webp" width="1024" height="1536" loading="lazy" decoding="async" alt="">'
        f'<h3>{escape(name)}</h3></a></li>'
        for name, slug, scene, route in MAHAPURANA_COVERS
        for href in ['/garuda-purana/' if route == 'garuda' else f'/puranas/{route}/']
    )
    return ('<section class="section-block purana-cover-gallery" aria-labelledby="mahapurana-title">'
            '<div class="section-title"><div><p class="eyebrow">Explore the collection</p>'
            '<h2 id="mahapurana-title">Mahāpurāṇas</h2></div>'
            '<p><a href="/puranas/">Browse all source collections →</a></p></div>'
            f'<ul class="purana-cover-grid" role="list">{cards}</ul></section>')


def planned_collections():
    planned = ''
    for theme, title, script, meta in ROADMAP:
        active = theme == 'puranas'
        entry = (f'<span class="roadmap-script" lang="sa">{escape(script)}</span>'
                 f'<h3 class="book-title">{escape(title)}</h3><span class="book-meta">{escape(meta)}</span>'
                 f'<span class="status">{"Research underway" if active else "Planned"}</span>')
        if active:
            planned += (f'<li class="roadmap-entry roadmap-entry--{theme}"><a class="book" href="/puranas/">'
                        + entry + '<span class="book-cta">Browse Sanskrit source records →</span></a></li>')
        else:
            planned += f'<li class="roadmap-entry roadmap-entry--{theme}"><article class="book">{entry}</article></li>'
    return f'''<section class="roadmap" aria-labelledby="planned-title">
      <div class="section-title"><div><p class="eyebrow">03 / Beyond the current edition</p><h2 id="planned-title">Growing the library</h2></div>
      <p>Some collections are available as source records while edition review and English translation continue.</p></div>
      <section class="books-planned" aria-label="Planned texts"><ul class="book-grid" role="list">{planned}</ul></section></section>'''


def works_in_progress_page():
    return '''<nav class="crumbs" aria-label="Breadcrumb"><a href="/#library">Library</a><span aria-hidden="true">/</span>
      <span aria-current="page">Works in progress</span></nav>
      <section class="page-intro"><p class="eyebrow">Research, source work &amp; review</p>
      <h1>Works in progress</h1><p>Source gathering, indexing and independent review continue across several collections. Public source records and first-pass translations are identified separately in the library.</p>
      <p class="progress-notice"><strong>Reading status:</strong> all seven kāṇḍas are available with independently selectable Sanskrit, Roman transliteration, word meanings and English. The English is a first-pass draft; the supplied Sanskrit transcription has not been independently corrected.</p></section>
      <section class="section-block progress-projects" aria-labelledby="progress-projects-title"><h2 id="progress-projects-title">Active source projects</h2>
      <article class="progress-project"><p class="eyebrow">Purāṇa · Source inventory</p><h3>Mahāpurāṇas</h3>
      <p>The catalog lists the traditional 18 Mahāpurāṇas, including Garuḍa Purāṇa, and keeps Vāyu Purāṇa in a separate section. The supplied Sanskrit archive has 6,257 indexed records and 357,846 numbered-block candidates across its 18 source collections (17 Mahāpurāṇas plus Vāyu). These are source-corpus counts, not confirmed chapter or verse totals.</p>
      <p><a href="/puranas/">Browse the Purāṇa Sanskrit source records →</a></p><p><span class="status">Source corpus · not a certified complete edition</span></p></article>
      <article class="progress-project"><p class="eyebrow">Itihāsa · English translation</p><h3>Mahābhārata</h3>
      <p>The complete first-pass English draft and contextual word meanings cover all 109,105 Sanskrit-bearing source units across all eighteen parvas. Two English editorial annotations remain preserved in their original source text.</p>
      <p><a href="/mahabharata/translations/">See translation coverage →</a></p><p><span class="status">First-pass draft · specialist review pending</span></p></article>
      </section>
      <section class="edition-panel progress-method"><p class="eyebrow">How to read these counts</p><h2>Preparation is not publication.</h2>
      <p>Counts describe the supplied project manifests. They do not certify textual completeness or accuracy. The Rāmāyaṇa and Garuḍa Purāṇa English translations are first-pass drafts; source text and independent review status remain separate.</p>
      <a href="/sources/">Read the library’s source and verification notes →</a></section>'''


def epic_index(parvas):
    if not parvas:
        return ''
    cards = ''.join(f'<li><a href="{escape(url, quote=True)}"><span class="parva-number">{number:02}</span>'
                    f'<span>{escape(name)} Parva</span><span aria-hidden="true">→</span></a></li>' for number, name, url in parvas)
    return f'''<section class="quick-index" aria-labelledby="epic-index-title">
      <div class="section-title"><div><p class="eyebrow">02 / Inside the epic</p><h2 id="epic-index-title">Find a parva</h2></div>
      <p>Eighteen books, in the order they appear in the Kumbhakonam edition.</p></div>
      <details><summary>Browse all {len(parvas)} parvas <span aria-hidden="true">+</span></summary>
      <ol class="quick-parvas" role="list">{cards}</ol></details></section>'''


def home(book_count, chapter_count, line_count, *, parvas=()):
    return f'''<section class="library-intro" aria-labelledby="library-hero-heading">
      <div class="hero-copy"><p class="eyebrow"><span aria-hidden="true">✦</span> An open digital collection</p>
      <h1 id="library-hero-heading">Two great epics.<br>A deeper reading<span class="title-period">.</span></h1>
      <p class="intro-copy">Explore the complete English Rāmāyaṇa alongside the Mahābhārata in its original Sanskrit. Read at your own pace, with clear source notes and passage references.</p>
      <div class="actions"><a class="primary" href="/ramayana/">Read the Rāmāyaṇa <span aria-hidden="true">→</span></a>
      <a class="secondary" href="{OPENING}">Open the Mahābhārata <span aria-hidden="true">↗</span></a>
      </div></div>
      <figure class="hero-art hero-art--ramayana"><img src="/optimized/images/covers/valmiki-ramayana-400.webp" width="1024" height="1536" srcset="/optimized/images/covers/valmiki-ramayana-240.webp 240w, /optimized/images/covers/valmiki-ramayana-400.webp 400w" sizes="(max-width: 700px) 80vw, 22rem" fetchpriority="high" decoding="async" alt="Illustrated cover of Valmiki Ramayana">
      <figcaption>Valmiki Ramayana <span aria-hidden="true">·</span> Cover artwork</figcaption></figure>
      </section>
      <dl class="collection-totals" aria-label="Mahābhārata source coverage"><div><dd>{book_count}</dd><dt>Parvas</dt></div>
      <div><dd>{chapter_count:,}</dd><dt>Chapter divisions</dt></div><div><dd>{line_count:,}</dd><dt>Sanskrit line groups</dt></div></dl>
      <dl class="collection-totals collection-totals--ramayana" aria-label="Rāmāyaṇa translation coverage"><div><dd>7</dd><dt>Kāṇḍas</dt></div>
      <div><dd>606</dd><dt>Sargas</dt></div><div><dd>18,761</dd><dt>Passage translations</dt></div></dl>
      {mahapurana_gallery()}{shelves()}{epic_index(parvas)}{planned_collections()}
      <section class="edition-panel" aria-labelledby="edition-title"><div><p class="eyebrow">Text &amp; provenance</p>
      <h2 id="edition-title">Know what you’re reading.</h2>
      <p>The Mahābhārata reader follows the pinned SARIT Kumbhakonam edition and displays Sanskrit, Roman transliteration, contextual word meanings and first-pass English throughout all eighteen parvas. The Rāmāyaṇa and Garuḍa Purāṇa offer Sanskrit, Roman transliteration, word meanings and English as separate reading layers. Their translations are first-pass drafts.</p>
      <a href="/sources/">Read the source and verification notes <span aria-hidden="true">→</span></a></div></section>'''


def gita_page(chapters):
    rows = ''.join(f'<li><a href="{href}"><span>Chapter {number}</span> '
                   f'<strong class="chapter-theme">{escape(GITA_THEMES[number - 1])}</strong><span aria-hidden="true">→</span></a></li>'
                   for number, href in chapters)
    return f'''<nav class="crumbs" aria-label="Breadcrumb"><a href="/#library">Library</a><span aria-hidden="true">/</span>
      <span aria-current="page">Bhagavad Gītā</span></nav><div class="page-intro page-intro--gita"><p class="eyebrow">Mahābhārata · Bhīṣma Parva</p>
      <h1>Bhagavad Gītā</h1><p class="native-title" lang="sa">भगवद्गीता</p>
      <p>A dialogue between Kṛṣṇa and Arjuna on the battlefield of Kurukṣetra. These eighteen links open the corresponding Sanskrit chapters in <a href="{GITA_BOOK}">Bhīṣma Parva</a>; they are not a separate edition.</p>
      <figure class="collection-cover"><img src="/optimized/images/covers/bhagavad-gita-400.webp" srcset="/optimized/images/covers/bhagavad-gita-240.webp 240w, /optimized/images/covers/bhagavad-gita-400.webp 400w" sizes="(max-width: 700px) 80vw, 18rem" width="1024" height="1536" fetchpriority="high" decoding="async" alt="Bhagavad Gita illustrated cover"></figure>
      <a class="primary" href="{chapters[0][1]}">Read Chapter 1 <span aria-hidden="true">→</span></a>
      </div><section class="section-block gita-contents" aria-labelledby="chapter-index"><h2 id="chapter-index">All 18 chapters</h2>
      <p class="reading-index-note">The short English themes are reading guides, not titles taken from the source.</p>
      <ol class="chapter-grid" role="list">{rows}</ol></section>'''


def source_page(book_count, chapter_count, line_count, draft_count, sha):
    return f'''<nav class="crumbs" aria-label="Breadcrumb"><a href="/#library">Library</a><span aria-hidden="true">/</span>
      <span aria-current="page">Sources &amp; method</span></nav><div class="page-intro"><p class="eyebrow">Text &amp; provenance</p>
      <h1>Sources &amp; method</h1><p>The reader keeps the Sanskrit transcription, Roman transliteration and English drafts distinct.</p></div>
      <div class="method-grid">
      <section><h2>The edition</h2><p>The Southern recension’s Kumbhakonam edition is reproduced from the <a href="https://github.com/sarit/SARIT-corpus/blob/master/mahabharata-devanagari.xml">SARIT TEI transcription</a>, licensed <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a>.</p></section>
      <section><h2>What the build checks</h2><p>The build checks the decompressed source against a pinned hash. The release tests compare the Sanskrit line groups to that source in order. Independent collation with a separate witness is still pending.</p><details><summary>Source SHA-256</summary><code>{escape(sha)}</code></details></section>
      <section><h2>What’s in the library</h2><p>{book_count} parvas, {chapter_count:,} direct chapter divisions and {line_count:,} Sanskrit line groups. The Gītā index links to chapters already included in those counts.</p></section>
      <section><h2>English and transliteration</h2><p>There are {draft_count:,} English study drafts in this build. No independent editorial approval is recorded. Mahābhārata transliteration is preserved from its source-linked translation records.</p></section></div>'''
