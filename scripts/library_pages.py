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
    ('upapuranas', 'Upapurāṇas', 'उपपुराणानि', '18 minor Purāṇas'),
    ('upanishads', 'Upaniṣads', 'उपनिषदः', 'Teachings on the self, reality and liberation'),
    ('vedas', 'Vedas', 'वेदाः', 'Hymns, ritual, chant and sacred knowledge'),
)
GITA_THEMES = (
    'Arjuna’s dilemma', 'The self and steady wisdom', 'Action without attachment',
    'Knowledge and action', 'Renunciation and action', 'The practice of meditation',
    'Knowledge of the divine', 'Remembering the imperishable', 'The hidden teaching',
    'Manifestations of the divine', 'The universal form', 'The way of devotion',
    'The field and its knower', 'The three qualities', 'The supreme person',
    'Divine and harmful tendencies', 'Three kinds of faith', 'Freedom and surrender',
)

def optimized_image_path(image, size):
    source = Path(image).with_suffix('').as_posix().lstrip('/')
    return f'/optimized/images/{source}-{size}.webp'


def collection_cards():
    available = ''.join(
        f'<li><a class="book" href="{url}"><span class="book-art"><img src="{optimized_image_path(image, 240)}" width="{width}" height="{height}" '
        f'srcset="{optimized_image_path(image, 240)} 240w, {optimized_image_path(image, 400)} 400w" sizes="(max-width: 700px) 45vw, 200px" '
        f'loading="lazy" decoding="async" alt=""></span><span class="book-copy">'
        f'<span class="book-meta">{escape(meta)}</span><span class="book-title">{escape(title)}</span>'
        f'<span class="book-sanskrit" lang="sa">{escape(script)}</span>'
        f'<span class="book-summary">{escape(summary)}</span><span class="book-cta">Open text '
        f'<span aria-hidden="true">→</span></span><span class="status status--readable">{escape(count)}</span>'
        '</span></a></li>'
        for _, title, script, image, width, height, meta, summary, count, url in WORKS
    )
    return ramayana_home_card() + available


