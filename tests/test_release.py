import gzip
import json
import re
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
import sys

sys.path.insert(0, str(Path('scripts').resolve()))
from sarit import ID, SOURCE, transliterate

TRANSLATION_PACKAGE = Path('content/packages/mahabharata-complete-translation.json.gz')

class SanskritReader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.groups = []
        self.active = []
        self.stack = []
        self.excluded = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ('br', 'meta', 'link', 'input', 'img'):
            return
        classes = set(attrs.get('class', '').split())
        is_verse = tag == 'article' and 'verse' in classes
        nested_verse = tag == 'div' and 'nested-verse' in classes
        starts = (nested_verse or
                  (tag == 'div' and 'sanskrit' in classes and any(item[3] for item in self.stack)
                   and not any(item[4] for item in self.stack)))
        exclude = ('field-label' in classes or attrs.get('class') == 'iast'
                   or (tag == 'small' and self.stack and self.stack[-1][0] == 'article'))
        if is_verse:
            self.groups.append((attrs.get('id'), []))
        elif nested_verse:
            self.groups.append((attrs.get('id'), []))
        if starts:
            self.active.append(self.groups[-1][1])
        self.excluded += int(exclude)
        self.stack.append((tag, starts, exclude, is_verse, nested_verse))

    def handle_endtag(self, tag):
        name, starts, excluded, _, _ = self.stack.pop()
        if name != tag:
            raise ValueError((name, tag))
        if starts:
            self.active.pop()
        self.excluded -= int(excluded)

    def handle_data(self, data):
        if not self.excluded:
            for parts in self.active:
                parts.append(data)


