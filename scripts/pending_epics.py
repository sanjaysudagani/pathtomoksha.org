"""Import the supplied Rāmāyaṇa and Garuḍa manuscripts into private review."""
import argparse
from collections import defaultdict
from hashlib import sha256
from html import escape
from io import BytesIO
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / 'local-translation/import-review/pending-works/epics'
RAMA = 'Valmiki-Ramayana/'
GARUDA = 'Garuda Purana Full/'
RAMA_PACK = RAMA + 'ramayana-complete-seven-kandas.zip'
GARUDA_PACK = GARUDA + 'garuda-purana-complete-first-pass-all-materials.zip'
RAMA_BOOKS = ('Bāla', 'Ayodhyā', 'Araṇya', 'Kiṣkindhā', 'Sundara', 'Yuddha', 'Uttara')
GARUDA_BOOKS = (('acara', 'Ācāra / Karma'), ('preta', 'Preta / Dharma'), ('brahma', 'Brahma'))
UNIT_HEADER = re.compile(r'^## (\S+) · ([^\n]+)\n', re.M)
SARGA_HEADER = re.compile(r'^# [^\n]+ · Sarga (\d+)[ \t]*$', re.M)
RAW_LINE = re.compile(r'(\d)(\d{3})(\d{3})([a-z])\s+(.+)')
SHA = re.compile('[a-f0-9]{64}')


def digest(data):
    return sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, separators=(',', ':')) + '\n').encode()


def members(archive):
    names = [i.filename for i in archive.infolist() if not i.is_dir()
             and '__MACOSX' not in i.filename.split('/') and Path(i.filename).name != '.DS_Store']
    if len(names) != len(set(names)):
        raise ValueError('Repeated filename in supplied archive')
    return sorted(names)


def section_units(markdown, per_line_iast):
    """Read the four manuscript layers, keeping the supplied unit labels and notes."""
    pieces = UNIT_HEADER.split(markdown)
    if len(pieces) == 1:
        raise ValueError('Chapter has no passage headings')
    entries = []
    seen = set()
    for i in range(1, len(pieces), 3):
        locator, kind, body = pieces[i:i + 3]
        if locator in seen:
            raise ValueError(f'Repeated passage {locator}')
        seen.add(locator)
        source, separator, meanings = body.partition('### Synonyms\n')
        roman_start = re.search(r'^\*[^*]', source, re.M)
        translation = re.fullmatch(r'\s*(.+?)\s*\n\s*\*\*(.+?)\*\*(?:\s*---)?\s*', meanings, re.S)
        if not separator or roman_start is None or translation is None:
            raise ValueError(f'Missing passage layer at {locator}')
        sanskrit = '\n'.join(line.rstrip() for line in source[:roman_start.start()].strip().splitlines())
        roman = source[roman_start.start():].strip()
        if per_line_iast:
            lines = [line.strip() for line in roman.splitlines()]
            if not all(line.startswith('*') and line.endswith('*') for line in lines):
                raise ValueError(f'Unexpected Roman line at {locator}')
            roman = '\n'.join(line[1:-1] for line in lines)
        elif roman.endswith('*'):
            roman = roman[1:-1]
        else:
            raise ValueError(f'Unterminated Roman passage at {locator}')
        glosses, english = (part.strip() for part in translation.groups())
        if not all((sanskrit, roman, glosses, english)):
            raise ValueError(f'Empty passage layer at {locator}')
        entries.append(dict(locator=locator, kind=kind, source=sanskrit, iast=roman,
                            glosses=glosses, english=english))
    return entries


def read_rama_source(raw, book):
    groups = defaultdict(list)
    for line in raw.decode('utf-8-sig').splitlines():
        if not line or line.startswith('%'):
            continue
        match = RAW_LINE.fullmatch(line)
        if not match or int(match[1]) != book:
            raise ValueError(f'Unexpected raw source line in book {book}: {line[:50]}')
        marker = ''.join(match.groups()[:4])
        # The supplied Sundara Kāṇḍa repeats two line labels in sarga 15.
        # Position within the verse preserves each occurrence.
        groups[int(match[2]), int(match[3])].append((marker, match[5]))
    return groups


