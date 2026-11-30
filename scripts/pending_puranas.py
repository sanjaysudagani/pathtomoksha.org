"""Import the supplied V7 Sanskrit Purāṇa corpus and render it for private study."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from pending_pages import write_page

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'local-translation/import-review/pending-works/puranas'
BASE = 'collections/puranas'
V7 = 'path-to-moksha-sanskrit-v7.zip'
HANDOUTS = '18-purana-translation-handouts.zip'
PACKAGES = {
    V7: ('Archive2.zip', V7, 'ccf5e85b4cb1639e91e41ef80cd1d9bdfc4569258acdb64578ade9303f302c35'),
    HANDOUTS: ('Archive.zip', 'Mahabharata/' + HANDOUTS, '38b30c2de85d811ccc37ccd549c29c99c9c46a2ca79f04a1f866e85ae0adb008'),
}
NAMES = dict(agni='Agni', bhagavata='Bhāgavata', bhavishya='Bhaviṣya', brahma='Brahma',
             brahmanda='Brahmāṇḍa', brahmavaivarta='Brahmavaivarta', kurma='Kūrma', linga='Liṅga',
             markandeya='Mārkaṇḍeya', matsya='Matsya', narada='Nārada', padma='Padma', shiva='Śiva',
             skanda='Skanda', vamana='Vāmana', varaha='Varāha', vishnu='Viṣṇu', vayu='Vāyu')
CATEGORIES = {
    'chapter_candidate': 'Indexed source record',
    'supplementary_chapter': 'Supplementary source record',
    'recovered_chapter_candidate': 'Recovered OCR or transcription',
}
# Display each later reading separately from the record it compares with.
CANDIDATES = {
    'brahmavaivarta': [('chapter-4-7-scan', 'Book 4, chapter 7 · V7 scan transcription',
                         'review-v7/brahmavaivarta/chapter-4-007', 'recovered-brahmavaivarta-4-7')],
    'matsya': [('chapter-277-scan', 'Chapter 277 · V5 scan transcription',
                'review-v5/matsya/chapter-277', 'recovered-matsya-277'),
               ('appendix', 'Manuscript appendix after chapter 291 · V7 scan transcription',
                'review-v7/matsya/appendix', None)],
}
COLLATION = 'review-v7/quality/bhagavata-12-13-collation.json'
COLLATION_PATH = BASE + '/bhagavata/chapter-12-13-comparison'
EVIDENCE = {
    'source-manifest.json': 'Collection sources and reuse notice',
    'quality/attribution.md': 'Attribution',
    'quality/chapter-coverage.json': 'Chapter title ranges, gaps and overlaps',
    'quality/marker-review.json': 'Numbering issues in the source',
    'quality/recovery-summary.json': 'Recovery sources and checksums',
    'review-v5/quality/edition-boundaries.md': 'Edition boundaries',
    'review-v6/quality/edition-anchor-checks.json': 'Cross-edition anchors',
    'review-v7/README.md': 'Scope of the V7 review',
    'review-v7/quality/summary.json': 'V7 review results',
    'review-v7/quality/scan-reread-log.json': 'Scan rereading log',
    'review-v7/quality/collation-coverage.csv': 'Record-by-record comparison ledger',
}


def digest(path):
    hasher = sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            hasher.update(block)
    return hasher.hexdigest()


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def range_label(bounds):
    if not bounds:
        return 'Unnumbered source record'
    lo, hi = bounds
    return f'Chapter {lo}' if lo == hi else f'Chapters {lo}–{hi}'


def record_path(record):
    bounds = record['range']
    prefix = 'source' if not bounds else 'chapter-' + '-'.join(str(n) for n in dict.fromkeys(bounds))
    return f'{BASE}/{record["purana"]}/{prefix}-ref-{record["revision"]}'


def checked_records(corpus):
    index = json.loads(corpus.read('chapter-index.json'))
    seen, result = set(), []
    for row in index:
        key, revision = row['purana'], row['revision']
        if key not in NAMES or row['category'] not in CATEGORIES or not re.fullmatch(r'[a-z0-9-]+', revision):
            raise ValueError(f'Invalid source identity: {key}/{revision}')
        if (key, revision) in seen or row['json_path'] != f'{key}/pages/{revision}.json':
            raise ValueError(f'Ambiguous source path: {key}/{revision}')
        seen.add((key, revision))
        text_path = f'{key}/text/{revision}.txt'
        raw = corpus.read(text_path)
        text = raw.decode('utf-8')
        page = json.loads(corpus.read(row['json_path']))
        actual = sha256(raw).hexdigest()
        source = page['source']
        if (actual != page['text_sha256'] or actual != source['text_sha256']
                or any(source[k] != row[k] for k in ('purana', 'revision', 'title', 'source_url', 'category'))
                or source['section_title'] != row['section'] or page['chapter_range'] != row['range']
                or page['chapter_range_basis'] != row['range_basis']):
            raise ValueError(f'Source metadata or hash mismatch: {text_path}')
        offset, numbered = 0, 0
        for part in page['blocks']:
            if part['start'] != offset or text[offset:part['end']] != part['text']:
                raise ValueError(f'Source block mismatch: {text_path} at {offset}')
            offset = part['end']
            numbered += part['kind'] == 'numbered_block_candidate'
        if (offset != len(text) or numbered != row['numbered_blocks']
                or len(page['sequence_warnings']) != row['sequence_warning_count']):
            raise ValueError(f'Incomplete source reconstruction: {text_path}')
        result.append(dict(row, text_path=text_path, text_sha256=actual, route='/' + record_path(row) + '/'))
    return result


def inventory(stage):
    with ZipFile(stage / V7) as corpus, ZipFile(stage / HANDOUTS) as briefs:
        records = checked_records(corpus)
        observed = defaultdict(list)
        for row in records:
            observed[row['purana']].append(row)
        review = json.loads(corpus.read('review-v7/quality/summary.json'))
        if set(observed) != set(NAMES) or review['records'] != len(records):
            raise ValueError('V7 review summary and source index disagree')
        collections = {}
        for idx, (key, name) in enumerate(NAMES.items(), 1):
            rows = observed[key]
            brief = f'{idx:02d}-{key}-purana-translation-handout.md'
            raw = briefs.read(brief)
            if PACKAGES[V7][2] not in raw.decode('utf-8') or f'collection key `{key}`' not in raw.decode('utf-8'):
                raise ValueError(f'Assignment refers to another corpus or collection: {brief}')
            numbered = sum(r['numbered_blocks'] for r in rows)
            expected = review['per_collection'][key]
            if expected['records'] != len(rows) or expected['candidate_blocks'] != numbered:
                raise ValueError(f'Supplied inventory differs from the source index: {key}')
            collections[key] = {
                'title': name + ' Purāṇa', 'role': 'additional_collection' if key == 'vayu' else 'requested_collection',
                'records': len(rows), 'numbered_block_candidates': numbered,
                'sections': len({r['section'] for r in rows}),
                'categories': dict(Counter(r['category'] for r in rows)),
                'unknown_title_ranges': sum(r['range'] is None for r in rows),
                'sequence_warnings': sum(r['sequence_warning_count'] for r in rows),
                'handout': brief, 'handout_sha256': sha256(raw).hexdigest(),
            }
        if len(briefs.namelist()) != len(collections):
            raise ValueError('Unexpected unassigned handout')
        total = sum(c['numbered_block_candidates'] for c in collections.values())
        if total != review['candidate_blocks']:
            raise ValueError('V7 candidate block total differs from the indexed sources')
        for candidates in CANDIDATES.values():
            for _, _, member, _ in candidates:
                data = json.loads(corpus.read(member + '.json'))
                if data['publication_ready'] or data['transcription'].encode('utf-8') != corpus.read(member + '.txt'):
                    raise ValueError(f'Inconsistent scan transcription: {member}')
        comp = json.loads(corpus.read(COLLATION))
        blocks = json.loads(corpus.read('bhagavata/pages/96469.json'))['blocks']
        if (len(comp['rows']) != review['new_external_witness_compared_passages']
                or any(r['json_path'] != 'bhagavata/pages/96469.json'
                       or r['local_text'] != blocks[r['block_index']]['text'] for r in comp['rows'])):
            raise ValueError('Bhāgavata comparison refers to different source text')
    save_json(stage / 'record-index.json', records)
    manifest = {
        'schema': 1, 'scope': 'V7 private Sanskrit sources and editorial assignments', 'publication_ready': False,
        'archives': {n: {'container': a, 'member': m, 'sha256': h} for n, (a, m, h) in PACKAGES.items()},
        'records': len(records), 'numbered_block_candidates': total, 'handouts': len(collections),
        'record_index': 'record-index.json', 'record_index_sha256': digest(stage / 'record-index.json'),
        'collections': collections, 'remaining_scan_flags': review['flags_remaining'],
        'fully_independently_collated_collections': review['fully_independently_collated_collections'],
        'checked_external_witness_passages': len(comp['rows']),
        'category_counts': dict(Counter(r['category'] for r in records)),
        'unknown_title_ranges': sum(r['range'] is None for r in records),
        'separate_readings': [member for candidates in CANDIDATES.values() for _, _, member, _ in candidates],
        'comparison_evidence': COLLATION,
    }
    save_json(stage / 'manifest.json', manifest)
    return manifest


def import_puranas(archives, data_dir):
    data_dir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.v7-intake-', dir=data_dir.parent) as tmp:
        stage = Path(tmp) / 'puranas'
        stage.mkdir()
        for name, (outer, member, expected) in PACKAGES.items():
            with ZipFile(archives / outer) as archive, archive.open(member) as source, (stage / name).open('wb') as out:
                shutil.copyfileobj(source, out, 1024 * 1024)
            if digest(stage / name) != expected:
                raise ValueError(f'Unexpected archive content: {outer}/{member}')
        manifest = inventory(stage)
        if data_dir.is_symlink():
            raise ValueError(f'Refusing a linked private intake directory: {data_dir}')
        if not data_dir.exists():
            stage.rename(data_dir)
        else:
            # This directory is a frozen input for the reader. Preserve edits and
            # report conflicts; missing artifacts can be restored on a retry.
            files = list(stage.iterdir())
            for src in files:
                dest = data_dir / src.name
                if dest.is_symlink() or dest.exists() and (not dest.is_file() or digest(dest) != digest(src)):
                    raise ValueError(f'Existing private intake file differs: {dest}')
            for src in sorted(files, key=lambda path: path.name == 'manifest.json'):
                if not (data_dir / src.name).exists():
                    (data_dir / src.name).hardlink_to(src)
        return manifest


def link(path, label):
    href = '/' + path + '/' if path else '/'
    return f'<a href="{escape(href, quote=True)}">{escape(label)}</a>'


def download(path, label):
    return f'<a href="/{escape(path, quote=True)}" download>{escape(label)}</a>'


def store_asset(stage, path, raw):
    target = stage / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    return path


def layout(title, content, parent_path=BASE, parent_name='Purāṇa sources'):
    return ('<div class="review-wrap"><nav class="crumbs" aria-label="Breadcrumb">'
            + link(parent_path, parent_name) + '</nav><p class="eyebrow">Private source review</p>'
            + f'<h1>{escape(title)}</h1>{content}</div>')


def lines(value):
    return '<br>\n'.join(escape(line) for line in value.split('\n'))


def render_evidence(stage, corpus):
    path = BASE + '/evidence'
    items = []
    for member, label in EVIDENCE.items():
        asset = store_asset(stage, path + '/files/' + member, corpus.read(member))
        items.append('<li>' + download(asset, label) + '</li>')
    body = ('<p>Original source documentation and successive scan reviews supplied with the V7 archive.</p>'
            + '<ul>' + ''.join(items) + '</ul>')
    write_page(stage, path, 'Purāṇa source evidence', layout('Purāṇa source evidence', body))


def render_readings(stage, corpus, records):
    paths = defaultdict(list)
    for key, candidates in CANDIDATES.items():
        for slug, title, member, original in candidates:
            path = f'{BASE}/{key}/{slug}'
            data = json.loads(corpus.read(member + '.json'))
            raw = corpus.read(member + '.txt')
            note = data.get('note') or data.get('editorial_note') or ''
            flags = ', '.join(map(str, data.get('remaining_flagged_verses', [])))
            body = f'<p>Supplied scan transcription candidate. {len(data["numbered_passages"])} numbered passages.</p>'
            if note:
                body += '<p>' + escape(note) + '</p>'
            if flags:
                body += '<p>Readings still flagged in V7: ' + escape(flags) + '.</p>'
            if original:
                body += '<p>' + link(record_path(records[key, original]), 'Read the indexed source record') + '</p>'
            txt = store_asset(stage, path + '/candidate.txt', raw)
            details = store_asset(stage, path + '/evidence.json', corpus.read(member + '.json'))
            body += ('<p>' + download(txt, 'Transcription (TXT)') + ' · ' + download(details, 'Scan evidence (JSON)')
                     + '</p><article class="review-unit"><div class="sanskrit" lang="sa">'
                     + lines(raw.decode('utf-8')) + '</div></article>')
            write_page(stage, path, title, layout(title, body, BASE + '/' + key, NAMES[key] + ' Purāṇa'))
            paths[key].append((path, title, original))
    c = json.loads(corpus.read(COLLATION))
    original = record_path(records['bhagavata', '96469'])
    evidence = store_asset(stage, COLLATION_PATH + '/comparison.json', corpus.read(COLLATION))
    entries = ''.join(f'<li><strong>{escape(r["witness_reference"])}</strong> · {escape(r["note"])}</li>'
                      for r in c['rows'])
    title = 'Bhāgavata 12.13 · External witness comparison'
    body = ('<p>' + escape(c['witness_notes']) + '</p><p>' + link(original, 'Read the indexed source record') + ' · '
            + download(evidence, 'Comparison details (JSON)') + '</p><ol>' + entries + '</ol>')
    write_page(stage, COLLATION_PATH, title, layout(title, body, BASE + '/bhagavata', 'Bhāgavata Purāṇa'))
    paths['bhagavata'].append((COLLATION_PATH, title, '96469'))
    return paths


def render_record(stage, corpus, row, neighbours, comparisons):
    path = record_path(row)
    key, rev = row['purana'], row['revision']
    source = json.loads(corpus.read(row['json_path']))['source']
    txt = corpus.read(row['text_path'])
    label = range_label(row['range'])
    title = f'{NAMES[key]} Purāṇa · {label}'
    nav = ' · '.join(link(record_path(neighbour), direction) for direction, neighbour in neighbours if neighbour)
    if nav:
        nav = '<nav class="pager" aria-label="Adjacent source records">' + nav + '</nav>'
    body = ('<p lang="sa">' + escape(row['title']) + '</p><p>' + escape(CATEGORIES[row['category']]) + '. '
            + f'Reference {escape(rev)}. {row["numbered_blocks"]:,} numbered blocks in this source.</p>')
    if row['range_basis'] != 'title_digits':
        body += '<p>Numbering basis in the archive: ' + escape(row['range_basis'].replace('_', ' ')) + '.</p>'
    if row['sequence_warning_count']:
        body += f'<p>The archive flags {row["sequence_warning_count"]} numbering inconsistencies in this record.</p>'
    if source['review_flags']:
        body += '<ul>' + ''.join('<li>' + escape(flag) + '</li>' for flag in source['review_flags']) + '</ul>'
    for alt, heading, original in comparisons:
        if original == rev:
            body += '<p>' + link(alt, heading) + '</p>'
    raw_route = store_asset(stage, path + '/source.txt', txt)
    body += ('<p><a href="' + escape(row['source_url'], quote=True) + '">Source witness</a> · '
             + download(raw_route, 'Original source text (TXT)') + '</p>' + nav
             + '<article class="review-unit"><div class="sanskrit" lang="sa">' + lines(txt.decode('utf-8'))
             + '</div></article><details><summary>Source checksum and archive location</summary><p><code>'
             + escape(row['text_path']) + '</code></p><p>SHA-256 <code>' + escape(row['text_sha256'])
             + '</code></p></details>' + nav)
    write_page(stage, path, title, layout(title, body, BASE + '/' + key, NAMES[key] + ' Purāṇa'))


def render_puranas(stage: Path, data_dir: Path):
    manifest = json.loads((data_dir / 'manifest.json').read_text(encoding='utf-8'))
    for name, (_, _, expected) in PACKAGES.items():
        if digest(data_dir / name) != expected:
            raise ValueError(f'Changed Purāṇa source archive: {name}')
    if digest(data_dir / 'record-index.json') != manifest['record_index_sha256']:
        raise ValueError('Changed private Purāṇa record index; rerun the Purāṇa import to identify the conflict')
    records = json.loads((data_dir / 'record-index.json').read_text(encoding='utf-8'))
    groups = defaultdict(lambda: defaultdict(list))
    for row in records:
        groups[row['purana']][row['section']].append(row)
    index_rows = []
    with ZipFile(data_dir / V7) as corpus, ZipFile(data_dir / HANDOUTS) as briefs:
        render_evidence(stage, corpus)
        readings = render_readings(stage, corpus, {(r['purana'], r['revision']): r for r in records})
        for key, name in NAMES.items():
            info = manifest['collections'][key]
            title = info['title']
            dest = BASE + '/' + key
            note = ' · additional collection' if key == 'vayu' else ''
            index_rows.append('<li>' + link(dest, title) + f' · {info["records"]:,} records{note}</li>')
            handout = info['handout']
            asset = store_asset(stage, dest + '/' + handout, briefs.read(handout))
            source_manifest = store_asset(stage, dest + '/source-manifest.json', corpus.read(key + '/source-manifest.json'))
            body = (f'<p>{info["records"]:,} indexed Sanskrit source records across {info["sections"]} source sections. '
                    + 'The chapter labels follow the supplied edition and can overlap.</p>'
                    + '<p>' + download(asset, 'Translation assignment (Markdown)') + ' · '
                    + download(source_manifest, 'Source manifest (JSON)') + '</p>')
            if readings[key]:
                body += '<h2>Transcriptions and comparisons</h2><ul>' + ''.join(
                    '<li>' + link(route, label) + '</li>' for route, label, _ in readings[key]) + '</ul>'
            sections = []
            for section, rows in groups[key].items():
                rows.sort(key=lambda r: (r['range'] is None, r['range'] or []))
                items = []
                for i, row in enumerate(rows):
                    previous = rows[i - 1] if i else None
                    following = rows[i + 1] if i + 1 < len(rows) else None
                    render_record(stage, corpus, row, [('Previous record', previous), ('Next record', following)], readings[key])
                    label = range_label(row['range']) + ' · ' + row['revision']
                    items.append('<li>' + link(record_path(row), label) + '</li>')
                sections.append('<section><h2 lang="sa">' + escape(section) + '</h2><ol class="chapter-grid">'
                                + ''.join(items) + '</ol></section>')
            write_page(stage, dest, title, layout(title, body + ''.join(sections)))
    title = 'Purāṇa Sanskrit sources'
    body = (f'<p>{len(NAMES)} collections · {manifest["records"]:,} indexed source records · '
            + f'{manifest["numbered_block_candidates"]:,} candidate numbered blocks.</p>'
            + '<p>The archive includes 17 Purāṇas and the additional Vāyu collection. Numbering varies between witnesses. '
            + 'The collection pages link to the original Sanskrit, source revisions and translation assignments. '
            + 'Independent edition review and English translation are pending for this corpus.</p>'
            + '<p>' + link(BASE + '/evidence', 'Source manifests and review evidence') + '</p>'
            + '<ul class="chapter-grid">' + ''.join(index_rows) + '</ul>')
    write_page(stage, BASE, title, layout(title, body, '', 'Review library'))
    return {'records': len(records), 'collections': len(NAMES), 'handouts': manifest['handouts']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archives', type=Path, default=ROOT / 'content/incoming/source-drop')
    parser.add_argument('--output', type=Path, default=DATA)
    args = parser.parse_args()
    manifest = import_puranas(args.archives, args.output)
    print(f'{manifest["records"]:,} source records, {manifest["numbered_block_candidates"]:,} numbered block '
          f'candidates, {manifest["handouts"]} translation assignments. Manifest: {args.output / "manifest.json"}')


if __name__ == '__main__':
    main()
