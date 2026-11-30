"""Import and display the original Purāṇa acquisition evidence in the private workspace."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from html import escape
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
from tempfile import TemporaryDirectory
from urllib.parse import quote
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / 'local-translation/import-review/pending-works/evidence'
ARCHIVES = ('Archive3.zip', 'Archive2.zip', 'Archive4.zip')
DUMP = 'sawikisource.xml.bz2'
V7 = 'path-to-moksha-sanskrit-v7.zip'
NESTED = {
    'purana-scan-evidence.zip': 'scans',
    'path-to-moksha-purana-acquisition.zip': 'acquisition',
    'Missing/path-to-moksha-missing-chapters-patch.zip': 'recovery',
}
KIT = {'README.md', 'acquire.py', 'requirements.txt', 'fetch_purana_scans.py'}
BASE = 'collections/evidence'


def digest_file(stream):
    digest = sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b''):
        digest.update(block)
    return digest.hexdigest()


def checked_name(name):
    if ('\\' in name or any(ord(c) < 32 for c in name) or
            any(part in ('', '.', '..') for part in name.split('/'))):
        raise ValueError(f'Invalid archive path: {name!r}')
    return name


def members(archive):
    seen = set()
    for info in archive.infolist():
        parts = PurePosixPath(info.filename).parts
        if info.is_dir() or '__MACOSX' in parts or parts[-1] == '.DS_Store':
            continue
        name = checked_name(info.filename)
        if name in seen or stat.S_ISLNK(info.external_attr >> 16):
            raise ValueError(f'Duplicate or symbolic ZIP member: {name}')
        seen.add(name)
        yield name, info


def relative_name(name):
    if name == DUMP or name.startswith('purana-corpus/'):
        return name
    if name in KIT:
        return 'acquisition/' + name
    for prefix, dest in (('purana-scan-evidence/', 'scans/'), ('Missing/purana-recovery/', 'recovery/')):
        if name.startswith(prefix):
            return dest + name[len(prefix):]
    raise ValueError(f'Unexpected evidence asset: {name}')


class EvidenceFiles:
    """Store one copy for each distinct version of a logical source file."""

    def __init__(self, stage):
        self.stage = stage
        self.versions = defaultdict(dict)

    def add(self, logical, archive, info, origin):
        checked_name(logical)
        with archive.open(info) as src:
            if logical == DUMP:
                digest = digest_file(src)
                content = None
            else:
                content = src.read()
                digest = sha256(content).hexdigest()
        versions = self.versions[logical]
        if digest not in versions:
            rel = logical
            if versions:
                rel = f'variants/{Path(origin[0]).stem}/{digest[:12]}/{logical}'
            rel = rel if content is not None else None
            versions[digest] = {'logical_path': logical, 'path': rel, 'sha256': digest,
                                'bytes': info.file_size, 'origins': []}
            if rel:
                dest = self.stage / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(content)
        versions[digest]['origins'].append(origin)

    def primary(self, name):
        return next(iter(self.versions[name].values()))

    def check_digest(self, path, expected):
        if path not in self.versions or self.primary(path)['sha256'] != expected:
            raise ValueError(f'Supplied content digest mismatch: {path}')


def import_members(source_dir, batch):
    archives = {}
    nested = []
    for filename in ARCHIVES:
        path = source_dir / filename
        with path.open('rb') as stream:
            archives[filename] = {'bytes': path.stat().st_size, 'sha256': digest_file(stream)}
        with ZipFile(path) as archive:
            for name, info in members(archive):
                local = name
                if filename == 'Archive4.zip':
                    if not name.startswith('Archive/'):
                        raise ValueError(f'Unexpected Archive4 layout: {name}')
                    local = name[len('Archive/'):]
                if local == V7:
                    with archive.open(info) as src:
                        nested.append({'origin': [filename, name], 'sha256': digest_file(src),
                                       'bytes': info.file_size, 'role': 'Indexed separately as the V7 corpus'})
                elif local in NESTED:
                    payload = archive.read(info)
                    role = NESTED[local]
                    with ZipFile(BytesIO(payload)) as inner:
                        count = 0
                        for member, entry in members(inner):
                            rest = member
                            if role == 'recovery':
                                if not member.startswith('purana-recovery/'):
                                    raise ValueError(f'Unexpected recovery member: {member}')
                                rest = member[len('purana-recovery/'):]
                            batch.add(f'{role}/{rest}', inner, entry, [filename, name, member])
                            count += 1
                    nested.append({'origin': [filename, name], 'sha256': sha256(payload).hexdigest(),
                                   'bytes': info.file_size, 'role': role, 'members': count})
                else:
                    batch.add(relative_name(local), archive, info, [filename, name])
    return archives, nested


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def check_corpus(batch):
    root = 'purana-corpus/'
    main = read_json(batch.stage / root / 'manifest.json')
    collections = []
    declared = {root + 'manifest.json'}
    for collection in main['purana']:
        slug = collection['slug']
        if not re.fullmatch('[a-z]+', slug) or collection['manifest'] != f'{slug}/manifest.json':
            raise ValueError(f'Invalid corpus collection: {slug}')
        subpath = root + collection['manifest']
        sub = read_json(batch.stage / subpath)
        declared.add(subpath)
        if (sub['slug'], sub['title'], len(sub['pages']), len(sub['missing_link_targets'])) != (
                slug, collection['title'], collection['page_count'], collection['missing_link_targets']):
            raise ValueError(f'Collection manifest mismatch: {slug}')
        for row in sub['pages']:
            rev = row['revision']
            if not re.fullmatch(r'[0-9]+', rev) or (row['raw_file'], row['text_file']) != (
                    f'raw/{rev}.wiki', f'text/{rev}.txt'):
                raise ValueError(f'Invalid revision paths: {slug}/{rev}')
            raw, txt = [f'{root}{slug}/{row[key]}' for key in ('raw_file', 'text_file')]
            if raw in declared or txt not in batch.versions:
                raise ValueError(f'Duplicate or missing page evidence: {slug}/{rev}')
            batch.check_digest(raw, row['sha256_raw'])
            declared.update((raw, txt))
        collections.append({'slug': slug, 'title': sub['title'], 'pages': len(sub['pages']),
                            'unresolved_link_targets': sub['missing_link_targets']})
    actual = {name for name in batch.versions if name.startswith(root)}
    if declared != actual:
        raise ValueError('Raw page inventory differs from the supplied page manifests')
    versions = list(batch.versions[root + 'manifest.json'].values())
    snapshots = []
    for row in versions:
        report = read_json(batch.stage / row['path'])
        snapshots.append({'path': row['path'], 'origins': row['origins'],
                          'retrieved_or_extracted_utc': report['retrieved_or_extracted_utc'],
                          'differing_fields_from_first': sorted(k for k in main.keys() | report.keys()
                                                               if main.get(k) != report.get(k))})
    return {'source': main['source'], 'license_notice': main['license_notice'], 'status': main['status'],
            'collections': collections, 'snapshots': snapshots}


def check_recovery(batch):
    scans = read_json(batch.stage / 'scans/scan-manifest.json')
    scan_pages = []
    for row in scans:
        page = row['page']
        expected = f'brahmavaivarta-scan-{page:03d}.jpg'
        if row['file'] != expected or page in scan_pages:
            raise ValueError(f'Invalid scan filename or repeated page: {page}')
        path = 'scans/' + expected
        batch.check_digest(path, row['sha256'])
        with (batch.stage / path).open('rb') as scan:
            if scan.read(3) != b'\xff\xd8\xff' or batch.primary(path)['bytes'] != row['bytes']:
                raise ValueError(f'Invalid supplied JPEG scan: {page}')
        scan_pages.append(page)
    matsya = 'recovery/matsya-277/'
    matsya_note = read_json(batch.stage / matsya / 'chapter-277.json')
    batch.check_digest(matsya + 'source.md', matsya_note['source_sha256'])
    batch.check_digest(matsya + 'chapter-277.txt', matsya_note['text_sha256'])
    text = ''.join(r['text'] for r in matsya_note['blocks']).encode()
    batch.check_digest(matsya + 'chapter-277.txt', sha256(text).hexdigest())
    brahma = 'recovery/brahmavaivarta-4-7/'
    ocr_note = read_json(batch.stage / brahma / 'manifest.json')
    batch.check_digest(brahma + 'full-source.html', ocr_note['source_sha256'])
    batch.check_digest(brahma + 'chapter-007-ocr.txt', ocr_note['chapter_sha256'])
    ocr = read_json(batch.stage / brahma / 'chapter-007-ocr.json')['sanskrit_ocr'].encode()
    batch.check_digest(brahma + 'chapter-007-ocr.txt', sha256(ocr).hexdigest())
    return sorted(scan_pages)


def write_indexes(batch, archives, nested):
    corpus = check_corpus(batch)
    scans = check_recovery(batch)
    source_map = batch.stage / 'files.jsonl'
    origins = Counter()
    with source_map.open('w', encoding='utf-8', newline='\n') as output:
        for name, versions in sorted(batch.versions.items()):
            for record in versions.values():
                origins.update(origin[0] for origin in record['origins'])
                print(json.dumps(record, ensure_ascii=False, separators=(',', ':')), file=output)
    logical = len(batch.versions)
    distinct = sum(len(versions) for versions in batch.versions.values())
    pages = sum(c['pages'] for c in corpus['collections'])
    counts = {'raw_page_revisions': pages, 'collections': len(corpus['collections']), 'scan_images': len(scans),
              'logical_files': logical, 'distinct_versions': distinct, 'member_occurrences': sum(origins.values()),
              'identical_counterparts': sum(origins.values()) - distinct}
    with source_map.open('rb') as stream:
        index_hash = digest_file(stream)
    report = {'schema_version': 1, 'private': True, 'archives': archives, 'nested_packages': nested,
              'counts': counts, 'file_index': source_map.name, 'file_index_sha256': index_hash,
              'corpus': corpus, 'scan_pages': scans,
              'versions_with_differences': sorted(k for k, v in batch.versions.items() if len(v) > 1),
              'archive_only': list(batch.versions[DUMP].values())}
    (batch.stage / 'manifest.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    versions = '\n'.join(f"- [{v['retrieved_or_extracted_utc']}]({v['path']})"
                         for v in corpus['snapshots'])
    (batch.stage / 'README.md').write_text(f"""# Purāṇa source evidence

