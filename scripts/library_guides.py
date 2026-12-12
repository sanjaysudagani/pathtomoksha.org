"""Public reading and editorial guides."""
from html import escape

GUIDES = {
    'about': ('About Path to Moksha', [
        ('A library for close reading', 'Path to Moksha brings Sanskrit texts, Roman transliteration and English study translations together. Begin with the <a href="/bhagavad-gita/">Bhagavad Gītā</a> for a dialogue in eighteen chapters, or browse the <a href="/#library">library by collection</a>.'),
        ('Reading across editions', 'A chapter number can refer to different passages in different editions. When citing a passage, include the edition, the division or chapter, the verse number and the link to the passage. See <a href="/sources/">sources and editions</a> for details.'),
    ]),
    'translation-method': ('Translation methodology', [
        ('Reading the four layers', 'Start with the Sanskrit. The Roman line represents the same sounds in the International Alphabet of Sanskrit Transliteration (IAST). Word meanings explain how individual terms work in context. The English line offers a reading of the whole passage.'),
        ('Why the lines differ', 'A Sanskrit compound can take several English words to express. The English translation may also change the word order or supply an implied subject. Compare the word meanings with the original before drawing conclusions about a particular term.'),
        ('Coverage and review', 'The library includes AI-assisted translation drafts. Treat a first-pass translation as provisional. Some collections offer only source texts, and some passages have partial word meanings. Consult the edition notes alongside each text.'),
    ]),
    'editorial-standards': ('Editorial standards', [
        ('Preserving the text', 'We distinguish the wording of a source from its interpretation. Variants in spelling, numbering and division can reflect a particular edition. A difference alone is insufficient reason to change the text.'),
        ('What review means', 'Checking that a passage matches its digital source does not establish that the source is free of errors. Independent review also requires evaluating the Sanskrit, context and translation. A complete draft can still await this review.'),
        ('Reporting a reading', 'If you find a discrepancy, <a href="/corrections/">send a correction</a> with the edition and passage so readers can compare the evidence.'),
    ]),
    'licensing': ('Copyright and licensing', [
        ('Mahābhārata and Bhagavad Gītā', 'The Sansknet team led by Shrinivasa Varakhedi produced the transcription. Dominik Wujastyk and Patrick McAllister contributed to digital conversion and TEI preparation. The <a href="https://github.com/sarit/SARIT-corpus">SARIT Kumbhakonam text</a> and derived Roman transliterations are shared under <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0 Unported</a>. We present the text in HTML with Roman transliteration. Retain attribution, link the licence, identify changes and share adaptations under compatible terms.'),
        ('Other works and illustrations', 'See the source and reuse terms on each record. An ancient work, a modern transcription, a translation and its cover illustration can have different rights. Check the terms for each item before reuse.'),
        ('Software', 'The <a href="https://github.com/sanjaysudagani/pathtomoksha.org/blob/main/LICENSE">MIT licence</a> covers the library software.'),
    ]),
    'corrections': ('Corrections and reader feedback', [
        ('Help identify the passage', 'Copy the passage link and include the title, chapter and verse. Quote the short phrase at issue, identify the reading layer and explain your proposed change. If available, include the edition and page supporting it.'),
        ('Reading difficulties', 'For a display or navigation problem, include the page address, browser, device and the step where the problem appeared.'),
        ('Send feedback', '<a href="https://github.com/sanjaysudagani/pathtomoksha.org/issues/new">Open a public report on GitHub</a>. A GitHub account is required. Anyone can read the report, so omit personal details and private material.'),
    ]),
    'privacy': ('Privacy', [
        ('On this device', 'Reading preferences and saved places use browser storage. They stay in the current browser profile. Other people using that profile may see them. Clear the saved place in the reader or remove site data in your browser to erase local settings and bookmarks.'),
        ('When you open a page', 'The hosting service receives the requested address, IP address and browser information to deliver the page. The library requires no reader account.'),
        ('External links', 'Source archives and the feedback service have their own privacy practices. Reports submitted through GitHub are public.'),
    ]),
}


def guide_links():
    return ' '.join(f'<a href="/{path}/">{escape(title)}</a>' for path, (title, _) in GUIDES.items())


def build_guides(page):
    for path, (title, sections) in GUIDES.items():
        body = ''.join(f'<section><h2>{escape(name)}</h2><p>{paragraph}</p></section>' for name, paragraph in sections)
        page(path, title, f'<nav class="crumbs" aria-label="Breadcrumb"><a href="/">Library</a> / {escape(title)}</nav>'
             f'<article class="reading-text"><h1>{escape(title)}</h1>{body}</article>')
