"""Build local reading pages from the frozen Kumbhakonam TEI edition."""
from collections import Counter
from hashlib import sha256
from html import escape
from pathlib import Path
import gzip
import json
import unicodedata
from study import NOTES, study_html
import xml.etree.ElementTree as ET
from library_pages import gita_page, home, source_page, works_in_progress_page
from source_locators import UNIT_TAGS, XML_ID as ID, source_units, unit_locator
from mahabharata_titles import load_title_registry

SOURCE = Path('sources/mahabharata-devanagari.xml.gz')
HASH = '35f6808ac45c6ee7386db70afea1f79f4b83a60760904c308fcea0bff2272100'
PARVAS = ('Ādi', 'Sabhā', 'Araṇya', 'Virāṭa', 'Udyoga', 'Bhīṣma', 'Droṇa', 'Karṇa', 'Śalya',
          'Sauptika', 'Strī', 'Śānti', 'Anuśāsana', 'Āśvamedhika', 'Mausala', 'Āśramavāsika',
          'Mahāprasthānika', 'Svargārohaṇa')
CREDIT = '''<footer><p>Southern recension, Kumbhakonam edition. Digital transcription by the Sansknet team led by Shrinivasa Varakhedi. TEI preparation by Patrick McAllister and Dominik Wujastyk. Chapter layout and automatic transliteration by Path to Moksha.</p><a href="https://github.com/sarit/SARIT-corpus/blob/master/mahabharata-devanagari.xml">SARIT source</a> · <a rel="license" href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a></footer>'''
CONSONANTS = dict(zip('कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळ',
    'k kh g gh ṅ c ch j jh ñ ṭ ṭh ḍ ḍh ṇ t th d dh n p ph b bh m y r l v ś ṣ s h ḷ'.split()))
SIGNS = dict(zip('ािीुूृॄॢॣेैोौ', 'ā i ī u ū ṛ ṝ ḷ ḹ e ai o au'.split()))
OTHER = dict(zip('अआइईउऊऋॠऌॡएऐओऔंःँऽॐ।॥', 'a ā i ī u ū ṛ ṝ ḷ ḹ e ai o au ṃ ḥ m̐ ’ oṃ | ||'.split()))
OTHER.update(zip('०१२३४५६७८९', '0123456789'))
CONSONANTS['ऱ'] = 'ṟ'

def transliterate(value):
    out = []
    pending = False
    for char in value:
        if char == '़':
            out.append('\u0323')
            continue
        if pending and char not in SIGNS and char != '्':
            out.append('a')
        pending = char in CONSONANTS
        out.append(CONSONANTS.get(char, SIGNS.get(char, OTHER.get(char, '' if char == '्' else char))))
    return ''.join(out) + ('a' if pending else '')