The [collection manifest](purana-corpus/manifest.json) lists {pages:,} Wikisource page revisions in {len(corpus['collections'])} title families. Open the manifest inside each collection for its revision links and paths to the original wikitext and extracted Sanskrit. Records include redirects and index pages. The page counts describe the supplied extraction.

## Acquisition snapshots

{versions}

The [integration manifest](manifest.json) lists the differing fields for each snapshot. The [file index](files.jsonl) gives the size, SHA-256, storage path, and archive member paths for each source version. Identical counterparts share one copy. The [acquisition kit](acquisition/README.md) describes the original extraction.

## Chapter evidence

- [Brahmavaivarta 4.7 raw OCR](recovery/brahmavaivarta-4-7/chapter-007-ocr.txt), [provenance](recovery/brahmavaivarta-4-7/manifest.json), and [page scans](scans/scan-manifest.json). The earlier [recovery instructions](recovery/README.md) predate the six OCR evidence files supplied in the expanded folder.
- [Matsya 277 text](recovery/matsya-277/chapter-277.txt) and [block and source data](recovery/matsya-277/chapter-277.json).
- [Matsya 154 ending comparison](recovery/matsya-154-review.json).

The compressed Sanskrit Wikisource dump is retained in both original archives. From the project root, a copy can be extracted with `unzip -p 'content/incoming/source-drop/Archive2.zip' sawikisource.xml.bz2 > /tmp/sawikisource.xml.bz2`. The integration manifest records its SHA-256 under `archive_only`.