def ramayana_home_card():
    return (f'<li><a class="book book--ramayana" href="/ramayana/"><span class="book-art">'
            '<img src="/optimized/images/covers/valmiki-ramayana-240.webp" width="1024" height="1536" srcset="/optimized/images/covers/valmiki-ramayana-240.webp 240w, /optimized/images/covers/valmiki-ramayana-400.webp 400w" sizes="(max-width: 700px) 45vw, 200px" fetchpriority="high" decoding="async" alt="">'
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
      <div class="section-title"><div><p class="eyebrow">The two Itihāsas</p><h2 id="catalog-title">Itihāsas</h2></div>
      <p>Epic histories exploring dharma, devotion, kinship and the choices that shape a life.</p></div>
      <div class="books"><section class="books-available" aria-labelledby="available-title"><h3 class="shelf-label" id="available-title">Available to read</h3>
      <ul class="book-grid" role="list">{collection_cards()}</ul></section></div></section>'''


MAHAPURANA_COVERS = (
    ('Brahma Purāṇa', 'brahma-purana', 'ब्रह्मपुराणम्', 'Creation, sacred geography and pilgrimage.', 'brahma'),
    ('Padma Purāṇa', 'padma-purana', 'पद्मपुराणम्', 'Devotion, sacred places and pilgrimage.', 'padma'),
    ('Viṣṇu Purāṇa', 'vishnu-purana', 'विष्णुपुराणम्', 'Avatars, cosmic cycles and lineages.', 'vishnu'),
    ('Śiva Purāṇa', 'shiva-purana', 'शिवपुराणम्', 'Śiva’s glory, sacred places and devotion.', 'shiva'),
    ('Śrīmad Bhāgavata Purāṇa', 'bhagavata-purana', 'श्रीमद्भागवतपुराणम्', 'Kṛṣṇa’s stories and devotion.', 'bhagavata'),
    ('Nārada Purāṇa', 'narada-purana', 'नारदपुराणम्', 'Worship, devotion and observances.', 'narada'),
    ('Mārkaṇḍeya Purāṇa', 'markandeya-purana', 'मार्कण्डेयपुराणम्', 'Devī Māhātmya and cosmic cycles.', 'markandeya'),
    ('Agni Purāṇa', 'agni-purana', 'अग्निपुराणम्', 'Ritual, ethics, arts and knowledge.', 'agni'),
    ('Bhaviṣya Purāṇa', 'bhavishya-purana', 'भविष्यपुराणम्', 'Observances, dynasties and future ages.', 'bhavishya'),
    ('Brahmavaivarta Purāṇa', 'brahmavaivarta-purana', 'ब्रह्मवैवर्तपुराणम्', 'Creation, Kṛṣṇa and Rādhā.', 'brahmavaivarta'),
    ('Liṅga Purāṇa', 'linga-purana', 'लिङ्गपुराणम्', 'Śiva, liṅga and cosmic creation.', 'linga'),
    ('Varāha Purāṇa', 'varaha-purana', 'वराहपुराणम्', 'Varāha’s story and sacred places.', 'varaha'),
    ('Skanda Purāṇa', 'skanda-purana', 'स्कन्दपुराणम्', 'Skanda’s legends and pilgrimage.', 'skanda'),
    ('Vāmana Purāṇa', 'vamana-purana', 'वामनपुराणम्', 'Vāmana’s story and Śiva traditions.', 'vamana'),
    ('Kūrma Purāṇa', 'kurma-purana', 'कूर्मपुराणम्', 'Kūrma’s incarnation, yoga and teachings.', 'kurma'),
    ('Matsya Purāṇa', 'matsya-purana', 'मत्स्यपुराणम्', 'Matsya, renewal and the flood.', 'matsya'),
    ('Garuḍa Purāṇa', 'garuda-purana', 'गरुडपुराणम्', 'Dharma, the soul’s journey after death.', 'garuda'),
    ('Brahmāṇḍa Purāṇa', 'brahmanda-purana', 'ब्रह्माण्डपुराणम्', 'Cosmology, creation and Lalitā.', 'brahmanda'),
)


def mahapurana_gallery():
    cards = []
    for number, (name, slug, script, summary, route) in enumerate(MAHAPURANA_COVERS, 1):
        url = {'garuda': '/garuda-purana/', 'skanda': '/puranas/skanda/'}.get(route, f'/puranas/{route}/')
        action = {'garuda': 'Begin reading'}.get(route, 'Explore text')
        image = f'/optimized/images/covers/{slug}'
        status = f'{number:02} of 18'
        cards.append(
            f'<li class="purana-cover-card"><a class="book" href="{url}">'
            f'<span class="book-art"><img src="{image}-240.webp" width="240" height="360" '
            f'srcset="{image}-240.webp 240w, {image}-400.webp 400w" sizes="134px" loading="lazy" alt=""></span>'
            f'<span class="book-copy"><span class="book-meta">Mahāpurāṇa</span>'
            f'<span class="book-title">{escape(name)}</span><span class="book-sanskrit" lang="sa">{script}</span>'
            f'<span class="book-summary">{escape(summary)}</span>'
            f'<span class="book-cta">{action} →</span> <span class="status">{status}</span></span></a></li>')
    return ('<section class="shelf-section purana-cover-gallery" id="mahapuranas" aria-labelledby="mahapurana-title">'
            '<div class="section-title"><div><p class="eyebrow">Purāṇas</p>'
            '<h2 id="mahapurana-title">The 18 Mahāpurāṇas</h2></div>'
            '<p>Creation, devotion and pilgrimage. <a href="/puranas/">Browse all sources →</a></p></div>'
            '<div class="books-available"><h3 class="shelf-label">Explore the collection</h3>'
            f'<ul class="book-grid" role="list">{"".join(cards)}</ul></div></section>')


def planned_collections():
    planned = ''
    for theme, title, script, meta in ROADMAP:
        active = theme in ('upanishads', 'vedas')
        entry = (f'<span class="roadmap-script" lang="sa">{escape(script)}</span>'
                 f'<h3 class="book-title">{escape(title)}</h3><span class="book-meta">{escape(meta)}</span>'
                 f'<span class="status">{"Explore" if active else "Planned"}</span>')
        if active:
            planned += (f'<li class="roadmap-entry roadmap-entry--{theme}"><a class="book" href="/{theme}/">'
                        + entry + '<span class="book-cta">Explore the collection →</span></a></li>')
        else:
            planned += f'<li class="roadmap-entry roadmap-entry--{theme}"><article class="book">{entry}</article></li>'
    return f'''<section class="roadmap" aria-labelledby="planned-title" id="later-collections">
      <div class="section-title"><div><p class="eyebrow">The wider canon</p><h2 id="planned-title">Upapurāṇas, Upaniṣads &amp; Vedas</h2></div>
      <p>Continue from the Purāṇas into the shorter Purāṇa traditions, philosophical teachings and Vedic collections.</p></div>
      <section class="books-planned" aria-label="Other collections"><ul class="book-grid" role="list">{planned}</ul></section></section>'''


def works_in_progress_page():
    return '''<nav class="crumbs" aria-label="Breadcrumb"><a href="/#library">Library</a><span aria-hidden="true">/</span>
      <span aria-current="page">Works in progress</span></nav>
      <section class="page-intro"><p class="eyebrow">Research, source work &amp; review</p>
      <h1>Works in progress</h1><p>Some collections offer Sanskrit alone. Others include English drafts awaiting independent review. Public source records and first-pass translations are identified separately in the library.</p>
      <p class="progress-notice"><strong>Reading status:</strong> all seven Rāmāyaṇa kāṇḍas are available with independently selectable Sanskrit, Roman transliteration, word meanings and English. The English is a first-pass draft; the supplied Sanskrit transcription has not been independently corrected.</p></section>
      <section class="section-block progress-projects" aria-labelledby="progress-projects-title"><h2 id="progress-projects-title">Available editions</h2>
      <article class="progress-project"><p class="eyebrow">Purāṇa · Source inventory</p><h3>Mahāpurāṇas</h3>
      <p>The source catalogue follows individual Wikisource revisions. Chapter divisions and numbering may vary between editions. See each passage for its source and any notes on sequence.</p>
      <p><a href="/puranas/">Browse the Purāṇa Sanskrit source records →</a></p><p><span class="status">Source corpus · not a certified complete edition</span></p></article>
      <article class="progress-project"><p class="eyebrow">Itihāsa · English translation</p><h3>Mahābhārata</h3>
      <p>The complete first-pass English draft and contextual word meanings cover all 109,105 Sanskrit-bearing source units across all eighteen parvas. Two English editorial annotations remain preserved in their original source text.</p>
      <p><a href="/mahabharata/translations/">See translation coverage →</a></p><p><span class="status">First-pass draft · specialist review pending</span></p></article>
      </section>
      <section class="edition-panel progress-method"><p class="eyebrow">How to read these counts</p><h2>How to interpret coverage</h2>
      <p>The counts describe available material. They do not establish the completeness or accuracy of an edition. The Rāmāyaṇa and Garuḍa Purāṇa English translations are first-pass drafts; source text and independent review status remain separate.</p>
      <a href="/sources/">Read the library’s source and verification notes →</a></section>'''


def epic_index(parvas):
    if not parvas:
        return ''
    cards = ''.join(f'<li><a href="{escape(url, quote=True)}"><span class="parva-number">{number:02}</span>'
                    f'<span>{escape(name)} Parva</span><span aria-hidden="true">→</span></a></li>' for number, name, url in parvas)
    return f'''<section class="quick-index" aria-labelledby="epic-index-title">
      <div class="section-title"><div><p class="eyebrow">Inside the epic</p><h2 id="epic-index-title">Find a parva</h2></div>
      <p>Eighteen books, in the order they appear in the Kumbhakonam edition.</p></div>
      <details><summary>Browse all {len(parvas)} parvas <span aria-hidden="true">+</span></summary>
      <ol class="quick-parvas" role="list">{cards}</ol></details></section>'''


def home(book_count, chapter_count, line_count, *, parvas=()):
    return f'''<section class="page-intro library-heading" aria-labelledby="library-hero-heading" id="library-top" tabindex="-1">
      <h1 id="library-hero-heading">Explore the scriptures</h1>
      <p>Read Sanskrit alongside transliteration, word meanings and English study translations.</p>
      <div id="discovery"></div><script src="/titles.js" defer></script><script src="/discovery.js" defer></script>
      <nav aria-label="Collections"><a href="#library">Itihāsas</a> · <a href="#mahapuranas">18 Mahāpurāṇas</a> · <a href="#later-collections">Other collections</a></nav>
      </section>
      {shelves()}{mahapurana_gallery()}{planned_collections()}{epic_index(parvas)}
      <p id="edition-title"><a href="/sources/">Sources and editions</a> · <a href="/editorial-standards/">Editorial standards</a></p>'''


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
      <section><h2>Mahābhārata and Bhagavad Gītā</h2><p>The Southern recension’s Kumbhakonam edition is reproduced from the <a href="https://github.com/sarit/SARIT-corpus/blob/master/mahabharata-devanagari.xml">SARIT TEI transcription</a>, licensed <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a>. Shrinivasa Varakhedi led the Sansknet transcription team. Dominik Wujastyk and Patrick McAllister contributed digital conversion and TEI preparation. We adapted the layout and added Roman transliteration.</p></section>
      <section><h2>Other editions</h2><p>See the individual collections for source witnesses and available reading layers. <a href="/ramayana/">Rāmāyaṇa</a> and <a href="/garuda-purana/">Garuḍa Purāṇa</a> include first-pass translations. Coverage varies across the <a href="/puranas/">Purāṇas</a>, <a href="/upanishads/">Upaniṣads</a> and <a href="/vedas/">Vedas</a>.</p><p>English drafts include AI assistance. See our <a href="/translation-method/">translation methodology</a> and <a href="/editorial-standards/">review standards</a>.</p></section>
      <section><h2>Textual verification</h2><p>We verify the transcription against a pinned hash and compare Sanskrit line groups in order. Independent collation with a separate witness is still pending.</p><details><summary>Source SHA-256</summary><code>{escape(sha)}</code></details></section>
      <section><h2>What’s in the library</h2><p>{book_count} parvas, {chapter_count:,} direct chapter divisions and {line_count:,} Sanskrit line groups. The Gītā index links to chapters already included in those counts.</p></section>
      <section><h2>English and transliteration</h2><p>There are {draft_count:,} English study drafts in the Mahābhārata. No independent editorial approval is recorded. Mahābhārata transliteration is preserved from its source-linked translation records.</p></section></div>'''