def add_chapter(bundle, collection, book, chapter, entries):
    name = f'{collection}/{book}/{chapter}.json'
    data = json_bytes(entries)
    info = ZipInfo(name)  # fixed ZIP timestamp also makes repeat imports reproducible
    info.compress_type = ZIP_DEFLATED
    bundle.writestr(info, data)
    return dict(number=chapter, units=len(entries), sha256=digest(data))


def ramayana(outer, manuscripts, bundle):
    books = []
    for book, title in enumerate(RAMA_BOOKS, 1):
        drafts = [n for n in members(manuscripts) if n.startswith(f'ramayana-book-{book:02d}-')]
        sources = [n for n in members(outer) if n.startswith(RAMA + f'{book:02d}-') and n.endswith('.md')]
        if len(drafts) != 1 or len(sources) != 1:
            raise ValueError(f'Expected one manuscript and source for Rāmāyaṇa book {book}')
        draft_name, source_name = drafts[0], sources[0]
        draft = manuscripts.read(draft_name)
        if outer.read(RAMA + draft_name) != draft:
            raise ValueError(f'Standalone and packaged Rāmāyaṇa drafts differ: {draft_name}')
        raw = outer.read(source_name)
        groups = read_rama_source(raw, book)
        pieces = SARGA_HEADER.split(draft.decode('utf-8'))
        stated = re.search(r'Source SHA-256: `([a-f0-9]{64})`', pieces[0])
        if not stated or stated[1] != digest(raw):
            raise ValueError(f'Manuscript source fingerprint mismatch: {source_name}')
        chapters = []
        for i in range(1, len(pieces), 2):
            chapter = int(pieces[i])
            if chapter != len(chapters) + 1:
                raise ValueError(f'Unexpected sarga order in {draft_name}')
            entries = section_units(pieces[i + 1], per_line_iast=True)
            for entry in entries:
                loc = entry['locator']
                m = re.fullmatch(r'[a-z]+-(\d+)-(\d+)-(\d+)', loc)
                if not m or (int(m[1]), int(m[2])) != (book, chapter):
                    raise ValueError(f'Incorrect source location {loc}')
                original = groups.pop((chapter, int(m[3])), [])
                if entry['source'].splitlines() != [s for marker, s in original]:
                    raise ValueError(f'Rāmāyaṇa draft differs from original Sanskrit at {loc}')
                entry['source_markers'] = [marker for marker, s in original]
            chapters.append(add_chapter(bundle, 'ramayana', book, chapter, entries))
        if groups or not chapters:
            raise ValueError(f'Missing drafts for {source_name}')
        books.append(dict(number=book, title=title + ' Kāṇḍa', source=source_name,
                          manuscript=draft_name, source_sha256=digest(raw), chapters=chapters))
    return books