def render(node, counts, book, path, translations=None, deferred=None, unit_depth=0,
           nested_titles=None):
    tag = node.tag.split('}')[-1]
    counts[tag] += 1
    if tag == 'lb':
        if node.attrib or len(node) or node.text:
            raise ValueError('Unexpected content in a TEI line break')
        return '<br>'
    root_render = deferred is None
    translations = translations or {}
    nested_titles = nested_titles or {}
    deferred = [] if deferred is None else deferred
    children = ''.join(render(child, counts, book, path + (i,), translations, deferred,
                              unit_depth + (1 if tag in UNIT_TAGS else 0), nested_titles) + escape(child.tail or '')
                       for i, child in enumerate(node, 1))
    content = escape(node.text or '') + children
    nested_title = nested_titles.get(node.get(ID)) if tag == 'div' else None
    if nested_title:
        number = nested_title.get('chapter_number')
        label = f'Nested chapter {number}' if number is not None else 'Interpolated source chapter'
        content = (f'<p class="editorial-subdivision-title" lang="en"><strong>{escape(label)} · editorial heading:</strong> '
                   f'{escape(nested_title["title"])}</p>' + content)
    locator = unit_locator(node, book, path) if tag in UNIT_TAGS else node.get(ID, '')
    anchor = f' id="{escape(locator, quote=True)}"' if locator else ''
    unit = f' data-source-unit="{tag}"' if tag in UNIT_TAGS else ''
    if tag == 'lg':
        lines = [' '.join(''.join(line.itertext()).split()) for line in node.findall('{*}l')]
        translation = translations.get(locator)
        saved_iast = translation.get('iast') if translation else None
        latin = ('<br>'.join(escape(line) for line in saved_iast.splitlines())
                 if saved_iast else '<br>'.join(escape(transliterate(line)) for line in lines))
        study = study_html(locator, translation)
        iast_unit = (f' data-iast-unit="{escape(locator, quote=True)}"'
                     if translation and saved_iast else '')
        reference = f'<a href="#{escape(locator, quote=True)}">{escape(locator)}</a>' if locator else ""
        if unit_depth:
            rendered = f'<div class="nested-verse"{anchor}{unit}><div class="sanskrit" lang="sa">{content}</div></div>'
            if translation:
                deferred.append(supplemental_translation(locator, translation))
            return rendered + (''.join(deferred) if root_render else '')
        source_label = (f'<small class="field-label" data-field-unit="{escape(locator, quote=True)}">Original Sanskrit:</small>'
                        if translation else '')
        roman_label = (f'<span class="field-label" data-field-unit="{escape(locator, quote=True)}">Roman transliteration:</span> '
                       if translation else '')
        rendered = (f'<article class="verse"{anchor}{unit}><small>{reference}</small>'
                    f'<div class="sanskrit" lang="sa">{source_label}{content}</div>'
                    f'<p class="iast" lang="sa-Latn"{iast_unit}>{roman_label}<i>{latin}</i></p>{study}</article>')
        return rendered + (''.join(deferred) if root_render else '')
    element = {'head':'h2', 'p':'p', 'l':'div', 'div':'section','note':'aside'}.get(tag,'span')
    if tag == 'p' and any(child.tag.endswith('}note') for child in node):
        element = 'div'
        unit += ' class="source-prose"'
    rendered = f'<{element}{anchor}{unit} lang="sa">{content}</{element}>'
    translation = translations.get(locator)
    if translation:
        saved_iast = '<br>'.join(escape(line) for line in translation['iast'].splitlines())
        iast_unit = escape(locator, quote=True)
        fields = (f'<p class="iast" lang="sa-Latn" data-iast-unit="{iast_unit}">'
                  f'<span class="field-label" data-field-unit="{iast_unit}">Roman transliteration:</span> <i>{saved_iast}</i></p>'
                  + study_html(locator, translation))
        if unit_depth:
            deferred.append(supplemental_translation(locator, translation))
        else:
            rendered = (f'<small class="field-label" data-field-unit="{iast_unit}">Original Sanskrit:</small>'
                        + rendered + fields)
    return rendered + (''.join(deferred) if root_render else '')

def supplemental_translation(locator, translation):
    saved_iast = '<br>'.join(escape(line) for line in translation['iast'].splitlines())
    escaped_locator = escape(locator, quote=True)
    return (f'<article class="supplemental-translation"><small><a href="#{escaped_locator}">{escape(locator)}</a></small>'
            f'<div class="sanskrit" lang="sa"><small class="field-label" data-field-unit="{escaped_locator}">Original Sanskrit:</small>{escape(translation["source"])}</div>'
            f'<p class="iast" lang="sa-Latn" data-iast-unit="{escaped_locator}">'
            f'<span class="field-label" data-field-unit="{escaped_locator}">Roman transliteration:</span> <i>{saved_iast}</i></p>'
            + study_html(locator, translation) + '</article>')

def translated_unit_count(node, book, path, translations):
    tag = node.tag.split('}')[-1]
    count = 0
    if tag in UNIT_TAGS:
        locator = unit_locator(node, book, path)
        count += int(locator in translations or (tag == 'lg' and locator in NOTES))
    for index, child in enumerate(node, 1):
        count += translated_unit_count(child, book, path + (index,), translations)
    return count

def title_for_node(node, book, source_section, chapter_titles):
    locator = node.get(ID)
    row = chapter_titles.get((book, source_section)) if locator else None
    if row:
        return f'Chapter {row["chapter_number"]} — {row["title"]}'
    heading = node.find('{*}head')
    text = ' '.join(''.join(heading.itertext()).split()) if heading is not None else ''
    if text.startswith('अध्यायः '):
        return 'Chapter ' + text.split(' ', 1)[1].lstrip('0')
    return text or 'Closing material'

