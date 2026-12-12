"""Build a static reader for the licensed, source-linked Vedic translation batch."""
from __future__ import annotations

from edition_notes import vedic_note
import gzip
import json
import re
import unicodedata
from collections import Counter, defaultdict
from html import escape
from pathlib import Path

def natural(value):
    return tuple((0, int(part)) if part.isdigit() else (1, part)
                 for part in re.split(r'(\d+)', str(value)))


PACKAGE = Path('content/translations/vedas-publication.json.gz')
SLUGS = {
    'Ṛgveda': 'rigveda', 'Śukla Yajurveda': 'shukla-yajurveda',
    'Kṛṣṇa Yajurveda': 'krishna-yajurveda', 'Sāmaveda': 'samaveda',
    'Atharvaveda': 'atharvaveda',
}
DIVISIONS = ('maṇḍala', 'kāṇḍa', 'aṣṭaka', 'paṭala', 'pūrva', 'uttara',
             'adhyāya', 'prapāṭhaka', 'anuvāka', 'division', 'subdivision',
             'section', 'sūkta', 'daśati', 'paragraph')
ATOM_KEYS = {'mantra', 'ṛc', 'passage', 'unit', 'pada', 'sentence', 'source_verses'}
LABELS = {
    'maṇḍala':'Maṇḍala', 'kāṇḍa':'Kāṇḍa', 'aṣṭaka':'Aṣṭaka', 'paṭala':'Paṭala',
    'pūrva':'Pūrva', 'uttara':'Uttara', 'adhyāya':'Adhyāya', 'prapāṭhaka':'Prapāṭhaka',
    'anuvāka':'Anuvāka', 'division':'Division', 'subdivision':'Subdivision',
    'section':'Section', 'sūkta':'Sūkta', 'daśati':'Daśati', 'paragraph':'Paragraph',
    'mantra':'Mantra', 'ṛc':'Ṛc', 'passage':'Passage', 'unit':'Unit',
}

def slug(value: object) -> str:
    text = unicodedata.normalize('NFKD', str(value)).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', text).strip('-') or 'unit'

def location_label(location: dict) -> str:
    parts=[]
    for key in DIVISIONS + ('mantra','ṛc','passage','unit'):
        value=location.get(key)
        if value is not None:
            label=LABELS.get(key,key.title())
            if isinstance(value,list): value=', '.join(map(str,value))
            parts.append(f'{label} {value}')
    return ' · '.join(parts) or 'Text unit'

def division_values(location: dict) -> tuple[tuple[str,str], ...]:
    return tuple((key, str(location[key])) for key in DIVISIONS if key in location)

def grouping_values(location: dict) -> tuple[tuple[str,str], ...]:
    vals=division_values(location)
    if len(vals)>1:
        # Drop the terminal paragraph/mantra/verse identifier. The page still
        # presents that authentic identifier on every passage card.
        if vals[-1][0] in ATOM_KEYS or vals[-1][0]=='paragraph':
            return vals[:-1]
        return vals
    if vals and vals[0][0] in ATOM_KEYS:
        return ()
    return vals

def source_title(source: dict) -> str:
    return source.get('tei_title') or source.get('edition') or source.get('title') or source.get('path','Vedic source')

def citation(source: dict) -> str:
    return source.get('edition') or source_title(source)

def build_vedas(page, root: Path) -> dict:
    """Render the publication package; return page and record counts."""
    package=root/PACKAGE
    with gzip.open(package,'rt',encoding='utf-8') as stream:
        data=json.load(stream)
    records=data['records']; sources={s['id']:s for s in data['sources']}
    by_veda=defaultdict(list)
    for record in records:
        by_veda[record['location']['veda']].append(record)
    page('vedas','Vedic Texts',_overview(by_veda))
    page('vedas/sources','Vedic Texts: Sources & Licensing',_sources_page(data['sources'],data.get('exclusions',[])))
    generated=0
    for veda in sorted(by_veda,key=lambda v: list(SLUGS).index(v) if v in SLUGS else 99):
        vslug=SLUGS.get(veda,slug(veda)); workgroups=defaultdict(list)
        for r in by_veda[veda]:
            loc=r['location']; k=(loc.get('text','Unspecified text'),loc.get('śākhā','Unspecified recension'))
            workgroups[k].append(r)
        page(f'vedas/{vslug}',veda,_veda_index(veda,workgroups,vslug))
        for (text,recension),rs in sorted(workgroups.items()):
            tslug=slug(text); rslug=slug(recension)
            root_path=f'vedas/{vslug}/{tslug}/{rslug}'
            groups=defaultdict(list)
            for r in rs: groups[grouping_values(r['location'])].append(r)
            page(root_path,f'{text} · {recension}',_text_index(veda,text,recension,rs,groups,root_path,sources))
            ordered = sorted(groups.items(), key=lambda kv: tuple((k, natural(v)) for k,v in kv[0]))
            paths = [root_path + '/' + ('/'.join(f'{slug(k)}-{slug(v)}' for k,v in vals) or 'text-units')
                     for vals, _ in ordered]
            for index, (values, group) in enumerate(ordered):
                gp = paths[index]
                previous = f'<a href="/{paths[index-1]}/">← Previous</a>' if index else ''
                following = f'<a href="/{paths[index+1]}/">Next →</a>' if index+1 < len(paths) else ''
                pager = (f'<nav class="pager" aria-label="Text divisions">{previous}'
                         f'<a href="/{root_path}/">All divisions</a>{following}</nav>')
                title=' · '.join(f'{LABELS.get(k,k.title())} {v}' for k,v in values) if values else text
                page(gp,f'{text} · {title}',_section_page(veda,text,recension,group,gp,sources) + pager)
                generated+=1
    return {'records':len(records),'sections':generated,'texts':sum(len(x) for x in by_veda.values())}

