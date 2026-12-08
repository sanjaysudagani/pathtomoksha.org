"""Build the supplied Purāṇa sources and translation manuscripts for the public site.

Source fidelity and completeness are reported explicitly on every collection.
Only Mahābhārata passage drafts that pass the pinned-edition locator checks are
attached to the regular verse reader; every supplied batch remains downloadable.
"""
from collections import Counter, defaultdict
from hashlib import sha256
from html import escape
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile
import gzip
import shutil

from pending_epics import GARUDA_NOTES
from sarit import HASH as SARIT_HASH, PARVAS

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ROOT / 'content/packages'
PURANA_PACKAGE = PACKAGES / 'puranas-source-input.zip'
PURANA_PACKAGE_SHA256 = PACKAGES / 'puranas-source-input.sha256'
EPICS_PACKAGE = PACKAGES / 'epics-reading-input.zip'
MAHABHARATA_PACKAGE = PACKAGES / 'mahabharata-import-manifest.json.gz'
MAHABHARATA_COMPLETE_PACKAGE = PACKAGES / 'mahabharata-complete-translation.json.gz'
MAHABHARATA_BATCHES = PACKAGES / 'mahabharata-source-batches.zip'
MAHABHARATA_BATCH_SHA256 = PACKAGES / 'mahabharata-source-batches.sha256'
PURANA_BASE = 'puranas'
GARUDA_BASE = 'garuda-purana'
MAHAPURANA_ORDER = (
    'brahma', 'padma', 'vishnu', 'shiva', 'bhagavata', 'narada', 'markandeya', 'agni',
    'bhavishya', 'brahmavaivarta', 'linga', 'varaha', 'skanda', 'vamana', 'kurma', 'matsya',
    'garuda', 'brahmanda',
)


def digest(data):
    return sha256(data).hexdigest()


def lines(value):
    return '<br>'.join(escape(part) for part in value.decode('utf-8').splitlines())


