"""Build the Mārkaṇḍeya Purāṇa first-pass translation pages."""
from collections import Counter, defaultdict
from html import escape
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile
from sarit import transliterate
from edition_notes import purana_note

ROOT = Path(__file__).resolve().parents[1]
TRANSLATION_ROOT = ROOT / 'local-translation' / 'markandeya-purana-translation'
BASE_CANDIDATES = TRANSLATION_ROOT / 'source' / 'base-numbered-candidates.jsonl'
STRUCTURAL_CANDIDATES = TRANSLATION_ROOT / 'source' / 'structural-unit-candidates.jsonl'
BATCHES = TRANSLATION_ROOT / 'translations' / 'batches'
CHAPTER_CROSSWALK = TRANSLATION_ROOT / 'source' / 'chapter-source-crosswalk.json'
SOURCE_INDEX = TRANSLATION_ROOT / 'source' / 'SOURCE_INDEX.json'
DATA_PACKAGE = ROOT / 'content' / 'packages' / 'markandeya-publication-data.zip'
DATA_PACKAGE_SHA256 = ROOT / 'content' / 'packages' / 'markandeya-publication-data.sha256'
BASE_ROUTE = 'puranas/markandeya/translation'
LICENSE_URL = 'https://creativecommons.org/licenses/by-sa/4.0/'


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def read_jsonl_bytes(data):
    return [json.loads(line) for line in data.decode('utf-8').splitlines() if line.strip()]


def load_data_files():
    if BASE_CANDIDATES.is_file() and STRUCTURAL_CANDIDATES.is_file():
        return (read_jsonl(BASE_CANDIDATES), read_jsonl(STRUCTURAL_CANDIDATES),
                [row for path in sorted(BATCHES.glob('*.jsonl'))
                 if path.name != 'alternate-witness-supplements.jsonl' for row in read_jsonl(path)],
                read_jsonl(BATCHES / 'alternate-witness-supplements.jsonl')
                if (BATCHES / 'alternate-witness-supplements.jsonl').is_file() else [],
                json.loads(CHAPTER_CROSSWALK.read_text(encoding='utf-8')),
                json.loads(SOURCE_INDEX.read_text(encoding='utf-8')))
    if not DATA_PACKAGE.is_file():
        raise ValueError(f'Missing Mārkaṇḍeya source data and publication package: {DATA_PACKAGE}')
    if DATA_PACKAGE_SHA256.is_file():
        expected_hash = DATA_PACKAGE_SHA256.read_text(encoding='utf-8').split()[0]
        if sha256(DATA_PACKAGE.read_bytes()).hexdigest() != expected_hash:
            raise ValueError('Mārkaṇḍeya publication data package checksum mismatch')
    with ZipFile(DATA_PACKAGE) as archive:
        base = read_jsonl_bytes(archive.read('source/base-numbered-candidates.jsonl'))
        structural = read_jsonl_bytes(archive.read('source/structural-unit-candidates.jsonl'))
        batches = [row for name in sorted(archive.namelist())
                   if name.startswith('translations/batches/') and name.endswith('.jsonl')
                   and name != 'translations/batches/alternate-witness-supplements.jsonl'
                   for row in read_jsonl_bytes(archive.read(name))]
        supplements = (read_jsonl_bytes(archive.read('translations/batches/alternate-witness-supplements.jsonl'))
                       if 'translations/batches/alternate-witness-supplements.jsonl' in archive.namelist() else [])
        crosswalk = json.loads(archive.read('source/chapter-source-crosswalk.json'))
        source_index = json.loads(archive.read('source/SOURCE_INDEX.json'))
    return base, structural, batches, supplements, crosswalk, source_index


def html_lines(value):
    return '<br>'.join(escape(part) for part in str(value).splitlines())


