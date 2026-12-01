#!/usr/bin/env python3
"""Compare every built Rāmāyaṇa Sarga page with its accepted title registry."""
from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

from ramayana import load
from ramayana_titles import load_sarga_titles

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'


class PageAudit(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.h1 = []
        self.anchor = None
        self.links = []
        self.search_terms = []
        self.locators = set()
        self.canonical = None
        self.meta = {}
        self.text = []
        self._in_h1 = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'h1':
            self._in_h1 = True
            self.h1.append('')
        elif tag == 'a':
            self.anchor = {'href': attrs.get('href'), 'rel': attrs.get('rel'), 'text': ''}
        elif tag == 'article' and attrs.get('id'):
            self.locators.add(attrs['id'])
        elif tag == 'link' and attrs.get('rel') == 'canonical':
            self.canonical = attrs.get('href')
        elif tag == 'meta':
            key = attrs.get('name') or attrs.get('property')
            if key:
                self.meta[key] = attrs.get('content', '')
        if tag == 'a' and attrs.get('data-search-terms') is not None:
            self.search_terms.append(attrs['data-search-terms'])

    def handle_endtag(self, tag):
        if tag == 'h1':
            self._in_h1 = False
        elif tag == 'a' and self.anchor is not None:
            self.links.append(self.anchor)
            self.anchor = None

    def handle_data(self, data):
        self.text.append(data)
        if self._in_h1 and self.h1:
            self.h1[-1] += data
        if self.anchor is not None:
            self.anchor['text'] += data


def read_page(path: Path):
    if not path.is_file():
        raise SystemExit(f'Missing built page: {path.relative_to(DIST)}')
    parser = PageAudit()
    parser.feed(path.read_text(encoding='utf-8'))
    return parser


def verify():
    corpus = load()
    titles, registry, _ = load_sarga_titles(corpus)
    books_by_slug = {book['slug']: book for book in corpus['books']}
    expected_routes = {'/ramayana/'}
    collection = read_page(DIST / 'ramayana' / 'index.html')
    if collection.h1 != ['Vālmīki Rāmāyaṇa'] or 'descriptive editorial reading aids' not in ''.join(collection.text):
        raise SystemExit('Rāmāyaṇa landing page is missing its title or editorial-heading note')
    checked = 0
    for book in corpus['books']:
        slug = book['slug']
        index_route = f'/ramayana/{slug}/'
        expected_routes.add(index_route)
        index = read_page(DIST / 'ramayana' / slug / 'index.html')
        if len(index.search_terms) != len(book['sargas']):
            raise SystemExit(f'{slug}: built Sarga index has {len(index.search_terms)} searchable links, expected {len(book["sargas"])}')
        if index.canonical != 'https://pathtomoksha.org' + index_route:
            raise SystemExit(f'{slug}: incorrect canonical URL')
        if ('Vālmīki Rāmāyaṇa' not in index.meta.get('description', '')
                or not index.meta.get('og:title', '').endswith('· Path to Moksha')):
            raise SystemExit(f'{slug}: missing Rāmāyaṇa SEO metadata')
        expected_episode_terms = [titles[f'{slug}-{book["number"]}-{sarga["number"]}']['episode_name']
                                  for sarga in book['sargas']]
        if index.search_terms != expected_episode_terms:
            raise SystemExit(f'{slug}: title index search terms differ from the episode registry')
        for sarga in book['sargas']:
            number = sarga['number']
            sarga_id = f'{slug}-{book["number"]}-{number}'
            row = titles[sarga_id]
            route = f'/ramayana/{slug}/sarga-{number:03}/'
            expected_routes.add(route)
            page = read_page(DIST / route.strip('/') / 'index.html')
            label = f'Sarga {number} — {row["title"]}'
            if page.h1 != [label]:
                raise SystemExit(f'{route}: built heading does not match the title registry: {page.h1!r}')
            if page.canonical != 'https://pathtomoksha.org' + route:
                raise SystemExit(f'{route}: incorrect canonical URL')
            if ('Vālmīki Rāmāyaṇa' not in page.meta.get('description', '')
                    or not page.meta.get('og:title', '').endswith('· Path to Moksha')):
                raise SystemExit(f'{route}: missing Rāmāyaṇa SEO metadata')
            expected_locators = {passage['locator'] for passage in sarga['passages']}
            if page.locators != expected_locators:
                raise SystemExit(f'{route}: passage locator set differs from selected-edition source data')
            previous = None
            following = None
            book_index = book['number'] - 1
            if number > 1:
                previous = f'/ramayana/{slug}/sarga-{number - 1:03}/'
            elif book_index > 0:
                prev_book = corpus['books'][book_index - 1]
                previous = f'/ramayana/{prev_book["slug"]}/sarga-{len(prev_book["sargas"]):03}/'
            if number < len(book['sargas']):
                following = f'/ramayana/{slug}/sarga-{number + 1:03}/'
            elif book_index + 1 < len(corpus['books']):
                next_book = corpus['books'][book_index + 1]
                following = f'/ramayana/{next_book["slug"]}/sarga-001/'
            for direction, expected in (('prev', previous), ('next', following)):
                actual = next((link for link in page.links if link['rel'] == direction), None)
                if expected is None:
                    if actual is not None:
                        raise SystemExit(f'{route}: unexpected {direction} link {actual["href"]}')
                    continue
                actual_url = urljoin('https://pathtomoksha.org' + route, actual['href']) if actual else None
                expected_url = 'https://pathtomoksha.org' + expected if expected else None
                if actual is None or actual_url != expected_url:
                    raise SystemExit(f'{route}: {direction} link mismatch: {actual!r}, expected {expected}')
                target = expected.strip('/')
                target_parts = target.split('/')
                target_slug = target_parts[1]
                target_number = int(target_parts[2].removeprefix('sarga-'))
                target_row = titles[f'{target_slug}-{books_by_slug[target_slug]["number"]}-{target_number}']
                if target_row['title'] not in actual['text']:
                    raise SystemExit(f'{route}: {direction} link omits the neighboring Sarga title')
            checked += 1
    if checked != registry['total_sargas'] or checked != 606:
        raise SystemExit(f'Checked {checked} built pages, expected all 606 Sargas')
    sitemap = (DIST / 'sitemap.xml').read_text(encoding='utf-8')
    missing = sorted(route for route in expected_routes if f'https://pathtomoksha.org{route}</loc>' not in sitemap)
    if missing:
        raise SystemExit(f'Rāmāyaṇa routes missing from sitemap: {missing[:10]}')
    print(f'Verified all {checked} Sarga pages against the title registry, source locators, canonical URLs, sequence navigation and sitemap.')


if __name__ == '__main__':
    verify()
