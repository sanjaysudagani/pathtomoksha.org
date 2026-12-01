#!/usr/bin/env python3
"""Package the selected Mārkaṇḍeya data and computational resources for CI builds."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'local-translation' / 'markandeya-purana-translation'
OUT = ROOT / 'content' / 'packages' / 'markandeya-publication-data.zip'
INCLUDE = [
    'source/base-numbered-candidates.jsonl',
    'source/structural-unit-candidates.jsonl',
    'source/chapter-source-crosswalk.json',
    'source/SOURCE_INDEX.json',
    'TRANSLATION_PROGRESS.json',
    'TRANSLATION_PROGRESS.md',
    'resources/markandeya_translation_memory.sqlite',
    'resources/markandeya_contextual_synonyms.jsonl',
    'resources/markandeya_vocabulary.json',
    'resources/markandeya_unresolved_forms.json',
    'resources/markandeya_unresolved_lemmas.json',
    'resources/markandeya_repeated_passages.json',
    'resources/sanskrit_analysis_coverage.json',
    'resources/morphology_memory_coverage.json',
    'resources/markandeya_sanskrit_morphology.jsonl',
    'resources/markandeya_memory_linked_morphology.jsonl',
]

def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    missing = [name for name in INCLUDE if not (DATA / name).is_file()]
    if missing:
        raise SystemExit(f'Missing Mārkaṇḍeya publication data: {missing}')
    with ZipFile(OUT, 'w', compression=ZIP_DEFLATED, compresslevel=6) as archive:
        for name in INCLUDE:
            archive.write(DATA / name, name)
        for path in sorted((DATA / 'translations' / 'batches').glob('*.jsonl')):
            archive.write(path, path.relative_to(DATA).as_posix())
        for path in sorted((DATA / 'source' / 'reviews').glob('*')):
            if path.is_file() and path.suffix in {'.json', '.md'}:
                archive.write(path, path.relative_to(DATA).as_posix())
    digest = sha256(OUT.read_bytes()).hexdigest()
    (OUT.with_suffix('.sha256')).write_text(f'{digest}  {OUT.name}\n', encoding='utf-8')
    print(f'Packaged {len(INCLUDE)} control/resource files and '
          f'{len(list((DATA / "translations" / "batches").glob("*.jsonl")))} translation batches: '
          f'{OUT.stat().st_size:,} bytes')

if __name__ == '__main__':
    main()
