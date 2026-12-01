"""Load and validate editorial Sarga titles for the selected Rāmāyaṇa edition."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TITLE_FILE = ROOT / 'content/translations/ramayana/sarga-titles.json'
EXPECTED_KANDAS = (
    ('bala', 1, 'Bāla Kāṇḍa', 76),
    ('ayodhya', 2, 'Ayodhyā Kāṇḍa', 111),
    ('aranya', 3, 'Araṇya Kāṇḍa', 71),
    ('kishkindha', 4, 'Kiṣkindhā Kāṇḍa', 66),
    ('sundara', 5, 'Sundara Kāṇḍa', 66),
    ('yuddha', 6, 'Yuddha Kāṇḍa', 116),
    ('uttara', 7, 'Uttara Kāṇḍa', 100),
)


def load_sarga_titles(corpus, path: Path = TITLE_FILE):
    """Validate title coverage against the checked translation inventory."""
    if not path.is_file():
        raise ValueError(f'Missing Rāmāyaṇa Sarga title registry: {path}')
    registry = json.loads(path.read_text(encoding='utf-8'))
    if registry.get('schema_version') != 1:
        raise ValueError('Unsupported Rāmāyaṇa Sarga title registry schema')
    if registry.get('source_edition_id') != 'tokunaga-smith-baroda-critical-edition':
        raise ValueError('Rāmāyaṇa Sarga titles target an unexpected source edition')
    expected_kandas = [
        {'number': n, 'slug': slug, 'name': name, 'sarga_count': count}
        for slug, n, name, count in EXPECTED_KANDAS
    ]
    if registry.get('kandas') != expected_kandas:
        raise ValueError('Rāmāyaṇa title registry Kāṇḍa inventory differs from the selected edition')
    rows = registry.get('sargas')
    if not isinstance(rows, list) or len(rows) != 606 or corpus.get('sarga_count') != 606:
        raise ValueError('Rāmāyaṇa title registry must cover all 606 selected-edition Sargas')
    books = {book['slug']: book for book in corpus['books']}
    by_id = {}
    episodes = {}
    for row in rows:
        slug = row.get('kanda_slug')
        book = books.get(slug)
        number = row.get('sarga_number')
        if not book or not isinstance(number, int) or not 1 <= number <= len(book['sargas']):
            raise ValueError(f'Invalid Rāmāyaṇa title location: {slug}:{number}')
        source = book['sargas'][number - 1]
        expected_id = f'{slug}-{book["number"]}-{number}'
        if (row.get('kanda_number') != book['number'] or row.get('kanda_name') != book['title']
                or row.get('sarga_id') != expected_id):
            raise ValueError(f'Rāmāyaṇa title key differs from source order: {expected_id}')
        if expected_id in by_id:
            raise ValueError(f'Duplicate Rāmāyaṇa Sarga title: {expected_id}')
        title = row.get('title')
        if not isinstance(title, str) or not title.strip():
            raise ValueError(f'Empty Rāmāyaṇa Sarga title: {expected_id}')
        classification = row.get('title_classification')
        if classification not in ('editorial descriptive', 'authentic traditional'):
            raise ValueError(f'Invalid title classification for {expected_id}')
        authentic = row.get('authentic_title')
        if classification == 'authentic traditional' and not isinstance(authentic, dict):
            raise ValueError(f'Authentic title lacks source attestation: {expected_id}')
        if classification == 'editorial descriptive' and authentic is not None:
            raise ValueError(f'Editorial title has unverified authentic-title data: {expected_id}')
        evidence = row.get('evidence_locators')
        locators = {unit['locator'] for unit in source['passages']}
        if (not isinstance(evidence, list) or not evidence
                or any(locator not in locators for locator in evidence)):
            raise ValueError(f'Invalid supporting passage locators for {expected_id}')
        if row.get('validation_status') != 'sequentially validated':
            raise ValueError(f'Unreviewed title cannot enter public build: {expected_id}')
        episode_id = row.get('episode_id')
        episode_name = row.get('episode_name')
        if not isinstance(episode_id, str) or not episode_id.strip() or not isinstance(episode_name, str) or not episode_name.strip():
            raise ValueError(f'Missing editorial narrative episode for {expected_id}')
        key = (slug, episode_id)
        episode = episodes.setdefault(key, {'episode_id': episode_id, 'name': episode_name,
                                             'kanda_slug': slug, 'kanda_name': book['title'],
                                             'sarga_numbers': []})
        if episode['name'] != episode_name:
            raise ValueError(f'Inconsistent episode name for {slug}:{episode_id}')
        episode['sarga_numbers'].append(number)
        by_id[expected_id] = row
    expected_ids = {f'{slug}-{n}-{i}' for slug, n, _, count in EXPECTED_KANDAS for i in range(1, count + 1)}
    if set(by_id) != expected_ids:
        missing = sorted(expected_ids - set(by_id))
        extra = sorted(set(by_id) - expected_ids)
        raise ValueError(f'Rāmāyaṇa Sarga title coverage mismatch; missing={missing[:8]}, extra={extra[:8]}')
    for episode in episodes.values():
        episode['sarga_numbers'].sort()
        episode['start_sarga'] = episode['sarga_numbers'][0]
        episode['end_sarga'] = episode['sarga_numbers'][-1]
        if episode['sarga_numbers'] != list(range(episode['start_sarga'], episode['end_sarga'] + 1)):
            raise ValueError(f'Editorial episode must form a consecutive sequence: {episode["kanda_slug"]}:{episode["episode_id"]}')
    if registry.get('total_sargas') != 606:
        raise ValueError('Rāmāyaṇa title registry total is incorrect')
    if registry.get('authentic_titles_preserved') != sum(row['title_classification'] == 'authentic traditional' for row in rows):
        raise ValueError('Rāmāyaṇa authentic-title count does not match the registry')
    return by_id, registry, list(episodes.values())
