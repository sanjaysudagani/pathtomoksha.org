#!/usr/bin/env python3
"""Assemble, source-check and report the Vālmīki Rāmāyaṇa Sarga title registry."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import tempfile
from zoneinfo import ZoneInfo

from ramayana import DATA_FILES, load
from ramayana_titles import EXPECTED_KANDAS, TITLE_FILE, load_sarga_titles

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'title-work'
REPORT_JSON = ROOT / 'reports/ramayana-sarga-title-progress.json'
REPORT_MD = ROOT / 'reports/ramayana-sarga-title-progress.md'
VALIDATION_JSON = ROOT / 'reports/ramayana-sarga-title-validation.json'
SOURCE_EDITION_ID = 'tokunaga-smith-baroda-critical-edition'
SOURCE_EDITION = ('Electronic Baroda Critical Edition text identified in the supplied manuscript '
                  'as the Tokunaga/Smith text')


def read_jsonl(path: Path):
    if not path.is_file():
        return []
    rows = []
    for line_number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise SystemExit(f'Invalid JSON at {path}:{line_number}: {exc}')
    return rows


def source_map(corpus):
    return {
        f'{book["slug"]}-{book["number"]}-{sarga["number"]}': {
            'kanda_number': book['number'], 'kanda_slug': book['slug'],
            'kanda_name': book['title'], 'sarga_number': sarga['number'],
            'sarga_id': f'{book["slug"]}-{book["number"]}-{sarga["number"]}',
            'passage_locators': [passage['locator'] for passage in sarga['passages']],
        }
        for book in corpus['books'] for sarga in book['sargas']
    }


def title_drafts():
    rows = []
    for slug, _, _, _ in EXPECTED_KANDAS:
        rows.extend(read_jsonl(WORK / 'drafts' / f'{slug}.jsonl'))
    result = {}
    for row in rows:
        key = row.get('sarga_id')
        if not isinstance(key, str) or key in result:
            raise SystemExit(f'Missing or duplicate draft Sarga ID: {key}')
        if not isinstance(row.get('title'), str) or not row['title'].strip():
            raise SystemExit(f'Empty title draft for {key}')
        result[key] = row
    return result


def translation_payload_sha256(corpus):
    digest = hashlib.sha256()
    for book in corpus['books']:
        for sarga in book['sargas']:
            for passage in sarga['passages']:
                digest.update(passage['locator'].encode('utf-8'))
                for field in ('source', 'iast', 'glosses', 'english'):
                    digest.update(b'\0')
                    digest.update(passage[field].encode('utf-8'))
                digest.update(b'\n')
    return digest.hexdigest()


def assemble():
    corpus = load()
    expected = source_map(corpus)
    drafts = title_drafts()
    missing, extra = sorted(set(expected) - set(drafts)), sorted(set(drafts) - set(expected))
    if missing or extra:
        raise SystemExit(json.dumps({'missing_sargas': missing[:30], 'extra_sargas': extra[:30]}))
    chapters = []
    for key, source in expected.items():
        draft = drafts[key]
        for field in ('kanda_number', 'kanda_slug', 'kanda_name', 'sarga_number', 'sarga_id'):
            if draft.get(field) != source[field]:
                raise SystemExit(f'Source key mismatch for {key}: {field}')
        if draft.get('title_classification') != 'editorial descriptive':
            raise SystemExit(f'Unverified or unsupported Sarga title provenance for {key}')
        if draft.get('authentic_title') is not None:
            raise SystemExit(f'No authenticated Sarga-title source is supplied for {key}')
        evidence = draft.get('evidence_locators')
        if not isinstance(evidence, list) or not evidence or any(x not in source['passage_locators'] for x in evidence):
            raise SystemExit(f'Invalid title evidence locators for {key}')
        if draft.get('review_flags'):
            raise SystemExit(f'Unresolved title review flags for {key}: {draft["review_flags"]}')
        row = {field: source[field] for field in ('kanda_number', 'kanda_slug', 'kanda_name', 'sarga_number', 'sarga_id')}
        row.update({
            'title': draft['title'].strip(),
            'title_classification': 'editorial descriptive',
            'authentic_title': None,
            'authentic_title_status': 'No individual traditional title is encoded in the published selected-edition Sarga data.',
            'episode_id': draft['episode_id'],
            'episode_name': draft['episode_name'],
            'evidence_locators': evidence,
            'validation_status': 'sequentially validated',
            'review_flags': [],
        })
        chapters.append(row)
    title_counts = Counter(row['title'] for row in chapters)
    duplicates = sorted(title for title, count in title_counts.items() if count > 1)
    if duplicates:
        raise SystemExit(f'Duplicate Sarga titles require review: {duplicates[:25]}')
    kandas = [{'number': n, 'slug': slug, 'name': name, 'sarga_count': count}
              for slug, n, name, count in EXPECTED_KANDAS]
    files = {slug: sha256 for slug, sha256 in DATA_FILES}
    registry = {
        'schema_version': 1,
        'source_edition_id': SOURCE_EDITION_ID,
        'source_edition': SOURCE_EDITION,
        'source_note': 'The supplied manuscript identifies the electronic Sanskrit as the Tokunaga/Smith text from the Baroda Critical Edition. The transcription is preserved as supplied and has not been independently corrected.',
        'title_policy': 'English Sarga titles are descriptive editorial aids based on the completed translation and source passages; they are not presented as titles composed by Vālmīki. No Sarga-level traditional title is exposed in the selected project data.',
        'authentic_titles_preserved': 0,
        'editorial_titles': len(chapters),
        'total_sargas': len(chapters),
        'total_passages': corpus['passage_count'],
        'kandas': kandas,
        'translation_files_sha256': files,
        'translation_payload_sha256': translation_payload_sha256(corpus),
        'sargas': chapters,
    }
    TITLE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=TITLE_FILE.parent, delete=False) as stream:
        json.dump(registry, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
        temporary = Path(stream.name)
    temporary.replace(TITLE_FILE)
    validate()
    print(f'Saved and source-validated {len(chapters)} Sarga titles.')


def progress():
    corpus = load()
    expected = source_map(corpus)
    drafts = title_drafts()
    previous = {}
    if REPORT_JSON.is_file():
        try:
            previous = json.loads(REPORT_JSON.read_text(encoding='utf-8'))
        except json.JSONDecodeError:
            previous = {}
    accepted = 0
    if TITLE_FILE.is_file():
        try:
            title_map, _, _ = load_sarga_titles(corpus)
            accepted = len(title_map)
        except (ValueError, json.JSONDecodeError):
            accepted = 0
    draft_counts = Counter(row.get('kanda_slug') for row in drafts.values())
    accepted_counts = Counter(row['kanda_slug'] for row in json.loads(TITLE_FILE.read_text(encoding='utf-8')).get('sargas', [])) if accepted else Counter()
    total_sargas = len(expected)
    result = {
        'updated_at': datetime.now(ZoneInfo('Asia/Kolkata')).isoformat(timespec='seconds'),
        'source_edition': SOURCE_EDITION,
        'total_kandas': len(EXPECTED_KANDAS),
        'total_sargas': total_sargas,
        'accepted_titles': accepted,
        'sargas_awaiting_titles': total_sargas - accepted,
        'draft_candidates_not_yet_accepted': len(set(expected) & set(drafts)) - accepted,
        'authentic_titles_preserved': 0,
        'generated_descriptive_titles': accepted,
        'narrative_sequences_processed': len({(r.get('kanda_slug'), r.get('episode_id')) for r in drafts.values()}),
        'sequential_validation_progress': accepted,
        'kandas': [
            {'number': n, 'slug': slug, 'name': name, 'sargas_total': count,
             'accepted_titles': accepted_counts[slug], 'draft_candidates': draft_counts[slug],
             'remaining': count - accepted_counts[slug],
             'completion_percent': round(100 * accepted_counts[slug] / count, 2)}
            for slug, n, name, count in EXPECTED_KANDAS
        ],
        'website_integration': previous.get('website_integration', 'not yet verified'),
        'production_deployment': previous.get('production_deployment', 'not yet deployed'),
        'public_accessibility_verification': previous.get('public_accessibility_verification', 'not yet verified'),
    }
    REPORT_JSON.parent.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    lines = [
        '# Vālmīki Rāmāyaṇa Sarga-title progress', '',
        f'Updated: {result["updated_at"]} (Asia/Kolkata)', '',
        f'- Kāṇḍas: {result["total_kandas"]}',
        f'- Selected-edition Sargas: {result["total_sargas"]}',
        f'- Accepted titles: {result["accepted_titles"]}/{result["total_sargas"]}',
        f'- Draft candidates not yet accepted: {result["draft_candidates_not_yet_accepted"]}',
        f'- Sargas awaiting accepted titles: {result["sargas_awaiting_titles"]}',
        f'- Authentic titles preserved: {result["authentic_titles_preserved"]}',
        f'- Narrative sequences drafted: {result["narrative_sequences_processed"]}',
        f'- Sequentially validated Sargas: {result["sequential_validation_progress"]}/{result["total_sargas"]}',
        '- Website integration / deployment / public verification: '
        f'{result["website_integration"]} / {result["production_deployment"]} / {result["public_accessibility_verification"]}',
        '', '## Kāṇḍa coverage', '',
        '| Kāṇḍa | Sargas accepted / total | Candidates | Progress |',
        '|---|---:|---:|---:|',
    ]
    lines.extend(f'| {x["name"]} | {x["accepted_titles"]}/{x["sargas_total"]} | {x["draft_candidates"]} | {x["completion_percent"]:.2f}% |'
                 for x in result['kandas'])
    REPORT_MD.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


def validate():
    corpus = load()
    by_id, registry, episodes = load_sarga_titles(corpus)
    progress_state = {}
    if REPORT_JSON.is_file():
        try:
            progress_state = json.loads(REPORT_JSON.read_text(encoding='utf-8'))
        except json.JSONDecodeError:
            progress_state = {}
    duplicates = sorted(title for title, count in Counter(row['title'] for row in registry['sargas']).items() if count > 1)
    word_counts = [len(row['title'].split()) for row in registry['sargas']]
    if duplicates:
        raise SystemExit(f'Duplicate titles require review: {duplicates[:25]}')
    per_kanda = []
    for slug, number, name, expected in EXPECTED_KANDAS:
        rows = [row for row in registry['sargas'] if row['kanda_slug'] == slug]
        per_kanda.append({'number': number, 'slug': slug, 'name': name,
                          'sargas_expected': expected, 'sargas_titled': len(rows),
                          'all_sequentially_validated': all(row['validation_status'] == 'sequentially validated' for row in rows)})
    report = {
        'updated_at': datetime.now(ZoneInfo('Asia/Kolkata')).isoformat(timespec='seconds'),
        'source_edition': registry['source_edition'],
        'source_edition_id': registry['source_edition_id'],
        'translation_files_sha256': registry['translation_files_sha256'],
        'translation_payload_sha256': registry['translation_payload_sha256'],
        'kandas_total': len(per_kanda), 'sargas_expected': 606,
        'sargas_titled': len(by_id), 'sargas_missing': 606 - len(by_id),
        'authentic_titles_preserved': registry['authentic_titles_preserved'],
        'editorial_descriptive_titles': registry['editorial_titles'],
        'narrative_sequences_identified': len(episodes),
        'sequentially_validated_sargas': sum(row['validation_status'] == 'sequentially validated' for row in registry['sargas']),
        'duplicate_title_strings': len(duplicates),
        'titles_outside_5_to_15_words': sum(not 5 <= n <= 15 for n in word_counts),
        'minimum_title_words': min(word_counts), 'maximum_title_words': max(word_counts),
        'kandas': per_kanda,
        'website_integration': progress_state.get('website_integration', 'not yet verified'),
        'production_deployment': progress_state.get('production_deployment', 'not yet deployed'),
        'public_accessibility_verification': progress_state.get('public_accessibility_verification', 'not yet verified'),
    }
    VALIDATION_JSON.parent.mkdir(parents=True, exist_ok=True)
    VALIDATION_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    progress()
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--assemble', action='store_true')
    group.add_argument('--validate', action='store_true')
    group.add_argument('--progress', action='store_true')
    args = parser.parse_args()
    if args.assemble:
        assemble()
    elif args.validate:
        validate()
    else:
        progress()
