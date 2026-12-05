"""Validate and package the local Vedic translations for the public reader.

Usage: python3 scripts/veda_export.py /path/to/local-translation/vedic-translation
The private source tree remains untracked; only the compact, rights-screened
publication package is written into this repository.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date
from pathlib import Path

OUT = Path('content/translations/vedas-publication.json.gz')
REPORT = Path('reports/vedas-publication-manifest.json')
# Source wrappers with an explicit legacy notice requiring separate permission
# stay out of the public package until that conflict is resolved.
WITHHOLD_SOURCE_PATHS = {
    'sources/samaveda/saamaveda_gretil.xml': 'The GRETIL TEI license conflicts with an embedded legacy notice requiring consent for modification/publication.'
}
WITHHOLD_IDS = {
    'AVŚ.Śaunaka.1.1.': 'The GRETIL text is marked reference-only and its reuse terms are not stated clearly in the source manifest.'
}

def relpath(value):
    value=str(value or '').replace('local-translation/vedic-translation/','').lstrip('./')
    return value

def find_source(record, manifest_sources):
    loc=record.get('location',{}); meta=record.get('source_metadata') or {}
    source_file=relpath(meta.get('source_file'))
    if source_file.startswith('sources/shukla-yajurveda/madhyandina/weber_scan_page_'):
        source_file='sources/shukla-yajurveda/madhyandina/weber_1852_vajasaneyi_samhita_ocr.txt'
    if source_file:
        direct=next((s for s in manifest_sources if relpath(s['path'])==source_file),None)
        if direct:return direct
    rid=record.get('id','')
    if rid.startswith('RV.') or loc.get('text')=='Ṛgveda-Saṃhitā': suffix='sources/rigveda/rgveda_gretil.xml'
    elif rid.startswith('AVP.') or loc.get('text')=='Paippalāda Saṃhitā': suffix='sources/atharvaveda/paippalada_gretil.xml'
    elif rid.startswith('GBr.') or loc.get('text')=='Gopatha Brāhmaṇa': suffix='sources/atharvaveda/gopatha_brahmana_gretil.xml'
    elif rid.startswith('SV.PB.') or loc.get('text')=='Pañcaviṃśa Brāhmaṇa': suffix='sources/samaveda/pancavimsha_brahmana.xml'
    elif rid.startswith('SY.') or loc.get('text')=='Vājasaneyi Saṃhitā': suffix='sources/shukla-yajurveda/madhyandina/weber_1852_vajasaneyi_samhita_ocr.txt'
    elif rid.startswith('TS.Taittiriya.'):
        suffix='sources/krishna-yajurveda/taittiriya/ts_1_1_1_wikisource.json'
    elif rid.startswith('KY.Taittiriya.'):
        if 'Wikisource' in rid: suffix='sources/krishna-yajurveda/taittiriya/ts_1_1_1_wikisource.json'
        else: suffix='sources/krishna-yajurveda/taittiriya/titus_ts_1_1.htm'
    elif rid.startswith('AVŚ.Śaunaka.1.2.'):
        suffix='sources/atharvaveda/saunaka/dcs_atharvaveda_saunaka_book01_hymn02.conllu'
    elif loc.get('text')=='Sāmaveda-Saṃhitā': suffix='sources/samaveda/saamaveda_gretil.xml'
    else: return None
    return next((s for s in manifest_sources if relpath(s['path'])==suffix),None)

def extract_tei_credit(source, translation_root):
    path=translation_root/relpath(source['path'])
    if path.suffix.lower()!='.xml' or not path.is_file(): return ''
    try: root=ET.parse(path).getroot()
    except ET.ParseError: return ''
    header=next((e for e in root.iter() if e.tag.endswith('teiHeader')),None)
    if header is None:return ''
    title_stmt=next((e for e in header.iter() if e.tag.endswith('titleStmt')),None)
    source_desc=next((e for e in header.iter() if e.tag.endswith('sourceDesc')),None)
    lines=[]
    if title_stmt is not None:
        title=next((e for e in title_stmt.iter() if e.tag.endswith('title')),None)
        if title is not None: lines.append('Digital title: '+' '.join(''.join(title.itertext()).split()))
        names=[]
        for e in title_stmt.iter():
            if e.tag.endswith(('author','editor','name','persName')):
                value=' '.join(''.join(e.itertext()).split())
                if value and value not in names: names.append(value)
        if names: lines.append('Credits: '+'; '.join(names))
    if source_desc is not None:
        bibs=[' '.join(''.join(e.itertext()).split()) for e in source_desc.iter() if e.tag.endswith(('bibl','biblStruct'))]
        if bibs: lines.append('Edition/source notes: '+'; '.join(dict.fromkeys(bibs)))
    return ' '.join(lines)

def stable_source_id(source):
    path=relpath(source['path'])
    return 'src-'+hashlib.sha256(path.encode()).hexdigest()[:12]

def export(translation_root: Path):
    manifest=json.loads((translation_root/'manifests/source-manifest.json').read_text(encoding='utf-8'))
    sources=manifest['sources']; source_rows={}; records=[]; exclusions=[]; seen=set(); record_veda={}
    for path in sorted((translation_root/'translations').rglob('*.json')):
        try: payload=json.loads(path.read_text(encoding='utf-8'))
        except (OSError,json.JSONDecodeError) as exc: raise ValueError(f'Invalid translation JSON {path}: {exc}') from exc
        for record in payload.get('records',[]):
            rid=record.get('id')
            if not rid: raise ValueError(f'Missing record ID in {path}')
            if rid in seen: raise ValueError(f'Duplicate translation ID: {rid}')
            seen.add(rid)
            record_veda[rid]=record.get('location',{}).get('veda','Unspecified')
            reason=next((why for prefix,why in WITHHOLD_IDS.items() if rid.startswith(prefix)),None)
            metadata=record.get('source_metadata') or record.get('source_provenance') or {}
            source=find_source(record,sources)
            if source and relpath(source['path']) in WITHHOLD_SOURCE_PATHS:
                reason=WITHHOLD_SOURCE_PATHS[relpath(source['path'])]
            if record.get('status')=='source_fragment_incomplete':
                reason='Source passage is explicitly marked incomplete; withheld until its textual boundary is resolved.'
            fields=record.get('fields') or {}
            if not reason and not all(fields.get(k) for k in ('original_sanskrit','roman_transliteration','synonyms','english_translation')):
                reason='One or more of the four reader fields are missing.'
            if not reason and not source:
                reason='Edition or license could not be resolved from the current source manifest.'
            if not reason and not source.get('license'):
                reason='Source reuse terms are not documented.'
            if reason:
                exclusions.append({'id':rid,'reason':reason}); continue
            sid=stable_source_id(source)
            if sid not in source_rows:
                source_rows[sid]={
                    'id':sid,'path':relpath(source['path']),'title':source.get('tei_title') or source.get('edition') or relpath(source.get('path')),
                    'edition':source.get('edition') or '', 'url':source.get('url') or '',
                    'license':source.get('license'),'license_url':source.get('license_url') or '',
                    'source_status':source.get('status') or '',
                    'credit':extract_tei_credit(source,translation_root)}
            src_title=source.get('tei_title') or source.get('edition') or relpath(source.get('path'))
            if 'dcs_atharvaveda' in source.get('path',''): src_title='Digital Corpus of Sanskrit: Atharvaveda (Śaunaka), Book 1, Hymn 2'
            elif 'ts_1_1_1_wikisource' in source.get('path',''): src_title='Taittirīya Saṃhitā, Kāṇḍa 1, Prapāṭhaka 1 (Wikisource revision 400524)'
            source_rows[sid]['title']=src_title
            records.append({
                'id':rid,'source_id':record.get('source_id') or metadata.get('canonical_source_id') or rid,
                'location':record.get('location',{}),'unit_type':record.get('unit_type') or 'Vedic passage',
                'fields':fields,'status':record.get('status') or 'first_pass_unreviewed',
                'review_flags':record.get('review_flags') or [],'source_ref':sid,
                'source_locator':metadata.get('source_section') or metadata.get('source_locator') or record.get('source_id') or rid,
                'source_representation':record.get('source_representation') or metadata.get('source_representation') or '',
                'source_note':metadata.get('transcription_note') or metadata.get('edition_note') or '',
                'accent_status':metadata.get('accent_status') or metadata.get('source_representation') or record.get('source_representation') or 'See cited source.'})
    records.sort(key=lambda r:r['id'])
    counts=Counter(r['location'].get('veda','Unspecified') for r in records)
    excluded_counts=Counter(record_veda.get(x['id'],'Unspecified') for x in exclusions)
    package={'schema_version':1,'generated_on':date.today().isoformat(),'coverage_note':'Partial, source-backed first-pass translation batch; no complete-Veda claim. Upaniṣads are excluded.','records':records,'sources':sorted(source_rows.values(),key=lambda s:s['title']),'exclusions':exclusions}
    OUT.parent.mkdir(parents=True,exist_ok=True); REPORT.parent.mkdir(parents=True,exist_ok=True)
    encoded=json.dumps(package,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode('utf-8')
    with OUT.open('wb') as stream:
        with gzip.GzipFile(fileobj=stream,mode='wb',mtime=0,filename='') as compressed: compressed.write(encoded)
    report={'generated_on':package['generated_on'],'source_record_count':len(seen),'publication_record_count':len(records),'withheld_record_count':len(exclusions),'publication_by_veda':dict(sorted(counts.items())),'withheld_by_veda':dict(sorted(excluded_counts.items())),'source_count':len(source_rows),'sources':package['sources'],'withheld_records':exclusions,'package_sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'package_bytes':OUT.stat().st_size}
    REPORT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('source_record_count','publication_record_count','withheld_record_count','publication_by_veda','withheld_by_veda','source_count','package_bytes')},ensure_ascii=False,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('translation_root',type=Path);args=parser.parse_args();export(args.translation_root.resolve())