def _overview(by_veda):
    cards=[]
    for veda in SLUGS:
        rs=by_veda.get(veda,[])
        if not rs: continue
        cards.append(f'<article class="veda-card"><p class="eyebrow">{len(rs):,} published passages</p><h2><a href="/vedas/{SLUGS[veda]}/">{escape(veda)}</a></h2><p>{len({(r["location"].get("text"),r["location"].get("śākhā")) for r in rs})} text and recension collections</p></article>')
    return ('<section class="page-intro"><p class="eyebrow">Vedic library · partial coverage</p><h1>Vedic texts</h1>'
            '<p>Browse source-linked first-pass translations from the available Saṃhitās and Brāhmaṇa texts. These are partial collections; the listed pages do not imply that a Veda or recension is complete. Upaniṣads are excluded from this Vedic translation collection.</p>'
            '<p><a href="/vedas/sources/">Sources, editions, and reuse terms</a></p></section><section class="veda-grid" aria-label="Veda collections">'+''.join(cards)+'</section>')

def _veda_index(veda,groups,vslug):
    cards=[]
    for (text,rec),rs in sorted(groups.items()):
        cards.append(f'<article class="veda-card"><p class="eyebrow">{len(rs):,} passages</p><h2><a href="/vedas/{vslug}/{slug(text)}/{slug(rec)}/">{escape(text)}</a></h2><p>Recension: {escape(rec)}</p><p>{escape(_coverage_note(rs))}</p></article>')
    return (f'<nav class="breadcrumbs"><a href="/vedas/">Vedic texts</a></nav><section class="page-intro"><p class="eyebrow">Veda collection · partial coverage</p><h1>{escape(veda)}</h1><p>Only the works and recensions listed here have published records. First-pass translations remain subject to specialist review.</p></section><section class="veda-grid">'+''.join(cards)+'</section>')

def _coverage_note(rs):
    statuses=Counter(r.get('status','first-pass') for r in rs)
    return f'{len(rs)} source-linked records; {sum(statuses.values())} first-pass or reviewed records.'

def _text_index(veda,text,rec,rs,groups,root_path,sources):
    rows=[]
    for vals,group in sorted(groups.items(),key=lambda kv: tuple((k,natural(v)) for k,v in kv[0])):
        suffix='/'.join(f'{slug(k)}-{slug(v)}' for k,v in vals) if vals else 'text-units'
        label=' · '.join(f'{LABELS.get(k,k.title())} {v}' for k,v in vals) if vals else 'Text units'
        rows.append(f'<li><a href="/{root_path}/{suffix}/">{escape(label)}</a><span>{len(group)} records</span></li>')
    source_ids=sorted({r.get('source_ref') for r in rs if r.get('source_ref')})
    source_html=''.join(_source_citation(sources[sid]) for sid in source_ids if sid in sources)
    return (f'<nav class="breadcrumbs"><a href="/vedas/">Vedic texts</a> · <a href="/vedas/{SLUGS.get(veda,slug(veda))}/">{escape(veda)}</a></nav>'
            f'<section class="page-intro"><p class="eyebrow">{escape(veda)} · {escape(rec)}</p><h1>{escape(text)}</h1><p>{len(rs):,} source-linked passages in this partial collection. Original textual numbering is preserved.</p></section>'
            '<section class="vedic-section-index"><h2>Text divisions</h2><ul class="division-list">'+''.join(rows)+'</ul></section>'
            f'<section><h2>Source and license</h2>{source_html}</section>')