The V7 chapter collection and its later candidate readings are indexed separately in the private reader.
""", encoding='utf-8')
    return report


def import_evidence(source_dir, output):
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix='.evidence-') as tmp:
        stage = Path(tmp) / 'evidence'
        stage.mkdir()
        files = EvidenceFiles(stage)
        archives, nested = import_members(source_dir, files)
        report = write_indexes(files, archives, nested)
        if output.exists():
            # A second run verifies the existing files and leaves any local edits intact.
            for item in stage.rglob('*'):
                if item.is_file():
                    previous = output / item.relative_to(stage)
                    if not previous.is_file() or previous.is_symlink():
                        raise ValueError(f'Existing intake differs at {previous}; use a new output directory')
                    with item.open('rb') as new, previous.open('rb') as old:
                        if digest_file(new) != digest_file(old):
                            raise ValueError(f'Existing intake differs at {previous}; use a new output directory')
        else:
            stage.rename(output)
    return report


def render_evidence(stage, data_dir):
    """Render only escaped documents and allowlisted passive evidence in the private site."""
    from pending_pages import write_page

    data_dir = Path(data_dir)
    main = read_json(data_dir / 'manifest.json')
    corpus = main['corpus']
    home = f'/{BASE}/'
    output = Path(stage) / BASE
    output.mkdir(parents=True, exist_ok=True)
    files = output / 'files'

    def copy(source, rel=None):
        rel = rel or source
        target = files / checked_name(rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(data_dir / checked_name(source), target)
        return home + 'files/' + quote(rel)

    def link(href, label):
        return f'<a href="{escape(href, quote=True)}">{escape(label)}</a>'

    back = ('<nav class="crumbs" aria-label="Breadcrumb">' + link('/collections/', 'Collections') +
            ' / ' + link(home, 'Source evidence') + '</nav>')
    books = []
    for entry in corpus['collections']:
        slug = entry['slug']
        if not re.fullmatch('[a-z]+', slug):
            raise ValueError(f'Invalid collection slug: {slug}')
        path = f'purana-corpus/{slug}/'
        sub = read_json(data_dir / path / 'manifest.json')
        rows = []
        for item in sub['pages']:
            rev = item['revision']
            if not re.fullmatch('[0-9]+', rev):
                raise ValueError(f'Invalid source revision: {rev}')
            txt = copy(path + f'text/{rev}.txt')
            wiki = copy(path + f'raw/{rev}.wiki', path + f'raw/{rev}.txt')
            revision = link(f'https://sa.wikisource.org/w/index.php?oldid={rev}', 'Revision ' + rev)
            rows.append('<li><span lang="sa">' + escape(item['title']) + '</span> · ' +
                        link(txt, 'Extracted text') + ' · ' + link(wiki, 'Wikitext') + ' · ' + revision + '</li>')
        title = entry['title']
        manifest = copy(path + 'manifest.json')
        missing = entry['unresolved_link_targets']
        if missing:
            unresolved = '<p>Unresolved source links recorded in the manifest</p><ul>' + ''.join(
                '<li lang="sa">' + escape(name) + '</li>' for name in missing) + '</ul>'
        else:
            unresolved = ''
        write_page(stage, f'{BASE}/{slug}', title + ' · Wikisource evidence',
                   f'<div class="review-wrap">{back}<h1 lang="sa">{escape(title)}</h1>'
                   f'<p>{len(rows):,} page revisions. {link(manifest, "Original revision manifest")}.</p>'
                   f'{unresolved}<ol>{"".join(rows)}</ol></div>')
        books.append('<li>' + link(home + slug + '/', f"{title} · {len(rows):,} page revisions") + '</li>')

    scans = []
    for num in main['scan_pages']:
        name = f'scans/brahmavaivarta-scan-{num:03d}.jpg'
        scans.append(link(copy(name), f'Page {num}'))
    recovery = [('recovery/brahmavaivarta-4-7/chapter-007-ocr.txt', 'Raw OCR of Brahmavaivarta 4.7'),
                ('recovery/brahmavaivarta-4-7/manifest.json', 'Brahmavaivarta revision and OCR provenance'),
                ('recovery/matsya-277/chapter-277.txt', 'Recovered text of Matsya 277'),
                ('recovery/matsya-277/chapter-277.json', 'Matsya 277 numbered blocks and colophon'),
                ('recovery/matsya-154-review.json', 'Comparison of the Matsya 154 ending'),
                ('scans/scan-manifest.json', 'Scan checksums and source page links')]
    versions = ''.join('<li>' + link(copy(row['path']), row['retrieved_or_extracted_utc']) + '</li>'
                       for row in corpus['snapshots'])
    evidence = ''.join('<li>' + link(copy(path), title) + '</li>' for path, title in recovery)
    howto = link(copy('acquisition/README.md', 'acquisition/README.txt'), 'Original acquisition instructions')
    index = link(copy('manifest.json'), 'Integration manifest and dump checksum')
    file_index = link(copy('files.jsonl', 'files.txt'), 'File checksums and archive member paths')
    count = main['counts']
    write_page(stage, BASE, 'Purāṇa source evidence',
               f'<div class="review-wrap">{link("/collections/", "Collections")}<h1>Purāṇa source evidence</h1>'
               f'<p>The Sanskrit Wikisource extraction contains {count["raw_page_revisions"]:,} page revisions '
               f'in {count["collections"]} title families, including indexes and redirects. Each entry links to '
               f'its wikitext, extracted text, and source revision.</p><ul>{"".join(books)}</ul>'
               f'<h2>Recovery evidence</h2><ul>{evidence}</ul><p>Brahmavaivarta scans · {" · ".join(scans)}</p>'
               '<p>The raw OCR and the Matsya recovery retain the supplied readings. The V7 collection records '
               'later proposed corrections.</p><h2>Acquisition history</h2>'
               f'<ul>{versions}</ul><p>{howto} · {index} · {file_index}</p></div>')
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', type=Path, default=ROOT / 'content/incoming/source-drop')
    parser.add_argument('--out', type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    report = import_evidence(args.source_dir, args.out)
    print(f"{args.out / 'manifest.json'}\n{json.dumps(report['counts'])}")


if __name__ == '__main__':
    main()