def garuda(manuscripts, bundle):
    names = set(members(manuscripts))
    checks = {}
    for row in manuscripts.read('CHECKSUMS.sha256').decode().splitlines():
        checksum, name = row.split('  ', 1)
        if name in checks or not SHA.fullmatch(checksum) or checksum != digest(manuscripts.read(name)):
            raise ValueError(f'Garuḍa release checksum mismatch: {name}')
        checks[name] = checksum
    if set(checks) != names - {'CHECKSUMS.sha256'}:
        raise ValueError('Garuḍa release manifest coverage mismatch')
    progress = json.loads(manuscripts.read('PROJECT_PROGRESS.json'))
    books = []
    for book, (slug, title) in enumerate(GARUDA_BOOKS, 1):
        expected = progress['sections'][slug]
        prefix = f'{slug}-translation/translations/'
        files = {n for n in names if n.startswith(prefix) and n.endswith('.md')}
        chapters = []
        numbered = unnumbered = 0
        for chapter in range(1, expected['chapters'] + 1):
            filename = (f'garuda-1-{chapter:03d}.md' if book == 1 else f'chapter-{chapter:03d}.md')
            name = prefix + filename
            files.remove(name)
            entries = section_units(manuscripts.read(name).decode(), per_line_iast=False)
            base = f'garuda-{book}-{chapter:03d}-'
            if any(not e['locator'].startswith(base) for e in entries):
                raise ValueError(f'Garuḍa locator does not match chapter: {name}')
            count = sum(e['locator'][len(base):].startswith('u') for e in entries)
            numbered += len(entries) - count
            unnumbered += count
            info = add_chapter(bundle, 'garuda', book, chapter, entries)
            info.update(manuscript=name, numbered=len(entries) - count, unnumbered=count)
            chapters.append(info)
        if files or (numbered, unnumbered) != (expected['numbered'], expected['unnumbered']):
            raise ValueError(f'Garuḍa section inventory does not match {slug}')
        books.append(dict(number=book, title=title + ' Kāṇḍa', numbered=numbered,
                          unnumbered=unnumbered, chapters=chapters))
    return books


def stash(stage, category, data, suffix):
    fingerprint = digest(data)
    relative = f'{category}/{fingerprint}{suffix}'
    target = stage / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        target.write_bytes(data)
    return relative


def material_inventory(outer, stage):
    """Retain current releases and resolve every older member to saved bytes."""
    origins, storage = {}, {}
    for pack in (GARUDA_PACK, RAMA_PACK):
        data = outer.read(pack)
        file = stash(stage, 'evidence', data, '.zip')
        with ZipFile(BytesIO(data)) as archive:
            indexed = {}
            for name in members(archive):
                fingerprint = digest(archive.read(name))
                indexed[name] = fingerprint
                storage.setdefault(fingerprint, dict(file=file, member=name))
        origins[pack] = dict(sha256=digest(data), file=file, members=indexed, role='active release')
    for name in members(outer):
        if not name.startswith((RAMA, GARUDA)) or name in origins:
            continue
        data = outer.read(name)
        fingerprint = digest(data)
        if name.endswith('.zip'):
            indexed = {}
            with ZipFile(BytesIO(data)) as archive:
                for member in members(archive):
                    item = archive.read(member)
                    checksum = digest(item)
                    if checksum not in storage:
                        path = stash(stage, 'evidence', item, Path(member).suffix)
                        storage[checksum] = dict(file=path)
                    indexed[member] = checksum
            origins[name] = dict(sha256=fingerprint, members=indexed, role='earlier packaging')
        else:
            if fingerprint not in storage:
                storage[fingerprint] = dict(file=stash(stage, 'evidence', data, Path(name).suffix))
            origins[name] = dict(sha256=fingerprint)
    return dict(archive_members=origins, stored_files=storage)


def install(stage, output):
    """Make immutable payloads available before changing the active manifest."""
    manifest = stage / 'manifest.json'
    target_manifest = output / 'manifest.json'
    if target_manifest.is_file():
        stash(stage, 'manifests', target_manifest.read_bytes(), '.json')
    for source in sorted(stage.rglob('*')):
        if not source.is_file() or source == manifest:
            continue
        target = output / source.relative_to(stage)
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(source, target)
        except FileExistsError:
            if target.is_symlink() or target.read_bytes() != source.read_bytes():
                raise ValueError(f'Existing saved evidence differs: {target}')
    if not target_manifest.is_file() or target_manifest.read_bytes() != manifest.read_bytes():
        os.replace(manifest, target_manifest)