def load_translation():
    base, structural, translated, supplements, crosswalk, source_index = load_data_files()
    expected = base
    for row in structural:
        local_chapter = int(row.get('source_local_chapter', row['chapter']))
        row['source_local_chapter'] = local_chapter
        row['chapter'] = row.get('target_chapter', local_chapter + 3 if local_chapter >= 91 else local_chapter)
        row['iast'] = transliterate(row['sanskrit_original'])
    expected.extend(structural)
    expected_by_id = {row['id']: row for row in expected}
    if len(expected_by_id) != len(expected):
        raise ValueError('Mārkaṇḍeya source candidate IDs are not unique')

    translated_by_id = {}
    for row in translated:
        rid = row.get('id')
        if rid in translated_by_id:
            raise ValueError(f'Duplicate Mārkaṇḍeya translation ID: {rid}')
        candidate = expected_by_id.get(rid)
        if candidate is None:
            raise ValueError(f'Translation has no selected source candidate: {rid}')
        if row.get('sanskrit_original') != candidate.get('sanskrit_original'):
            raise ValueError(f'Sanskrit source mismatch: {rid}')
        if row.get('iast') != candidate.get('iast') or not row.get('iast'):
            raise ValueError(f'IAST source mismatch or missing IAST: {rid}')
        if row.get('chapter') != candidate.get('chapter'):
            raise ValueError(f'Target chapter mismatch: {rid}: {row.get("chapter")} != {candidate.get("chapter")}')
        for field in ('source_revision', 'source_url', 'source_json_path', 'source_block_index',
                      'source_start', 'source_end', 'source_sha256', 'witness_id',
                      'source_marker', 'unit_type'):
            if row.get(field) != candidate.get(field):
                raise ValueError(f'Source provenance mismatch ({field}): {rid}')
        if row.get('source_local_chapter') not in (None, candidate.get('source_local_chapter')):
            raise ValueError(f'Source-local chapter mismatch: {rid}')
        if not isinstance(row.get('synonyms'), list) or not row['synonyms']:
            raise ValueError(f'Missing contextual synonyms: {rid}')
        if not row.get('english'):
            raise ValueError(f'Missing English translation: {rid}')
        translated_by_id[rid] = row

    missing = set(expected_by_id) - set(translated_by_id)
    extra = set(translated_by_id) - set(expected_by_id)
    if missing or extra:
        raise ValueError(f'Mārkaṇḍeya translation is incomplete: {len(missing)} missing, {len(extra)} unexpected records')
    supplement_by_id = {}
    for row in supplements:
        rid = row.get('id')
        if not rid or rid in expected_by_id or rid in translated_by_id or rid in supplement_by_id:
            raise ValueError(f'Duplicate or missing alternate-witness supplement ID: {rid}')
        if not (row.get('witness') or row.get('source_label')) or not row.get('source_url') or not row.get('source_marker'):
            raise ValueError(f'Alternate-witness supplement is missing provenance: {rid}')
        if int(row.get('chapter', 0)) not in range(1, 138):
            raise ValueError(f'Alternate-witness supplement has invalid target chapter: {rid}')
        if not all(str(row.get(field, '')).strip() for field in ('sanskrit_original', 'iast', 'english')):
            raise ValueError(f'Alternate-witness supplement is missing a translation layer: {rid}')
        if not isinstance(row.get('synonyms'), list) or not row['synonyms']:
            raise ValueError(f'Alternate-witness supplement is missing contextual synonyms: {rid}')
        row['unit_type'] = 'alternate_witness_supplement'
        supplement_by_id[rid] = row
    return expected_by_id, translated_by_id, supplement_by_id, crosswalk, source_index, len(structural)


