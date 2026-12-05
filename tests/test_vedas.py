import gzip
import json
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
import sys
sys.path.insert(0, str(Path('scripts').resolve()))
from vedas import slug


class VedaCards(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cards = []
        self.current = None
        self.fields = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = set(attrs.get('class', '').split())
        if tag == 'article' and 'vedic-record' in classes:
            self.current = attrs.get('id')
            self.cards.append(self.current)
        if tag == 'h3' and self.current is not None:
            self._heading = True
        if tag == 'p' and self.current is not None and 'vedic-sanskrit' in classes:
            self.fields.add((self.current, 'sanskrit'))
        if tag == 'p' and self.current is not None and 'vedic-iast' in classes:
            self.fields.add((self.current, 'iast'))
        if tag == 'div' and self.current is not None and 'vedic-translation' in classes:
            self.fields.add((self.current, 'translation'))

    def handle_endtag(self, tag):
        if tag == 'article' and self.current is not None:
            self.current = None


class VedaReleaseTests(unittest.TestCase):
    def test_publication_manifest_and_four_fields(self):
        with gzip.open('content/translations/vedas-publication.json.gz', 'rt', encoding='utf-8') as stream:
            package = json.load(stream)
        self.assertGreaterEqual(len(package['records']), 2800)
        self.assertTrue(all(r['fields'].get('original_sanskrit') and
                            r['fields'].get('roman_transliteration') and
                            r['fields'].get('synonyms') and
                            r['fields'].get('english_translation')
                            for r in package['records']))
        ids = [r['id'] for r in package['records']]
        self.assertEqual(len(ids), len(set(ids)))
        with open('reports/vedas-publication-manifest.json', encoding='utf-8') as stream:
            manifest = json.load(stream)
        self.assertEqual(len(package['exclusions']), manifest['withheld_record_count'])
        self.assertFalse(any('Upaniṣad' in r['location'].get('text', '') for r in package['records']))

    def test_veda_routes_and_rendered_records(self):
        root = Path('dist/vedas')
        self.assertTrue((root / 'index.html').is_file())
        self.assertTrue((root / 'sources/index.html').is_file())
        pages = list(root.rglob('index.html'))
        self.assertGreaterEqual(len(pages), 15)
        observed = set()
        for page in pages:
            html = page.read_text(encoding='utf-8')
            if 'class="vedic-record"' not in html:
                continue
            self.assertIn('Original Sanskrit', html)
            self.assertIn('Roman transliteration', html)
            self.assertIn('Contextual synonyms', html)
            self.assertIn('English translation', html)
            parser = VedaCards()
            parser.feed(html)
            observed.update(parser.cards)
        with gzip.open('content/translations/vedas-publication.json.gz', 'rt', encoding='utf-8') as stream:
            expected = {slug(r['id']) for r in json.load(stream)['records']}
        self.assertEqual(observed, expected)
        home = Path('dist/index.html').read_text(encoding='utf-8')
        self.assertIn('href="/vedas/"', home)


if __name__ == '__main__':
    unittest.main()