def import_epics(archive_path, output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix='.epics-') as tmp, ZipFile(archive_path) as outer:
        stage = Path(tmp)
        evidence = material_inventory(outer, stage)
        evidence_index = stash(stage, 'evidence', json_bytes(evidence), '.json')
        source_archive = digest(archive_path.read_bytes())
        with BytesIO() as data:
            with ZipFile(data, 'w') as bundle:
                packs = evidence['archive_members']
                with ZipFile(stage / packs[RAMA_PACK]['file']) as rama:
                    rama_books = ramayana(outer, rama, bundle)
                with ZipFile(stage / packs[GARUDA_PACK]['file']) as gar:
                    garuda_books = garuda(gar, bundle)
            readings = stash(stage, 'readings', data.getvalue(), '.zip')
        collections = {
            'ramayana': dict(title='Vālmīki Rāmāyaṇa', books=rama_books, manuscript=RAMA_PACK,
                             source='Supplied Devanāgarī transcription, identified in the manuscripts as the Tokunaga/Smith digital text of the Baroda Critical Edition. Edition attribution and reuse terms await independent verification.'),
            'garuda': dict(title='Garuḍa Purāṇa', books=garuda_books, manuscript=GARUDA_PACK,
                           source='Sansknet/GRETIL electronic witness in the Venkatesvara Steam Press tradition. The supplied Devanāgarī was generated from IAST. The source notice identifies CC BY-NC-SA 4.0 for GRETIL and separate attribution and share-alike terms for the Wikisource supplement.'),
        }
        for collection in collections.values():
            chapters = [ch for book in collection['books'] for ch in book['chapters']]
            collection.update(chapters=len(chapters), units=sum(ch['units'] for ch in chapters))
        manifest = dict(format=1, status='private supplied draft, independent review pending',
                        archive=archive_path.name, archive_sha256=source_archive,
                        materials=evidence_index, readings=readings, collections=collections)
        encoded = json_bytes(manifest)
        stash(stage, 'manifests', encoded, '.json')
        (stage / 'manifest.json').write_bytes(encoded)
        install(stage, output)
    return {k: {field: v[field] for field in ('chapters', 'units')} for k, v in collections.items()}


GARUDA_NOTES = {
    (1, 62): 'The GRETIL witness has only a colophon here. The chapter body and its 19 numbered verses come from Sanskrit Wikisource revision 51905, dated 20 January 2016.',
    (1, 239): 'The source labels two successive blocks as Chapter 239. Both are preserved in source order.',
    (2, 35): 'The supplied chapter preserves repeated verse numbers and parenthetical corrections.',
    (2, 40): 'The supplied chapter retains an inserted verse marker.',
    (3, 26): 'The source marker for 26.76 is malformed. Its text is translated with 26.77.',
}


def render_entry(entry):
    loc = escape(entry['locator'], quote=True)
    markers = ', '.join(escape(marker) for marker in entry.get('source_markers', []))
    lines = lambda value: '<br>'.join(escape(line) for line in value.splitlines())
    glosses = re.sub(r'\*([^*\n]+)\*(?=\s*[—–])', r'\1', entry['glosses'])
    return (f'<article class="review-unit" id="{loc}"><h2 class="review-locator">'
            f'<a href="#{loc}">{loc}</a> · {escape(entry["kind"])}</h2>'
            f'<div lang="sa" class="sanskrit">{lines(entry["source"])}</div>'
            f'<p lang="sa-Latn" class="iast">{lines(entry["iast"])}</p>'
            f'<p>{lines(entry["english"])}</p><details class="review-glosses">'
            f'<summary>Selected word meanings</summary><p>{lines(glosses)}</p></details>'
            + (f'<p class="review-locator">Source lines {markers}</p>' if markers else '') + '</article>')