def build_puranas(page):
    # Import lazily: pending_puranas uses the private review page writer, which
    # imports build.document. Keeping that dependency out of module import avoids
    # a build.py <-> public_collections import cycle.
    from pending_puranas import NAMES as PURANA_NAMES, CATEGORIES, range_label, checked_records
    if not PURANA_PACKAGE.is_file():
        raise ValueError(f'Missing source package: {PURANA_PACKAGE}')
    package_bytes = PURANA_PACKAGE.read_bytes()
    if PURANA_PACKAGE_SHA256.is_file() and digest(package_bytes) != PURANA_PACKAGE_SHA256.read_text().split()[0]:
        raise ValueError('Purāṇa source package checksum mismatch')
    with ZipFile(BytesIO(package_bytes)) as package:
        manifest = json.loads(package.read('manifest.json'))
        record_index_data = package.read('record-index.json')
        records = json.loads(record_index_data)
        corpus_data = package.read('path-to-moksha-sanskrit-v7.zip')
        handouts_data = package.read('18-purana-translation-handouts.zip')
    if manifest.get('publication_ready') is not False or manifest.get('records') != len(records):
        raise ValueError('Purāṇa source package manifest is inconsistent')
    if digest(record_index_data) != manifest['record_index_sha256']:
        raise ValueError('Purāṇa source record index checksum mismatch')
    with ZipFile(BytesIO(corpus_data)) as corpus, ZipFile(BytesIO(handouts_data)) as handouts:
        checked = checked_records(corpus)
        if len(checked) != len(records) or {r['revision'] for r in checked} != {r['revision'] for r in records}:
            raise ValueError('Purāṇa source records do not match their index')
        groups = defaultdict(list)
        for row in records:
            if row['purana'] not in PURANA_NAMES:
                raise ValueError(f'Unknown Purāṇa collection: {row["purana"]}')
            raw = corpus.read(row['text_path'])
            if digest(raw) != row['text_sha256']:
                raise ValueError(f'Purāṇa source text checksum mismatch: {row["text_path"]}')
            groups[row['purana']].append(row)

        collection_links = {}
        for key, name in PURANA_NAMES.items():
            info = manifest['collections'][key]
            rows = groups[key]
            rows.sort(key=lambda row: (row['section'], row['range'] is None, row['range'] or [], row['revision']))
            route = f'{PURANA_BASE}/{key}'
            collection_links[key] = (
                f'<li><a href="/{route}/"><span class="parva-number">{{number}}</span>'
                f'<span><strong>{escape(name)} Purāṇa</strong><small>{info["records"]:,} Sanskrit source records</small></span>'
                '<span class="item-arrow" aria-hidden="true">→</span></a></li>')
            sections = defaultdict(list)
            for row in rows:
                sections[row['section']].append(row)
            record_items = []
            for section, section_rows in sections.items():
                section_items = []
                for index, row in enumerate(section_rows):
                    record = f'{row["revision"]}'
                    record_path = f'{route}/{record}'
                    source = json.loads(corpus.read(row['json_path']))['source']
                    raw = corpus.read(row['text_path'])
                    title = f'{name} Purāṇa · {range_label(row["range"])}'
                    if key == 'markandeya':
                        title += ' · Sanskrit source record'
                    flags = ''.join(f'<li>{escape(flag)}</li>' for flag in source.get('review_flags', []))
                    warning = (f'<p class="reader-note">This source record has {row["sequence_warning_count"]} sequence warning(s).</p>'
                               if row['sequence_warning_count'] else '')
                    if flags:
                        warning += f'<ul class="source-flags">{flags}</ul>'
                    neighbors = []
                    if index:
                        neighbors.append(f'<a rel="prev" href="/{route}/{section_rows[index-1]["revision"]}/">← Previous source record</a>')
                    if index + 1 < len(section_rows):
                        neighbors.append(f'<a rel="next" href="/{route}/{section_rows[index+1]["revision"]}/">Next source record →</a>')
                    nav = '<nav class="pager" aria-label="Adjacent source records">' + ' '.join(neighbors) + '</nav>' if neighbors else ''
                    body = (
                        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="/puranas/">Purāṇa sources</a> / '
                        f'<a href="/{route}/">{escape(name)} Purāṇa</a> / {escape(range_label(row["range"]))}</nav>'
                        f'<div class="page-intro purana-record-intro"><p class="eyebrow">Sanskrit source record · {escape(CATEGORIES[row["category"]])}</p>'
                        f'<h1>{escape(title)}</h1><p>{row["numbered_blocks"]:,} numbered block candidates · '
                        f'{row["section"]} · revision {escape(record)}</p></div>'
                        + ('<p class="markandeya-translation-cta"><a class="primary" href="/puranas/markandeya/translation/">Read the English first-pass translation →</a></p>'
                           if key == 'markandeya' else '') +
                        '<div class="edition-panel"><p>This is a source-witness segment from the supplied Wikisource corpus. '
                        'It has not been independently collated or certified as a complete Purāṇa edition. Chapter numbering and '
                        'sequence may differ among witnesses.</p>'
                        f'<p><a href="{escape(row["source_url"], quote=True)}">Open this source revision</a> · '
                        '<a rel="license" href="https://creativecommons.org/licenses/by-sa/4.0/">Wikisource reuse terms</a></p></div>'
                        + warning + nav +
                        f'<article class="ramayana-passage purana-source-text"><small>{escape(source["title"])} · {escape(record)}</small>'
                        f'<div class="ramayana-layer ramayana-layer--sa" lang="sa">{lines(raw)}</div></article>'
                        + nav + '<p class="reader-provenance">Source revision and checksum retained in the collection index.</p>')
                    page(record_path, title, body)
                    section_items.append(f'<li><a href="/{record_path}/"><span><strong>{escape(range_label(row["range"]))}</strong>'
                                         f'<small>{row["numbered_blocks"]:,} numbered blocks · {escape(record)}</small></span>'
                                         '<span class="item-arrow" aria-hidden="true">→</span></a></li>')
                record_items.append(f'<section class="section-block"><div class="section-title"><div><p class="eyebrow">Source section</p>'
                                    f'<h2 lang="sa">{escape(section)}</h2></div><p>{len(section_rows)} source records</p></div>'
                                    f'<ol class="chapter-grid {"markandeya-list" if key == "markandeya" else "ramayana-sarga-list"}" role="list">{"".join(section_items)}</ol></section>')
            handout_name = f'{info["handout"]}'
            handout = handouts.read(handout_name)
            # Keep assignments readable while making clear that they are not translations.
            assignment_route = f'{route}/translation-assignment'
            assignment_body = (f'<nav class="crumbs" aria-label="Breadcrumb"><a href="/puranas/">Purāṇa sources</a> / '
                               f'<a href="/{route}/">{escape(name)} Purāṇa</a></nav>'
                               f'<div class="page-intro"><p class="eyebrow">Translation assignment</p>'
                               f'<h1>{escape(name)} Purāṇa</h1><p>This file is a translation assignment, not a completed translation.</p></div>'
                               f'<pre class="source-batch">{escape(handout.decode("utf-8"))}</pre>')
            page(assignment_route, f'{name} Purāṇa · translation assignment', assignment_body)
            assignment_link = f'<p><a href="/{assignment_route}/">Read the translation assignment</a>. It is not a completed translation.</p>'
            translation_link = ('<p class="markandeya-translation-cta"><a class="primary" href="/puranas/markandeya/translation/">Read the English first-pass translation →</a></p>'
                                if key == 'markandeya' else '')
            body = (f'<nav class="crumbs" aria-label="Breadcrumb"><a href="/puranas/">Purāṇa sources</a> / {escape(name)} Purāṇa</nav>'
                    f'<div class="page-intro"><p class="eyebrow">Sanskrit source inventory</p><h1>{escape(name)} Purāṇa</h1>'
                    f'<p>{info["records"]:,} indexed source records · {info["numbered_block_candidates"]:,} numbered block candidates · '
                    f'{info["sections"]} source sections.</p></div>'
                    '<div class="edition-panel"><p>This collection is a retrieved source corpus, not a certified complete edition. '
                    'The Sanskrit records are displayed in their source order and each record links to its source revision. '
                    'A translation assignment is available; no English translation is included in this corpus.</p>'
                    '<p>Wikisource source text is distributed under CC BY-SA terms. See each source revision for contributor attribution and the exact license notice.</p>'
                    + translation_link + assignment_link + '</div>' + ''.join(record_items))
            page(route, f'{name} Purāṇa Sanskrit sources', body)

    title = 'The eighteen Mahāpurāṇas'
    collection_links['garuda'] = (
        '<li><a href="/garuda-purana/"><span class="parva-number">17</span>'
        '<span><strong>Garuḍa Purāṇa</strong><small>Complete supplied first-pass English translation · 318 chapters</small></span>'
        '<span class="item-arrow" aria-hidden="true">→</span></a></li>')
    missing = set(MAHAPURANA_ORDER) - set(collection_links)
    if missing:
        raise ValueError(f'Missing Mahāpurāṇa catalog entries: {sorted(missing)}')
    canonical_links = ''.join(collection_links[key].format(number=f'{index:02}')
                              for index, key in enumerate(MAHAPURANA_ORDER, 1))
    vayu_link = collection_links['vayu'].format(number='—')
    cover_specs = (
        ('Brahma Purāṇa', 'brahma-purana', 'Divine Wisdom at Dawn'),
        ('Padma Purāṇa', 'padma-purana', 'Devotional cover'),
        ('Viṣṇu Purāṇa', 'vishnu-purana', 'Vishnu Blesses Dhruva in the Forest'),
        ('Śiva Purāṇa', 'shiva-purana', 'Shiva–Parvati Wedding in the Himalayas'),
        ('Śrīmad Bhāgavata Purāṇa', 'bhagavata-purana', 'Vishnu Rescues Gajendra'),
        ('Nārada Purāṇa', 'narada-purana', 'Devotional Riverbank Gathering'),
        ('Mārkaṇḍeya Purāṇa', 'markandeya-purana', 'Durga’s Divine Assembly'),
        ('Agni Purāṇa', 'agni-purana', 'A Divine Forest Assembly'),
        ('Bhaviṣya Purāṇa', 'bhavishya-purana', 'Sūrya’s Celestial Chariot'),
        ('Brahmavaivarta Purāṇa', 'brahmavaivarta-purana', 'Krishna and Radha in Paradise'),
        ('Liṅga Purāṇa', 'linga-purana', 'Shiva’s Cosmic Flame and Ocean Depths'),
        ('Varāha Purāṇa', 'varaha-purana', 'Earth Rises from the Ocean'),
        ('Skanda Purāṇa', 'skanda-purana', 'Sacred Abhisheka by the Lotus Lake'),
        ('Vāmana Purāṇa', 'vamana-purana', 'Mahābalī’s Sacred Offering'),
        ('Kūrma Purāṇa', 'kurma-purana', 'Cosmic Churning'),
        ('Matsya Purāṇa', 'matsya-purana', 'Divine Ark of Preservation'),
        ('Garuḍa Purāṇa', 'garuda-purana', 'Divine Court'),
        ('Brahmāṇḍa Purāṇa', 'brahmanda-purana', 'Lalita’s Radiant Himalayan Yajna'),
    )
    cover_cards = ''.join(
        f'<li><article class="purana-cover-card"><img src="/optimized/images/covers/{slug}-240.webp" srcset="/optimized/images/covers/{slug}-240.webp 240w, /optimized/images/covers/{slug}-400.webp 400w" sizes="(max-width: 700px) 44vw, (max-width: 1024px) 22vw, 190px" width="1024" height="1536" loading="lazy" decoding="async" alt="Illustrated cover of {escape(name)}: {escape(scene)}">'
        f'<h3>{escape(name)}</h3></article></li>' for name, slug, scene in cover_specs)
    cover_gallery = ('<section class="section-block purana-cover-gallery" aria-labelledby="purana-covers-title">'
                     '<div class="section-title"><div><p class="eyebrow">Cover artwork</p><h2 id="purana-covers-title">The Purāṇas</h2></div>'
                     '<p>Illustrated covers for all eighteen Mahāpurāṇas.</p></div>'
                     f'<ul class="purana-cover-grid" role="list">{cover_cards}</ul></section>')
    body = (f'<div class="page-intro"><p class="eyebrow">18 Mahāpurāṇas</p><h1>The eighteen Mahāpurāṇas</h1>'
            f'<p>Browse the traditional eighteen-title collection, including Garuḍa Purāṇa. The supplied Sanskrit source archive has '
            f'{manifest["records"]:,} indexed records and {manifest["numbered_block_candidates"]:,} candidate numbered blocks across its 17 other Purāṇas and a separately listed Vāyu Purāṇa.</p>'
            '</div><div class="edition-panel"><p>The source archive is unverified; its Sanskrit records are not certified as complete or independently collated. '
            'Garuḍa Purāṇa has a separate supplied first-pass English translation. The other listed source collections have translation assignments, not completed translations.</p>'
            '<p>Each source page links to its revision and reuse terms. Source-record counts describe the supplied archive, not canonical verse totals.</p></div>'
            '<section class="section-block" aria-labelledby="mahapurana-list"><div class="section-title"><div><p class="eyebrow">Canonical collection</p>'
            f'<h2 id="mahapurana-list">18 Mahāpurāṇas</h2></div><p>Garuḍa Purāṇa is included here.</p></div>'
            f'<ol class="parva-grid ramayana-kanda-list" role="list">{canonical_links}</ol></section>'
            '<section class="section-block" aria-labelledby="vayu-list"><div class="section-title"><div><p class="eyebrow">Additional source collection</p>'
            f'<h2 id="vayu-list">Vāyu Purāṇa</h2></div><p>Listed separately from the eighteen.</p></div>'
            f'<ol class="parva-grid ramayana-kanda-list" role="list">{vayu_link}</ol></section>' + cover_gallery)
    page(PURANA_BASE, title, body)
    return {'collections': len(PURANA_NAMES), 'records': manifest['records'],
            'numbered_block_candidates': manifest['numbered_block_candidates']}


