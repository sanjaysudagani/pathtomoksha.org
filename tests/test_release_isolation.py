"""Immutable source text, site size and public/private boundary checks."""
from html.parser import HTMLParser
from html import escape, unescape
from pathlib import Path
from urllib.parse import urlsplit
import gzip
import json
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile

sys.path.insert(0, str(Path('scripts').resolve()))
from source_locators import source_units
from sarit import SOURCE
from build import PRODUCTION_ORIGIN, public_url
from study import NOTES

DIST = Path('dist')
TRANSLATION_PACKAGE = Path('content/packages/mahabharata-complete-translation.json.gz')


class UnitReader(HTMLParser):
    void = frozenset('area base br col embed hr img input link meta param source track wbr'.split())

    def __init__(self):
        super().__init__()
        self.stack, self.units, self.ids, self.duplicate_ids = [], {}, set(), set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        key = attrs.get('id')
        if key is not None:
            if key in self.ids:
                self.duplicate_ids.add(key)
            self.ids.add(key)
        unit = attrs.get('data-source-unit')
        parent = self.stack[-1] if self.stack else ('', '', False)
        _, owner, write = parent
        if unit:
            if owner and write:
                self.units[owner].append(' ')
            if key in self.units or not key:
                raise ValueError(f'Duplicate or missing source unit: {key}')
            self.units[key] = []
            owner, write = key, unit != 'lg'
        elif attrs.get('class') == 'sanskrit':
            write = bool(owner)
        elif attrs.get('class') == 'field-label':
            write = False
        elif owner and write and (tag == 'br' or tag == 'div'):
            self.units[owner].append(' ')
        if tag not in self.void:
            self.stack.append((tag, owner, write))

    def handle_endtag(self, tag):
        if not self.stack or self.stack[-1][0] != tag:
            raise ValueError(f'Unbalanced markup at {tag}, expected {self.stack[-1] if self.stack else None}')
        self.stack.pop()

    def handle_data(self, value):
        if self.stack:
            _, owner, write = self.stack[-1]
            if owner and write:
                self.units[owner].append(value)