def build_corpus(page, study_link=True, translations=None):
    translations = translations or {}
    with gzip.open(SOURCE, 'rb') as stream:
        raw = stream.read()
    if sha256(raw).hexdigest() != HASH:
        raise ValueError('SARIT snapshot checksum mismatch')
    body = ET.fromstring(raw).find('.//{*}body')
    chapter_titles, nested_titles, _ = load_title_registry(body)
    if translations:
        canonical = {unit.locator: unit for unit in source_units(body)}
        for locator, entry in translations.items():
            unit = canonical.get(locator)
            if (not unit or unit.book != entry['book'] or unit.section != entry['section']
                    or sha256(unit.source.encode('utf-8')).hexdigest() != entry['source_sha256']
                    or ('source' in entry and unit.source != entry['source'])
                    or ('iast' in entry and unicodedata.normalize('NFC', transliterate(unit.source)) != entry['iast'])):
                raise ValueError(f'Mahābhārata translation no longer matches its source: {locator}')
    books, records, counts = [], [], Counter()
    gita_chapters = []
    for book in body:
        number = int(book.get('n'))
        path = f'mahabharata/sarit/{number}'
        label = PARVAS[number - 1] + ' Parva'
        sections = [i for i, child in enumerate(book) if child.tag.endswith('}div')]
        assert number == len(records) + 1
        entries = []
        chapters = closing = 0
        before = counts['lg']
        for seq, node in enumerate(book):
            if not node.tag.endswith('}div'):
                entries.append(f'<li class="chapter-frontmatter">{render(node, counts, number, (seq+1,), translations)}</li>')
                continue
            locator = node.get(ID)
            if locator:
                chapters += 1
            else:
                assert node.get('type') == 'closing'
                closing += 1
            heading = node.find('{*}head')
            title = ' '.join(''.join(heading.itertext()).split()) if heading is not None else locator or 'Closing material'
            if title.startswith('अध्यायः '):
                title = 'Chapter ' + title.split(' ', 1)[1].lstrip('0')
            chapter_title = chapter_titles.get((number, seq + 1)) if locator else None
            if chapter_title:
                title = f'Chapter {chapter_title["chapter_number"]} — {chapter_title["title"]}'
            source_gap_badge = ('<small>Source text unavailable · provisional title</small>'
                                if chapter_title and chapter_title.get('source_evidence_status') == 'unavailable'
                                else '')
            position = sections.index(seq)
            links = []
            if position:
                previous_node = book[sections[position-1]]
                previous_title = title_for_node(previous_node, number, sections[position-1] + 1,
                                                chapter_titles)
                links.append(f'<a rel="prev" href="../section-{sections[position-1]+1}/">← {escape(previous_title)}</a>')
            links.append('<a href="../">All chapters</a>')
            if position + 1 < len(sections):
                next_node = book[sections[position+1]]
                next_title = title_for_node(next_node, number, sections[position+1] + 1,
                                            chapter_titles)
                links.append(f'<a rel="next" href="../section-{sections[position+1]+1}/">{escape(next_title)} →</a>')
            pager = '<nav class="pager" aria-label="Chapter navigation">' + ' '.join(links) + '</nav>'
            route = f'section-{seq+1}'
            entries.append(f'<li><a href="{route}/"><span>{escape(title)}{source_gap_badge}</span><span aria-hidden="true">→</span></a></li>')
            if number == 6:
                topics = [' '.join(''.join(p.itertext()).split()) for p in node.findall('{*}p') if p.get('rend') == 'topic']
                for topic in topics:
                    # The pinned source spells chapter 11's heading without the ध.
                    marker = next((item for item in ('भगवद्गीताध्यायः ॥ ', 'भगवद्गीताद्यायः ॥ ') if item in topic), None)
                    if marker:
                        gita_number = int(topic.split(marker, 1)[1].split()[0])
                        if gita_number == 1:
                            assert 'धर्मक्षेत्रे कुरुक्षेत्रे' in ''.join(node.itertext())
                        gita_chapters.append((gita_number, f'/{path}/{route}/'))
                        break
            translated = translated_unit_count(node, number, (seq+1,), translations)
            message = (f'{translated} source units have first-pass English translations in this chapter.'
                       if translated else 'English translation is pending for this section. Sanskrit is shown by default.')
            options = [('sa', 'Sanskrit'), ('iast', 'Roman transliteration')]
            if translated:
                options.append(('words', 'Word meanings'))
            controls = '<fieldset class="layers"><legend>Reading options</legend>' + ''.join(
                f'<label><input type="checkbox" id="show-{key}"'
                + (' checked' if key == 'sa' else '')
                + f'> <span>{name}</span></label>' for key, name in options
            ) + '</fieldset>'
            source_gap_note = ''
            if chapter_title and chapter_title.get('source_evidence_status') == 'unavailable':
                if chapter_title['source_id'] == 'droṇaparva__adhyāya_015':
                    gap_text = ('The selected source snapshot preserves this chapter heading but no Sanskrit verses or topic outline. '
                                'No linked English chapter evidence is available. This descriptive heading is provisional and follows the adjacent chapter context.')
                else:
                    gap_text = ('The selected source snapshot contains no Sanskrit chapter content or topic outline here; '
                                'it preserves only empty verse placeholders and footnote markers. This descriptive heading is provisional and follows the adjacent chapter context.')
                source_gap_note = f'<div class="edition-panel"><p>{escape(gap_text)}</p></div>'
            page(f'{path}/{route}', f'{label}: {title}',
                 f'<div class="chapter-reader"><nav class="crumbs" aria-label="Breadcrumb"><a href="/#library">Library</a>'
                 f'<span aria-hidden="true">/</span><a href="../../../">Mahābhārata</a><span aria-hidden="true">/</span><a href="../">{escape(label)}</a></nav>'
                 f'<div class="reader-title"><p class="eyebrow">{escape(label)} · Kumbhakonam edition</p><h1>{escape(title)}</h1></div>'
                 f'{pager}{controls}{source_gap_note}<p class="reader-note">{message}</p><div class="reading-text">'
                 + render(node, counts, number, (seq+1,), translations, nested_titles=nested_titles) + '</div>' + pager.replace('Chapter navigation', 'After this chapter') + CREDIT + '</div>')
        intro = (f'<nav class="crumbs" aria-label="Breadcrumb"><a href="/#library">Library</a><span aria-hidden="true">/</span>'
                 f'<a href="../../">Mahābhārata</a><span aria-hidden="true">/</span><span aria-current="page">{escape(label)}</span></nav>'
                 f'<div class="page-intro"><p class="eyebrow">Mahābhārata · Parva {number:02}</p><h1>{escape(label)}</h1>'
                 f'<p>{chapters} chapters in the Kumbhakonam edition, presented in source order.</p>'
                 + ('<a href="/bhagavad-gita/">Explore the Bhagavad Gītā index →</a>' if number == 6 else '') + '</div>')
        page(path, label, intro + '<section class="section-block"><h2>Chapters &amp; source material</h2>'
             + f'<ol class="chapter-grid" data-index-name="{escape(label, quote=True)}">' + ''.join(entries)
             + '</ol></section>' + CREDIT)
        books.append(f'<li><a href="/{path}/"><span class="parva-number">{number:02}</span><span><strong>{escape(label)}</strong>'
                     f'<small>{chapters} chapters</small></span><span class="item-arrow" aria-hidden="true">→</span></a></li>')
        records.append(dict(parva=number, source_id=book.get(ID), chapter_divisions=chapters,
                            separate_closings=closing, line_groups=counts['lg']-before))
    expected = Counter(n.tag.split('}')[-1] for n in body.iter())
    assert expected == counts + Counter(body=1,div=len(books))
    assert [n for n, _ in gita_chapters] == list(range(1, 19)), gita_chapters
    chapter_count = sum(record['chapter_divisions'] for record in records)
    if not study_link:
        page('', 'Hindu scripture library', home(len(books), chapter_count, counts['lg'],
                  parvas=tuple((n, PARVAS[n-1], f'/mahabharata/sarit/{n}/') for n in range(1, len(books)+1))))
        page('bhagavad-gita', 'Bhagavad Gītā', gita_page(gita_chapters))
        page('sources', 'Sources & method', source_page(len(books), chapter_count, counts['lg'], len(set(NOTES) | set(translations)), HASH))
        page('works-in-progress', 'Works in progress', works_in_progress_page())
        page('mahabharata', 'Mahābhārata',
             '<nav class="crumbs" aria-label="Breadcrumb"><a href="/#library">Library</a><span aria-hidden="true">/</span><span aria-current="page">Mahābhārata</span></nav>'
             '<div class="page-intro"><p class="eyebrow">Itihāsa · Kumbhakonam edition</p><h1>Mahābhārata</h1><p class="native-title" lang="sa">महाभारतम्</p>'
             '<p>Read the eighteen parvas of the Kumbhakonam edition in Sanskrit with Roman transliteration, contextual word meanings and first-pass English translations throughout.</p>'
             '<a class="text-link" href="/mahabharata/translations/">See translation coverage and source batches →</a>'
             '<a class="secondary" href="/bhagavad-gita/">Explore the Bhagavad Gītā <span aria-hidden="true">→</span></a></div>'
             '<div class="edition-panel"><p>English chapter headings are descriptive editorial aids based on the source chapter outlines. They are not presented as traditional titles composed by Vyāsa. The selected Kumbhakonam TEI records the eighteen Parvas and numbered chapters but does not encode Upaparva boundaries; no unsupported subdivision names are asserted.</p></div>'
             '<section class="section-block"><h2>The eighteen parvas</h2><ol class="parva-grid">' + ''.join(books) + '</ol></section>' + CREDIT)
    else:
        page('mahabharata', 'Mahābhārata', '<h1>Mahābhārata</h1><ol class="parva-grid">' + ''.join(books)
             + '</ol><a href="adi/1/">Opening invocation with English draft and glosses</a>' + CREDIT)
    report = dict(edition='Kumbhakonam SARIT',sha256=HASH,raw_bytes=len(raw),
                  parvas=records, rendered_elements=counts, independent_collation=False)
    Path('docs/sarit-inventory.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