def build_garuda(page):
    if not EPICS_PACKAGE.is_file():
        raise ValueError(f'Missing epic translation package: {EPICS_PACKAGE}')
    with ZipFile(EPICS_PACKAGE) as package:
        manifest = json.loads(package.read('manifest.json'))
        if manifest.get('format') != 1:
            raise ValueError('Unsupported epic reading manifest')
        readings_name = manifest['readings']
        if not re.fullmatch(r'readings/[a-f0-9]{64}\.zip', readings_name):
            raise ValueError('Unexpected epic reading archive path')
        readings_data = package.read(readings_name)
    if sha256(readings_data).hexdigest() != Path(readings_name).stem:
        raise ValueError('Garuḍa reading archive checksum mismatch')
    work = manifest['collections']['garuda']
    books = work['books']
    slugs = ('acara', 'preta', 'brahma')
    with ZipFile(BytesIO(readings_data)) as readings:
        book_links, chapter_total, unit_total = [], 0, 0
        for book, slug in zip(books, slugs):
            number, book_title = int(book['number']), book['title']
            book_route = f'{GARUDA_BASE}/{slug}'
            chapter_links = []
            for position, chapter in enumerate(book['chapters']):
                chapter_number = int(chapter['number'])
                member = f'garuda/{number}/{chapter_number}.json'
                raw = readings.read(member)
                if digest(raw) != chapter['sha256']:
                    raise ValueError(f'Garuḍa chapter checksum mismatch: {member}')
                entries = json.loads(raw)
                if len(entries) != chapter['units']:
                    raise ValueError(f'Garuḍa chapter count mismatch: {member}')
                chapter_route = f'{book_route}/chapter-{chapter_number:03d}'
                previous = (f'<a rel="prev" href="/{book_route}/chapter-{chapter_number-1:03d}/">← Previous chapter</a>'
                            if position else '')
                following = (f'<a rel="next" href="/{book_route}/chapter-{int(book["chapters"][position+1]["number"]):03d}/">Next chapter →</a>'
                             if position + 1 < len(book['chapters']) else '')
                pager = '<nav class="pager" aria-label="Chapter navigation">' + previous + f'<a href="/{book_route}/">{escape(book_title)}</a>' + following + '</nav>'
                note = GARUDA_NOTES.get((number, chapter_number))
                passages = []
                for entry in entries:
                    glosses = re.sub(r'\*([^*\n]+)\*(?=\s*[—–])', r'\1', entry['glosses'])
                    gloss_items = '<p>' + escape(glosses) + '</p>' if glosses else ''
                    markers = ', '.join(escape(item) for item in entry.get('source_markers', []))
                    passages.append(
                        f'<article class="ramayana-passage" id="{escape(entry["locator"], quote=True)}">'
                        f'<small>{escape(entry["locator"])} · {escape(entry["kind"])}</small>'
                        f'<div class="ramayana-layer ramayana-layer--sa" lang="sa">{lines(entry["source"].encode())}</div>'
                        f'<div class="ramayana-layer ramayana-layer--iast" lang="sa-Latn"><p>{lines(entry["iast"].encode())}</p></div>'
                        f'<section class="ramayana-layer ramayana-layer--glosses"><h3>Selected word meanings</h3>{gloss_items}</section>'
                        f'<section class="ramayana-layer ramayana-layer--english"><h3>English · first-pass draft</h3><p>{escape(entry["english"])}</p></section>'
                        + (f'<small>Source markers: {markers}</small>' if markers else '') + '</article>')
                controls = ('<fieldset class="layers"><legend>Show reading layers</legend>'
                            '<label><input id="show-sa" type="checkbox"> Sanskrit</label>'
                            '<label><input id="show-iast" type="checkbox"> IAST transliteration</label>'
                            '<label><input id="show-glosses" type="checkbox"> Word meanings</label>'
                            '<label><input id="show-english" type="checkbox" checked> English translation</label>'
                            '</fieldset><p class="reader-layer-status" role="status" aria-live="polite"></p>')
                body = (f'<nav class="crumbs" aria-label="Breadcrumb"><a href="/">Library</a> / '
                        f'<a href="/{GARUDA_BASE}/">Garuḍa Purāṇa</a> / <a href="/{book_route}/">{escape(book_title)}</a></nav>'
                        f'<div class="reader-title"><p class="eyebrow">Garuḍa Purāṇa · first-pass translation</p>'
                        f'<h1>{escape(book_title)} · Chapter {chapter_number}</h1>'
                        '<p class="reader-note">First-pass translation draft · specialist review pending.</p></div>'
                        + (f'<div class="edition-panel"><p>{escape(note)}</p></div>' if note else '')
                        + controls + pager + '<div class="reading-text ramayana-text">' + ''.join(passages) + '</div>' + pager
                        + '<footer class="reader-provenance"><p>Source notes: ' + escape(work['source']) + '</p>'
                        '<p>First-pass work has not undergone independent specialist proofreading. Source numbering irregularities are retained.</p></footer>')
                page(chapter_route, f'Garuḍa Purāṇa · {book_title} · Chapter {chapter_number}',
                     f'<div class="ramayana-reader">{body}</div>')
                chapter_links.append(f'<li><a href="/{chapter_route}/"><span><strong>Chapter {chapter_number}</strong>'
                                     f'<small>{len(entries):,} translated units</small></span><span class="item-arrow" aria-hidden="true">→</span></a></li>')
                chapter_total += 1
                unit_total += len(entries)
            book_body = (f'<nav class="crumbs" aria-label="Breadcrumb"><a href="/">Library</a> / '
                         f'<a href="/{GARUDA_BASE}/">Garuḍa Purāṇa</a></nav>'
                         f'<div class="page-intro"><p class="eyebrow">Book {number} · three-section compilation</p>'
                         f'<h1>{escape(book_title)}</h1><p>{len(chapter_links)} chapter labels · {sum(c["units"] for c in book["chapters"]):,} translated units.</p></div>'
                         '<div class="edition-panel"><p>First-pass English translation with selected word meanings. Independent specialist review is pending.</p>'
                         f'<p>{escape(work["source"])}</p></div>'
                         f'<ol class="chapter-grid ramayana-sarga-list" role="list">{"".join(chapter_links)}</ol>')
            page(book_route, f'Garuḍa Purāṇa · {book_title}', book_body)
            book_links.append(f'<li><a href="/{book_route}/"><span class="parva-number">{number:02}</span><span><strong>{escape(book_title)}</strong>'
                              f'<small>{len(book["chapters"])} chapters · {sum(c["units"] for c in book["chapters"]):,} units</small>'
                              '</span><span class="item-arrow" aria-hidden="true">→</span></a></li>')
        top_body = (f'<div class="page-intro"><p class="eyebrow">Three sections · 318 chapters</p><h1>Garuḍa Purāṇa</h1>'
                    f'<p>{chapter_total} chapter labels · {unit_total:,} translated source units.</p></div>'
                    '<div class="edition-panel"><p>Complete first-pass English draft for the supplied manuscript. Structural checks cover all units; '
                    'specialist proofreading and source-permission review remain pending. Source irregularities are retained.</p>'
                    f'<p>{escape(work["source"])}</p></div>'
                    f'<ol class="parva-grid ramayana-kanda-list" role="list">{"".join(book_links)}</ol>')
        page(GARUDA_BASE, 'Garuḍa Purāṇa · complete first-pass translation', top_body)
    return {'chapters': chapter_total, 'units': unit_total}


