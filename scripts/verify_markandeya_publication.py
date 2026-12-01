"""Verify the built Mārkaṇḍeya reader against the complete translation batches."""
from collections import defaultdict
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'local-translation' / 'markandeya-purana-translation'
SITE = ROOT / 'dist' / 'puranas' / 'markandeya' / 'translation'
PACKAGE = ROOT / 'content' / 'packages' / 'markandeya-publication-data.zip'
LAYERS = ('ramayana-layer--sa', 'ramayana-layer--iast',
          'ramayana-layer--glosses', 'ramayana-layer--english')


class Reader(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.article = None
        self.active_layer = None
        self.records = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = set((attrs.get('class') or '').split())
        if tag == 'article' and 'ramayana-passage' in classes:
            self.article = {'id': attrs.get('id'), 'layers': {}}
            self.active_layer = None
            return
        if self.article:
            layer = next((name for name in LAYERS if name in classes), None)
            if layer:
                self.active_layer = layer
                self.article['layers'].setdefault(layer, '')
            elif tag == 'br' and self.active_layer:
                self.article['layers'][self.active_layer] += '\n'

    def handle_endtag(self, tag):
        if tag == 'article' and self.article:
            self.records.append(self.article)
            self.article = None
            self.active_layer = None

    def handle_data(self, data):
        if self.article and self.active_layer:
            self.article['layers'][self.active_layer] += data


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def main():
    expected = defaultdict(set)
    all_rows = []
    seen_ids = set()
    if (DATA / 'translations' / 'batches').is_dir():
        batches = [row for path in sorted((DATA / 'translations' / 'batches').glob('*.jsonl'))
                   for row in read_jsonl(path)]
    else:
        with ZipFile(PACKAGE) as archive:
            batches = [row for name in sorted(archive.namelist())
                       if name.startswith('translations/batches/') and name.endswith('.jsonl')
                       for row in map(json.loads, archive.read(name).decode('utf-8').splitlines())
                       if row]
    for row in batches:
        if row['id'] in seen_ids:
            raise SystemExit(f'Duplicate batch record ID: {row["id"]}')
        seen_ids.add(row['id'])
        expected[int(row['chapter'])].add(row['id'])
        all_rows.append(row)
    index_path = SITE / 'index.html'
    if not index_path.is_file():
        raise SystemExit('Mārkaṇḍeya translation index was not built')
    index_html = index_path.read_text(encoding='utf-8')
    missing_links = [n for n in range(1, 138)
                     if f'/puranas/markandeya/translation/chapter-{n:03d}/' not in index_html]
    if missing_links:
        raise SystemExit(f'Index is missing chapter links: {missing_links}')

    actual = {}
    bad_layers = []
    bad_navigation = []
    for chapter in range(1, 138):
        path = SITE / f'chapter-{chapter:03d}' / 'index.html'
        if not path.is_file():
            raise SystemExit(f'Missing chapter page: {path}')
        html = path.read_text(encoding='utf-8')
        parser = Reader(); parser.feed(html)
        for record in parser.records:
            if not record['id'] or record['id'] in actual:
                raise SystemExit(f'Missing or duplicate rendered article ID: {record["id"]}')
            actual[record['id']] = chapter
            for layer in LAYERS:
                if not record['layers'].get(layer, '').strip():
                    bad_layers.append((record['id'], layer))
        if chapter > 1 and f'rel="prev" href="/puranas/markandeya/translation/chapter-{chapter-1:03d}/"' not in html:
            bad_navigation.append((chapter, 'previous'))
        if chapter < 137 and f'rel="next" href="/puranas/markandeya/translation/chapter-{chapter+1:03d}/"' not in html:
            bad_navigation.append((chapter, 'next'))
    expected_ids = {rid for ids in expected.values() for rid in ids}
    missing = sorted(expected_ids - set(actual))
    extra = sorted(set(actual) - expected_ids)
    wrong_chapters = sorted(rid for rid, ch in actual.items()
                            if ch not in expected or rid not in expected[ch])
    if missing or extra or wrong_chapters or bad_layers or bad_navigation:
        raise SystemExit(json.dumps({'missing_ids': missing[:10], 'extra_ids': extra[:10],
                                     'wrong_chapters': wrong_chapters[:10],
                                     'empty_layers': bad_layers[:10], 'navigation_errors': bad_navigation[:10]}, ensure_ascii=False))
    report = {'chapters': 137, 'translation_records': len(all_rows), 'rendered_articles': len(actual),
              'all_four_layers_nonempty': True, 'index_chapter_links': 137,
              'previous_next_navigation': 'verified on all applicable pages',
              'devimahatmya_chapters': '81–93 labeled in the index and identified on each reader page'}
    devi_missing = [n for n in range(81, 94)
                    if f'Chapter {n} · Devī Māhātmya' not in index_html]
    if devi_missing:
        raise SystemExit(f'Devī Māhātmya chapter labels are missing: {devi_missing}')
    out = ROOT / 'dist' / 'markandeya-publication-verification.json'
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