class ReleaseIsolationTests(unittest.TestCase):
    def test_workers_deployment_uses_the_production_custom_domain(self):
        config = Path('wrangler.toml').read_text(encoding='utf-8')
        self.assertIn('name = "path-to-moksha"\n', config)
        self.assertIn('account_id = "1a0c82cb26323e2fdee1d2eac7b749c4"\n', config)
        self.assertIn('workers_dev = false\n', config)
        self.assertIn('[[routes]]\npattern = "pathtomoksha.org"\ncustom_domain = true\n', config)

    def test_upanishad_reading_texts_are_withheld_until_public_access_is_verified(self):
        publication = json.loads(Path('content/translations/upanishads/publication-manifest.json').read_text(encoding='utf-8'))
        collection = (DIST / 'upanishads/index.html').read_text(encoding='utf-8')
        sitemap = (DIST / 'sitemap.xml').read_text(encoding='utf-8')
        self.assertFalse(publication['public_access_verified'])
        self.assertIn('Publication review in progress', collection)
        self.assertIn('will be published after that review is complete', collection)
        self.assertNotIn('Original Sanskrit', collection)
        self.assertFalse((DIST / 'upanishads/isha/index.html').exists())
        self.assertNotIn('/upanishads/isha/', sitemap)

    def test_all_completed_translation_fields_are_published_in_order(self):
        with gzip.open(TRANSLATION_PACKAGE, 'rt', encoding='utf-8') as stream:
            manifest = json.load(stream)
        expected = {entry['unit_id']: entry for entry in manifest['entries']}
        observed, iast = {}, {}
        for file in (DIST / 'mahabharata/sarit').rglob('index.html'):
            html = file.read_text(encoding='utf-8')
            for match in re.finditer(
                    r'<section class="study" lang="en" data-translation-unit="([^"]+)">(.*?)</section>',
                    html, re.DOTALL):
                locator, body = match.groups()
                self.assertNotIn(locator, observed, f'duplicate translation: {locator}')
                observed[locator] = (file, html, match.start(), body)
            for match in re.finditer(
                    r'<p class="iast" lang="sa-Latn" data-iast-unit="([^"]+)">'
                    r'<span class="field-label" data-field-unit="[^"]+">Roman transliteration:</span> <i>(.*?)</i></p>',
                    html, re.DOTALL):
                locator, body = match.groups()
                self.assertNotIn(locator, iast, f'duplicate transliteration: {locator}')
                iast[locator] = (file, html, match.start(), unescape(body.replace('<br>', '\n')))

        expected_studies = set(expected) | (set(NOTES) - set(expected))
        self.assertEqual(set(observed), expected_studies)
        self.assertEqual(set(iast), set(expected))
        for field_name, pattern in (
                ('Original Sanskrit', r'<small class="field-label" data-field-unit="([^"]+)">Original Sanskrit:</small>'),
                ('Roman transliteration', r'<span class="field-label" data-field-unit="([^"]+)">Roman transliteration:</span>')):
            fields = []
            for file in (DIST / 'mahabharata/sarit').rglob('index.html'):
                fields.extend((file, match.group(1), match.start()) for match in re.finditer(pattern, file.read_text(encoding='utf-8')))
            self.assertEqual({locator for _, locator, _ in fields}, set(expected), field_name)
            self.assertEqual(len(fields), len(expected), field_name)
        for locator, entry in expected.items():
            file, html, study_position, body = observed[locator]
            iast_file, iast_html, iast_position, iast_text = iast[locator]
            self.assertEqual(file, iast_file, locator)
            source_position = html.find(f'id="{escape(locator, quote=True)}"')
            self.assertGreaterEqual(source_position, 0, (file, locator))
            self.assertLess(source_position, iast_position, locator)
            self.assertLess(iast_position, study_position, locator)
            source_label = html.rfind(
                f'data-field-unit="{escape(locator, quote=True)}">Original Sanskrit:</small>',
                0, iast_position)
            self.assertGreaterEqual(source_label, 0, locator)
            self.assertLess(source_label, iast_position, locator)
            self.assertIn(f'data-field-unit="{escape(locator, quote=True)}">Roman transliteration:</span>', html, locator)
            self.assertEqual(iast_text, entry['iast'], locator)
            self.assertIn('<h3>Synonyms</h3>', body, locator)
            self.assertIn(escape(entry['synonyms']), body, locator)
            self.assertIn('<h3>English translation</h3>', body, locator)
            self.assertIn(escape(entry['english']), body, locator)
            self.assertLess(body.index('<h3>Synonyms</h3>'), body.index('<h3>English translation</h3>'), locator)

    def test_every_owned_source_unit_verbatim_and_in_order(self):
        expected = {}
        with gzip.open(SOURCE, 'rb') as stream:
            body = ET.parse(stream).find('.//{*}body')
        for item in source_units(body):
            expected.setdefault((item.book, item.section), {})[item.locator] = item.source
        observed_count = 0
        for (book, section), target in expected.items():
            folder = DIST / 'mahabharata/sarit' / str(book)
            if section:
                folder /= f'section-{section}'
            file = folder / 'index.html'
            reader = UnitReader()
            reader.feed(file.read_text(encoding='utf-8'))
            reader.close()
            self.assertEqual(reader.stack, [], file)
            self.assertEqual(reader.duplicate_ids, set(), file)
            actual = {key: ' '.join(''.join(values).split()) for key, values in reader.units.items()}
            self.assertEqual(list(actual), list(target), file)
            for key, original in target.items():
                self.assertEqual(actual[key], original, (file, key))
            observed_count += len(actual)
        self.assertEqual(observed_count, 109277)

    def test_public_output_contains_only_allowed_data_and_bundled_assets(self):
        html_files = sorted(DIST.rglob('*.html'))
        allowed = {'_headers', 'style.css', 'design.css', 'reader.js', 'veda-reader.js', 'veda.css', 'mahabharata.jpg', 'vyasa-ganesha.jpg', 'ramayana-cover.jpg', 'ramayana-cover.png',
                   'covers/bhagavad-gita.png', 'covers/markandeya-purana.png', 'covers/shiva-purana.png', 'covers/valmiki-ramayana.png',
                   'covers/vishnu-purana.png', 'covers/bhagavata-purana.png', 'covers/brahma-purana.png', 'covers/padma-purana.png', 'covers/narada-purana.png', 'covers/agni-purana.png', 'covers/bhavishya-purana.png', 'covers/brahmavaivarta-purana.png', 'covers/linga-purana.png', 'covers/varaha-purana.png', 'covers/skanda-purana.png', 'covers/vamana-purana.png', 'covers/kurma-purana.png', 'covers/matsya-purana.png', 'covers/garuda-purana.png', 'covers/brahmanda-purana.png', 'covers/dasharatha-ominous-mountain-dream.png', 'robots.txt', 'sitemap.xml', 'downloads/mahabharata-source-batches.zip'}
        self.assertEqual({x.relative_to(DIST).as_posix() for x in DIST.rglob('*') if x.is_file() and x.suffix != '.html'},
                         allowed)
        for path in html_files:
            file = path.relative_to(DIST)
            text = path.read_text(encoding='utf-8')
            self.assertNotIn('local-translation', file.parts, file)
            self.assertNotIn('review', file.parts, file)
            self.assertNotIn('Private review copy', text, file)
            self.assertNotIn('Awaiting independent review</p></section>', text, file)
            self.assertNotIn('imported_translation_drafts', text, file)
        headers = (DIST / '_headers').read_text(encoding='utf-8')
        self.assertIn("default-src 'none'", headers)
        self.assertIn("script-src 'self'", headers)
        self.assertNotIn('unsafe-inline', headers)
        self.assertNotIn('unsafe-eval', headers)
        self.assertIn('X-Content-Type-Options: nosniff', headers)

    def test_public_reader_payload_budget(self):
        budgets = {'style.css': 24_500, 'design.css': 17_000, 'veda.css': 3_500, 'reader.js': 24_000, 'veda-reader.js': 3_000, 'index.html': 18_000,
                   'mahabharata/sarit/6/section-26/index.html': 125_000}
        for name, ceiling in budgets.items():
            count = (DIST / name).stat().st_size
            self.assertLessEqual(count, ceiling, f'{name}: {count} exceeds {ceiling} bytes')

    def test_markandeya_package_excludes_private_database_and_progress_checkpoints(self):
        package = Path('content/packages/markandeya-publication-data.zip')
        with ZipFile(package) as archive:
            names = set(archive.namelist())
        self.assertNotIn('resources/markandeya_translation_memory.sqlite', names)
        self.assertNotIn('TRANSLATION_PROGRESS.json', names)
        self.assertNotIn('TRANSLATION_PROGRESS.md', names)
        self.assertFalse(any(name.lower().endswith(('.sqlite', '.sqlite3', '.db')) for name in names))

    def test_sitemap_and_canonicals_only_cover_live_pages(self):
        robots = (DIST / 'robots.txt').read_text()
        self.assertIn(f'Sitemap: {PRODUCTION_ORIGIN}/sitemap.xml', robots)
        urls = [row.text for row in ET.parse(DIST / 'sitemap.xml').findall('.//{*}loc')]
        self.assertEqual(len(urls), len(set(urls)))
        paths = set()
        for link in urls:
            parsed_url = urlsplit(link)
            self.assertEqual(f'{parsed_url.scheme}://{parsed_url.netloc}', PRODUCTION_ORIGIN)
            self.assertFalse(parsed_url.fragment or parsed_url.query)
            relative = parsed_url.path.strip('/')
            self.assertNotIn('review', relative.split('/'))
            page = DIST / relative / 'index.html'
            body = page.read_text()
            self.assertIn(f'rel="canonical" href="{public_url(relative)}"', body)
            self.assertIn('name="description"', body)
            paths.add(page)
        self.assertEqual(paths, set(DIST.rglob('index.html')))
        not_found = (DIST / '404.html').read_text()
        self.assertIn('<h1>Page not found</h1>', not_found)
        self.assertIn('noindex', not_found)
        self.assertNotIn('rel="canonical"', not_found)