def build_mahabharata_translation_index(page):
    package_path = MAHABHARATA_COMPLETE_PACKAGE if MAHABHARATA_COMPLETE_PACKAGE.is_file() else MAHABHARATA_PACKAGE
    if not package_path.is_file():
        raise ValueError(f'Missing Mahābhārata translation map: {package_path}')
    with gzip.open(package_path, 'rt', encoding='utf-8') as stream:
        manifest = json.load(stream)
    if manifest.get('source_sha256') != SARIT_HASH:
        raise ValueError('Mahābhārata translations target a different source edition')
    entries = manifest['entries']
    if len({entry['unit_id'] for entry in entries}) != len(entries):
        raise ValueError('Duplicate accepted Mahābhārata translation locator')
    by_book = Counter(entry['book'] for entry in entries)
    complete = manifest.get('schema_version') == 2
    if complete:
        if manifest.get('review_status') != 'first-pass; unreviewed':
            raise ValueError('Mahābhārata translation review status is missing or inconsistent')
        required = ('source', 'iast', 'synonyms', 'english', 'source_sha256')
        if (len(entries) != manifest.get('applicable_units') or len(by_book) != 18
                or any(not all(isinstance(entry.get(field), str) and entry[field].strip() for field in required)
                       for entry in entries)):
            raise ValueError('Complete Mahābhārata package coverage is inconsistent')
    else:
        report = manifest['report']
        excluded = report['excluded_by_reason']
    held_out = 0 if complete else sum(excluded.values())
    coverage_note = (
        'The completed source-linked package includes all applicable translated units in the assembled corpus.'
        if complete else
        'Only passages that matched a source locator, Sanskrit text and edition fingerprint are shown in the chapter readers.'
    )
    held_out_note = (f'{held_out:,} source entries were held out of this mapped view by the validation rules. '
                     if held_out else '')
    page('mahabharata/translations', 'Mahābhārata · English draft coverage',
         '<div class="page-intro"><p class="eyebrow">Reading coverage · first-pass English</p>'
         '<h1>Mahābhārata translations</h1>'
         f'<p>{len(entries):,} passage translations are mapped to the pinned Kumbhakonam Sanskrit edition across '
         f'{len(by_book)} of 18 parvas.</p></div>'
         '<div class="edition-panel"><p>These are first-pass, unreviewed translations with contextual word meanings. '
         f'{coverage_note} {held_out_note}'
         'The supplied translation batches and checkpoints are preserved in the source download.</p>'
         '<p><a href="/downloads/mahabharata-source-batches.zip" download>Download all supplied translation batches</a></p>'
         '<p>Sanskrit source: SARIT / Sansknet, Southern Kumbhakonam edition, CC BY-SA 3.0. '
         'English translations were supplied by the project owner.</p></div>'
         '<ol class="parva-grid ramayana-kanda-list" role="list">' + ''.join(
             f'<li><a href="/mahabharata/sarit/{number}/"><span class="parva-number">{number:02}</span>'
             f'<span><strong>{escape(PARVAS[number-1])} Parva</strong><small>{by_book.get(number, 0):,} mapped translation passages</small></span>'
             '<span class="item-arrow" aria-hidden="true">→</span></a></li>' for number in range(1, 19)) + '</ol>')
    return entries


def install_downloads(destination):
    destination.mkdir(parents=True, exist_ok=True)
    if not MAHABHARATA_BATCHES.is_file():
        raise ValueError(f'Missing Mahābhārata source batches: {MAHABHARATA_BATCHES}')
    data = MAHABHARATA_BATCHES.read_bytes()
    if MAHABHARATA_BATCH_SHA256.is_file() and digest(data) != MAHABHARATA_BATCH_SHA256.read_text().split()[0]:
        raise ValueError('Mahābhārata source-batch archive checksum mismatch')
    (destination / 'mahabharata-source-batches.zip').write_bytes(data)