def render_epics(stage: Path, data_dir: Path):
    from pending_pages import write_page

    manifest_path = data_dir / 'manifest.json'
    if not manifest_path.exists():
        return {}
    manifest = json.loads(manifest_path.read_bytes())
    name = manifest['readings']
    match = re.fullmatch(r'readings/([a-f0-9]{64})\.zip', name)
    if manifest['format'] != 1 or not match:
        raise ValueError('Invalid private manuscript manifest')
    data = (data_dir / name).read_bytes()
    if digest(data) != match[1]:
        raise ValueError('Private manuscript package fingerprint changed')
    summary = {}
    with ZipFile(BytesIO(data)) as bundle:
        for key in ('ramayana', 'garuda'):
            work = manifest['collections'][key]
            title = escape(work['title'])
            unit_label = 'Sarga' if key == 'ramayana' else 'Chapter'
            index_path = f'collections/{key}'
            intro = (f'<p>{escape(work["source"])}</p><p>First-pass English with selected word meanings. '
                     'Independent translation review is pending.</p>')
            if key == 'garuda':
                intro += ('<p>Ācāra 62 uses a separately attributed Wikisource supplement. '
                          'Ācāra 239 retains two source blocks with the same number.</p>')
            indexes = []
            for book in work['books']:
                number = int(book['number'])
                book_title = escape(book['title'])
                links = []
                for ch in book['chapters']:
                    chapter = int(ch['number'])
                    member = f'{key}/{number}/{chapter}.json'
                    raw = bundle.read(member)
                    if digest(raw) != ch['sha256']:
                        raise ValueError(f'Private chapter fingerprint changed: {member}')
                    entries = json.loads(raw)
                    if len(entries) != ch['units']:
                        raise ValueError(f'Private chapter inventory changed: {member}')
                    path = f'{index_path}/{number}/{chapter}'
                    label = f'{unit_label} {chapter}'
                    links.append(f'<li><a href="/{path}/">{label} <small>{len(entries):,} passages</small></a></li>')
                    nav = []
                    if chapter > 1:
                        nav.append(f'<a rel="prev" href="/{index_path}/{number}/{chapter-1}/">← Previous {unit_label.lower()}</a>')
                    nav.append(f'<a href="/{index_path}/#book-{number}">{book_title}</a>')
                    if chapter < len(book['chapters']):
                        nav.append(f'<a rel="next" href="/{index_path}/{number}/{chapter+1}/">Next {unit_label.lower()} →</a>')
                    pager = '<nav class="pager" aria-label="Chapter navigation">' + ' '.join(nav) + '</nav>'
                    note = GARUDA_NOTES.get((number, chapter)) if key == 'garuda' else None
                    if key == 'ramayana' and (number, chapter) == (5, 15):
                        note = 'The transcription repeats the line labels 5015024c and 5015031c. Both occurrences of each label are preserved in source order.'
                    provenance = (ch['manuscript'] if key == 'garuda' else
                                  book['manuscript'] + ' · ' + book['source'])
                    body = (f'<div class="review-wrap"><nav class="crumbs"><a href="/collections/">Collections</a> '
                            f' / <a href="/{index_path}/">{title}</a></nav><h1>{book_title} · {label}</h1>'
                            '<p class="review-banner">Private translation draft · Awaiting independent review</p>'
                            + (f'<p>{escape(note)}</p>' if note else '') + pager
                            + ''.join(render_entry(entry) for entry in entries)
                            + f'{pager}<p class="review-provenance">Supplied manuscript · {escape(provenance)}</p></div>')
                    write_page(stage, path, f'{work["title"]} · {book["title"]} · {label}', body)
                indexes.append(f'<section id="book-{number}"><h2>{book_title}</h2>'
                               f'<ol class="chapter-grid">{"".join(links)}</ol></section>')
            chapter_label = 'sargas' if key == 'ramayana' else 'chapter labels'
            body = (f'<div class="review-wrap"><nav class="crumbs"><a href="/collections/">Collections</a></nav>'
                    f'<h1>{title}</h1><p>{work["chapters"]:,} {chapter_label} · {work["units"]:,} passages</p>'
                    f'{intro}{"".join(indexes)}</div>')
            write_page(stage, index_path, work['title'], body)
            summary[key] = dict(chapters=work['chapters'], units=work['units'])
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, default=ROOT / 'content/incoming/source-drop/Archive.zip')
    parser.add_argument('--output', type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    print(json.dumps(import_epics(args.archive, args.output), indent=2))


if __name__ == '__main__':
    main()