class ReleaseTests(unittest.TestCase):
    def test_opening_study_and_navigation(self):
        from study import NOTES
        from library_pages import OPENING
        home = Path('dist/index.html').read_text()
        self.assertIn('class="book" href="/mahabharata/"', home)
        start = OPENING
        route, anchor = start.split('#')
        chapter = (Path('dist') / route.strip('/') / 'index.html').read_text()
        self.assertIn(f'id="{anchor}"', chapter)
        with gzip.open(TRANSLATION_PACKAGE, 'rt', encoding='utf-8') as stream:
            translations = json.load(stream)['entries']
        translation_ids = {entry['unit_id'] for entry in translations}
        ids = set(re.findall(r'\bid="([^"]+)"', chapter))
        expected = sum(entry['unit_id'] in ids for entry in translations)
        expected += sum(locator in ids and locator not in translation_ids for locator in NOTES)
        self.assertEqual(chapter.count('<h3>English translation</h3>'), expected)
        self.assertEqual(chapter.count('<h3>Synonyms</h3>'), expected)
        following = re.search(r'rel="next" href="([^"]+)"', chapter).group(1)
        next_path = urljoin(route, following)
        next_chapter = (Path('dist') / next_path.strip('/') / 'index.html').read_text()
        previous = re.search(r'rel="prev" href="([^"]+)"', next_chapter).group(1)
        self.assertEqual(urljoin(next_path, previous), route)

    def test_study_notes_have_unique_source_anchors(self):
        from study import NOTES
        with gzip.open(SOURCE) as stream:
            body = ET.parse(stream).find('.//{*}body')
        matches = {}
        for node in body.iterfind('.//{*}lg'):
            locator = node.get(ID)
            if locator in NOTES:
                matches[locator] = matches.get(locator, 0) + 1
        self.assertEqual(matches, dict.fromkeys(NOTES, 1))
        for locator, (glosses, translation) in NOTES.items():
            self.assertTrue(translation.strip(), locator)
            self.assertTrue(glosses, locator)
            for word, meaning in glosses:
                self.assertTrue(word.strip() and meaning.strip(), locator)

    def test_reading_options_and_cover(self):
        root = Path('dist')
        home = (root / 'index.html').read_text()
        self.assertIn('class="book" href="/mahabharata/"', home)
        self.assertIn('class="book" href="/bhagavad-gita/"', home)
        self.assertIn('src="/optimized/images/covers/bhagavad-gita-240.webp"', home)
        self.assertIn('id="planned-title">Upapurāṇas, Upaniṣads &amp; Vedas', home)
        self.assertIn('class="book book--ramayana" href="/ramayana/"', home)
        home_gallery = home.split('<section class="shelf-section purana-cover-gallery', 1)[1].split('</section>', 1)[0]
        self.assertEqual(home_gallery.count('<a class="book" href='), 18)
        self.assertEqual(home_gallery.count('class="book-summary"'), 18)
        self.assertIn('href="/puranas/brahma/"', home_gallery)
        puranas = (root / 'puranas/index.html').read_text()
        self.assertEqual(puranas.count('class="book purana-cover-card"'), 18)
        gallery = puranas.split('<section class="shelf-section purana-cover-gallery', 1)[1].split('</section>', 1)[0]
        self.assertEqual(gallery.count('class="book-summary"'), 18)
        self.assertIn('class="book-sanskrit" lang="sa">ब्रह्मपुराणम्', puranas)
        self.assertIn('Creation, sacred geography and pilgrimage.', puranas)
        self.assertLess(home.index('id="catalog-title">Itihāsas'), home.index('id="mahapurana-title">The 18 Mahāpurāṇas'))
        self.assertLess(home.index('id="mahapurana-title">The 18 Mahāpurāṇas'), home.index('id="planned-title">Upapurāṇas'))
        self.assertNotIn('Two great epics', home)
        self.assertEqual(home.count('class="status">Planned</span>'), 1)
        self.assertTrue((root / 'optimized/images/vyasa-ganesha-240.webp').stat().st_size > 0)
        self.assertFalse((root / 'ramayana-cover.jpg').exists())
        self.assertFalse((root / 'ramayana-cover.png').exists())
        self.assertTrue((root / 'optimized/images/covers/valmiki-ramayana-240.webp').stat().st_size > 0)
        ramayana = (root / 'ramayana/index.html').read_text()
        self.assertIn('class="ramayana-cover"', ramayana)
        self.assertIn('/optimized/images/covers/valmiki-ramayana-400.webp', ramayana)
        self.assertIn('ramayana-kanda-list', ramayana)
        chapters = list(root.glob('mahabharata/sarit/*/section-*/index.html'))
        self.assertEqual(len(chapters), 2320)
        for chapter in chapters:
            html = chapter.read_text()
            self.assertIn('id="show-iast"', html, chapter)
            if '<section class="study" lang="en"' not in html:
                self.assertIn('id="show-sa" checked', html, chapter)
                self.assertIn('English translation is pending', html, chapter)
                self.assertNotIn('id="show-words"', html, chapter)
            else:
                self.assertIn('id="show-sa" checked', html, chapter)
                self.assertIn('id="show-words"', html, chapter)

    def test_gita_uses_attested_chapters_in_the_same_edition(self):
        root = Path('dist')
        index = (root / 'bhagavad-gita/index.html').read_text()
        links = re.findall(r'href="(/mahabharata/sarit/6/section-[0-9]+/)"><span>Chapter ([0-9]+)</span>', index)
        self.assertEqual([int(number) for _, number in links], list(range(1, 19)))
        for route, number in links:
            chapter = (root / route.strip('/') / 'index.html').read_text()
            self.assertRegex(chapter, rf'भगवद्गीता(?:ध्या|द्या)यः[\s ]+॥[\s ]+{number}[\s ]+॥')
        self.assertIn('धर्मक्षेत्रे कुरुक्षेत्रे', (root / links[0][0].strip('/') / 'index.html').read_text())

    def test_transliteration(self):
        for source, expected in [('धर्मक्षेत्रे', 'dharmakṣetre'), ('अध्यायः', 'adhyāyaḥ'), ('जयम्', 'jayam')]:
            self.assertEqual(transliterate(source), expected)

    def test_all_chapters_against_source(self):
        with gzip.open(SOURCE) as stream:
            body = ET.parse(stream).find('.//{*}body')
        total = 0
        self.assertEqual(len(body), 18)
        for book in body:
            for index, chapter in enumerate(book, 1):
                if not chapter.tag.endswith('}div'):
                    continue
                target = Path(f'dist/mahabharata/sarit/{int(book.get("n"))}/section-{index}/index.html')
                html = target.read_text()
                reader = SanskritReader()
                reader.feed(html)
                groups = chapter.findall('.//{*}lg')
                self.assertEqual(len(groups), len(reader.groups), target)
                for node, (locator, parts) in zip(groups, reader.groups):
                    self.assertEqual(locator, node.get(ID))
                    self.assertEqual(''.join(parts), ''.join(node.itertext()), locator)
                total += len(groups)
        self.assertEqual(total, 98575)

    def test_internal_links_and_release_assets(self):
        root = Path('dist')
        pages = list(root.rglob('*.html'))
        self.assertGreaterEqual(len(pages), 9575 + 109)
        for file in pages:
            url = '/' + file.relative_to(root).as_posix()
            for href in re.findall('href="([^"]+)"', file.read_text()):
                resolved = urlsplit(urljoin(url, href))
                if resolved.netloc:
                    continue
                target = root / resolved.path.lstrip('/')
                if target.is_dir():
                    target /= 'index.html'
                self.assertTrue(target.is_file(), (file, href))
        self.assertTrue((root / '_headers').is_file())