def build_markandeya(page):
    expected_by_id, translated_by_id, supplement_by_id, crosswalk, source_index, structural_total = load_translation()
    cross_by_target = {int(row['chapter']): row for row in crosswalk['chapters']}
    if set(cross_by_target) != set(range(1, 138)):
        raise ValueError('Mārkaṇḍeya target crosswalk must cover chapters 1–137')

    by_chapter = defaultdict(list)
    for row in translated_by_id.values():
        by_chapter[int(row['chapter'])].append(row)
    for row in supplement_by_id.values():
        by_chapter[int(row['chapter'])].append(row)
    if set(by_chapter) != set(range(1, 138)):
        raise ValueError('Mārkaṇḍeya publication must contain every target chapter 1–137')
    for chapter_rows in by_chapter.values():
        chapter_rows.sort(key=lambda row: (int(row.get('source_block_index', 10**9)), int(row.get('occurrence', 1)), row['id']))

    source_status = escape(str(source_index.get('source_edition_status', 'UNVERIFIED')))
    total = len(expected_by_id) + len(supplement_by_id)
    chapter_items = []
    for chapter in range(1, 138):
        rows = by_chapter[chapter]
        special = ' · Devī Māhātmya' if 81 <= chapter <= 93 else ''
        chapter_items.append(
            f'<li><a href="/{BASE_ROUTE}/chapter-{chapter:03d}/"><span class="chapter-theme">'
            f'Chapter {chapter}{special}</span><small>{len(rows)} translated text units</small>'
            '<span class="item-arrow" aria-hidden="true">→</span></a></li>')

    index_body = (
        '<nav class="crumbs" aria-label="Breadcrumb"><a href="/">Library</a> / '
        '<a href="/puranas/">Purāṇa sources</a> / '
        '<a href="/puranas/markandeya/">Mārkaṇḍeya Purāṇa</a> / Translation</nav>'
        '<div class="page-intro"><p class="eyebrow">Complete first-pass translation · 137 target chapters</p>'
        '<h1>Mārkaṇḍeya Purāṇa</h1>'
        '<p>Read the Sanskrit, IAST transliteration, contextual word meanings and English translation together.</p></div>'
        '<div class="edition-panel"><p>This is a first-pass translation of the selected working text. '
        f'The V7 Wikisource source archive is marked {source_status}; its printed edition and recension have not been certified. '
        'Target chapters 94–137 follow the content-supported mapping from source-local chapters 91–134. '
        'Chapters 81–93 contain the Devī Māhātmya in its Purāṇa context.</p>'
        f'<p>{total:,} translated text units across 137 chapters: {len(expected_by_id):,} selected V7 units and '
        f'{len(supplement_by_id)} separately labeled alternate-witness supplements, including {structural_total} structural and in-text source units. '
        'The mixed chapter-90 tail is retained as an unresolved structural unit and is not counted as a numbered verse.</p>'
        '<p>Sanskrit source attribution and witness links are provided on each reading page. The V7 archive carries a general CC BY-SA notice; '
        'the exact terms and underlying print-edition rights, including alternate-witness supplements, have not been independently verified here. '
        f'<a rel="license" href="{LICENSE_URL}">Wikisource CC BY-SA 4.0 reference</a> · '
        '<a href="/sources/">Sources and method</a>.</p></div>'
        '<section class="section-block" aria-labelledby="chapters-title"><div class="section-title">'
        '<div><p class="eyebrow">Contents</p><h2 id="chapters-title">Choose a chapter</h2></div>'
        '<p>Previous and next chapter links appear on every reading page.</p></div>'
        f'<ol class="chapter-grid markandeya-list" role="list">{"".join(chapter_items)}</ol></section>')
    page(BASE_ROUTE, 'Mārkaṇḍeya Purāṇa · complete first-pass translation', index_body)

    for chapter in range(1, 138):
        rows = by_chapter[chapter]
        map_row = cross_by_target[chapter]
        source_local = int(map_row.get('source_local_chapter', chapter))
        source_links = []
        witnesses = {}
        for row in rows:
            label = str(row.get('source_label') or f'Wikisource revision {row.get("source_revision", "")}')
            witnesses.setdefault((label, row.get('source_url', '')), label)
            for extra in row.get('additional_sources', []):
                witnesses.setdefault((str(extra['label']), extra['url']), str(extra['label']))
        for (label, source_url), _ in sorted(witnesses.items()):
            source_links.append(f'<a href="{escape(str(source_url), quote=True)}">{escape(label)}</a>')
        source_note = f'Target chapter {chapter}; source-local chapter {source_local}.'
        if 81 <= chapter <= 93:
            source_note += ' This chapter is part of the Devī Māhātmya sequence.'
        passage_html = []
        for row in rows:
            rid = escape(row['id'], quote=True)
            marker = row.get('source_marker')
            marker_label = f' · source marker {escape(str(marker))}' if marker not in (None, '') else ''
            raw_unit_type = row.get('unit_type', 'numbered_block_candidate')
            unit_type = ('Sanskrit text unit' if raw_unit_type == 'numbered_block_candidate' else
                         'Chapter colophon' if raw_unit_type == 'colophon' else
                         'Unresolved metrical line and chapter colophon' if raw_unit_type == 'mixed_tail_pending_segmentation' else
                         'Alternate-witness supplement' if raw_unit_type == 'alternate_witness_supplement' else
                         escape(str(raw_unit_type).replace('_', ' ')))
            synonyms = ''.join(f'<li>{escape(str(item))}</li>' for item in row['synonyms'])
            editorial_notes = row.get('editorial_notes') or []
            note_html = ('<aside class="reader-note">' + '<br>'.join(escape(purana_note(str(note))) for note in editorial_notes) + '</aside>') if editorial_notes else ''
            source_url = escape(str(row.get('source_url', '')), quote=True)
            source_ref_label = escape(str(row.get('source_label') or f'Wikisource revision {row.get("source_revision", "")}'))
            passage_html.append(
                f'<article class="ramayana-passage" id="{rid}"><h2 class="passage-number"><a href="#{rid}">{unit_type}{marker_label}</a> · '
                f'<a href="{source_url}">{source_ref_label}</a></small>'
                f'<div class="ramayana-layer ramayana-layer--sa" lang="sa">{html_lines(row["sanskrit_original"])}</div>'
                f'<div class="ramayana-layer ramayana-layer--iast" lang="sa-Latn">{html_lines(row["iast"])}</div>'
                f'<section class="ramayana-layer ramayana-layer--glosses"><h3>Contextual synonyms</h3><ul>{synonyms}</ul></section>'
                f'<section class="ramayana-layer ramayana-layer--english"><h3>English · first-pass draft</h3>'
                f'<p>{html_lines(row["english"])}</p></section>{note_html}</article>')

        previous = (f'<a rel="prev" href="/{BASE_ROUTE}/chapter-{chapter-1:03d}/">← Chapter {chapter-1}</a>' if chapter > 1 else '')
        following = (f'<a rel="next" href="/{BASE_ROUTE}/chapter-{chapter+1:03d}/">Chapter {chapter+1} →</a>' if chapter < 137 else '')
        pager = ('<nav class="pager" aria-label="Chapter navigation">' + previous +
                 f'<a href="/{BASE_ROUTE}/">Contents</a>' + following + '</nav>')
        controls = ('<fieldset class="layers"><legend>Show reading layers</legend>'
                    '<label><input id="show-sa" type="checkbox" checked> Sanskrit</label>'
                    '<label><input id="show-iast" type="checkbox"> IAST transliteration</label>'
                    '<label><input id="show-glosses" type="checkbox"> Contextual synonyms</label>'
                    '<label><input id="show-english" type="checkbox" checked> English translation</label>'
                    '</fieldset><p class="reader-layer-status" role="status" aria-live="polite"></p>')
        revision_links = ' · '.join(source_links)
        body = (
            f'<nav class="crumbs" aria-label="Breadcrumb"><a href="/">Library</a> / '
            f'<a href="/puranas/">Purāṇa sources</a> / <a href="/{BASE_ROUTE}/">Mārkaṇḍeya Purāṇa</a></nav>'
            '<div class="ramayana-reader markandeya-reader">'
            f'<div class="reader-title"><p class="eyebrow">Mārkaṇḍeya Purāṇa · first-pass translation</p>'
            f'<h1>Chapter {chapter}</h1><p>{len(rows)} translated text units · {escape(source_note)}</p>'
            '<p class="reader-note">First-pass draft; specialist linguistic review is pending.</p></div>'
            f'<div class="edition-panel"><p>{source_note} Source witness: {revision_links}. '
            'Selected V7 source markers are preserved as transcribed; alternate-witness supplements identify their own witness and numbering.</p>'
            f'<p>The V7 archive carries a general CC BY-SA notice; check the source revision for its exact license terms. '
            f'<a rel="license" href="{LICENSE_URL}">Wikisource CC BY-SA 4.0 reference</a>. '
            'Rights for underlying print editions and alternate-witness editorial sources have not been independently verified.</p></div>'
            + controls + pager + '<div class="reading-text ramayana-text">' + ''.join(passage_html) + '</div>' + pager.replace('Chapter navigation', 'After this chapter') + '</div>')
        page(f'{BASE_ROUTE}/chapter-{chapter:03d}', f'Mārkaṇḍeya Purāṇa · Chapter {chapter}', body)

    return {'chapters': len(by_chapter), 'records': total, 'structural_units': structural_total,
            'alternate_witness_supplements': len(supplement_by_id)}