def _section_page(veda,text,rec,records,path,sources):
    bread=f'<nav class="breadcrumbs"><a href="/vedas/">Vedic texts</a> · <a href="/vedas/{SLUGS.get(veda,slug(veda))}/">{escape(veda)}</a> · <a href="/vedas/{SLUGS.get(veda,slug(veda))}/{slug(text)}/{slug(rec)}/">{escape(text)}</a></nav>'
    cards=[];source_ids=set()
    for r in sorted(records,key=lambda r:tuple(natural(r['location'].get(k,'')) for k in DIVISIONS+('mantra','ṛc','passage','unit'))):
        f=r['fields']; rid=slug(r['id']); source_ids.add(r.get('source_ref'))
        synonyms=''.join(f'<li><b lang="sa-Latn">{escape(s["form"])}</b><span> — {escape(s["contextual_meaning"])}</span></li>' for s in f['synonyms'])
        flags=r.get('review_flags') or []
        accent_note=r.get('accent_status') or r.get('source_representation') or ''
        source_note=r.get('source_note') or ''
        source_note_html=f'<p class="vedic-accent-note">Textual note: {escape(vedic_note(source_note))}</p>' if source_note else ''
        accent_html=f'<p class="vedic-accent-note">Source/script note: {escape(vedic_note(accent_note))}</p>' if accent_note else ''
        review=(f'<details class="vedic-review"><summary>Review notes ({len(flags)})</summary><ul>'+''.join(f'<li>{escape(vedic_note(x))}</li>' for x in flags)+'</ul></details>') if flags else ''
        cards.append(f'<article class="vedic-record" id="{rid}"><h2 class="vedic-locator"><a href="#{rid}">{escape(location_label(r["location"]))} · {escape(r["id"])}</a></h2><div class="vedic-field"><h3>Original Sanskrit</h3><p class="vedic-sanskrit" lang="sa">{escape(f["original_sanskrit"])}</p></div><div class="vedic-field"><h3>Roman transliteration</h3><p class="vedic-iast" lang="sa-Latn">{escape(f["roman_transliteration"])}</p></div><div class="vedic-field"><h3>Contextual synonyms</h3><ul class="vedic-synonyms">{synonyms}</ul></div><div class="vedic-field vedic-translation"><h3>English translation</h3><p>{escape(f["english_translation"])}</p></div>{accent_html}{source_note_html}{review}</article>')
    source_html=''.join(_source_citation(sources[sid]) for sid in sorted(source_ids) if sid in sources)
    search='<label class="vedic-search">Find within this division <input type="search" data-vedic-filter placeholder="Sanskrit, IAST, or English"></label><p data-vedic-count aria-live="polite"></p>' if len(records)>5 else ''
    return f'{bread}<section class="page-intro"><p class="eyebrow">{escape(veda)} · {escape(rec)}</p><h1>{escape(text)}</h1><p>{len(records)} source-linked records; the original numbering is shown above each passage. English is first-pass and specialist review is pending.</p></section>{search}<section class="vedic-reader">'+''.join(cards)+'</section><section><h2>Source and license</h2>'+source_html+'</section>'

def _source_citation(source, extended=False):
    title=escape(vedic_note(source_title(source))); url=source.get('url'); lic=escape(source.get('license','Rights status documented in source record.')); license_url=source.get('license_url')
    cite=f'<a href="{escape(url,quote=True)}" rel="noreferrer">{title}</a>' if url else title
    license_html=f'<a href="{escape(license_url,quote=True)}" rel="noreferrer">{lic}</a>' if license_url else lic
    edition=escape(vedic_note(source.get('edition','')))
    credit=escape(vedic_note(source.get('credit',''))) if extended else ''
    return f'<p class="source-citation">{cite}. {edition + ". " if edition else ""}{credit + ". " if credit else ""}License: {license_html}.</p>'

def _sources_page(sources, exclusions):
    rows=[]
    for s in sources:
        rows.append(f'<li>{_source_citation(s,extended=True)}</li>')
    hidden=''.join(f'<li><code>{escape(x.get("id",""))}</code>: {escape(vedic_note(x.get("reason","Not included in this edition.")))}</li>' for x in exclusions)
    return ('<nav class="breadcrumbs"><a href="/vedas/">Vedic texts</a></nav><section class="page-intro"><p class="eyebrow">Attribution and reuse terms</p><h1>Sources &amp; licensing</h1><p>Each listed work is linked to its digital or printed edition and the reuse terms recorded for the edition used. Source status is not a claim of complete textual coverage or independent scholarly review. Generated Devanāgarī is identified as a script conversion where the source does not supply it; available accents are preserved in the IAST field.</p></section><ol class="source-list">'+''.join(rows)+'</ol>'+('<details><summary>Passages excluded from this edition</summary><ul>'+hidden+'</ul></details>' if exclusions else ''))
