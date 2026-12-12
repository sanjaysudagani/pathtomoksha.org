"""Build the open-source distribution into a clean staging directory."""
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import json
from library_guides import GUIDES, build_guides, guide_links

from optimize_images import main as optimize_images
from sarit import build_corpus
from ramayana import build_ramayana
from public_collections import (build_garuda, build_mahabharata_translation_index,
                                build_puranas, install_downloads)
from markandeya_publication import build_markandeya
from upanishads.site import search_titles, build_upanishads, update_publication_manifest
from vedas import build_vedas

ROOT = Path(__file__).resolve().parents[1]
PRODUCTION_ORIGIN = 'https://pathtomoksha.org'
# Never copy the assets directory wholesale: source drafts, screenshots, and
# other local-only files must not become public just by being placed there.
PUBLIC_ASSETS = ("_headers", "style.css", "design.css", "reader.js", "veda-reader.js", "veda.css", "favicon.svg", "discovery.js")


def stage_public_assets(source, destination):
    destination.mkdir(parents=True)
    for name in PUBLIC_ASSETS:
        asset = source / name
        if not asset.is_file() or asset.is_symlink():
            raise ValueError(f"Missing or unsupported public asset: {name}")
        target = destination.joinpath(*name.split('/'))
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(asset, target)
    optimized = source / "optimized/images"
    if not optimized.is_dir() or optimized.is_symlink():
        raise ValueError("Missing optimized public image directory")
    for asset in optimized.rglob("*.webp"):
        if asset.is_symlink():
            raise ValueError(f"Unsupported public image symlink: {asset}")
        target = destination / asset.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(asset, target)

def public_url(path):
    return PRODUCTION_ORIGIN + ('/' + path.strip('/') + '/' if path else '/')


def document(path, title, body, *, indexable=True):
    if indexable:
        description = ('An open Hindu scripture library with the original Sanskrit Mahābhārata, a Bhagavad Gītā index, and reading tools.'
                       if not path else 'Progress and review status for the Mahāpurāṇas and Garuḍa Purāṇa projects at Path to Moksha.'
                       if path == 'works-in-progress' else f'{title}. Browse partial source-linked Vedic text translations with Sanskrit, IAST, contextual meanings and English translation.'
                       if path == 'vedas' or path.startswith('vedas/') else f'{title}. Browse the Vālmīki Rāmāyaṇa with Sanskrit, IAST, word meanings, English translations and descriptive Sarga headings.'
                       if path == 'ramayana' or path.startswith('ramayana/') else f'{title}. Read the Sanskrit, Roman transliteration, contextual word meanings and first-pass English translation.'
                       if path == 'upanishads' or path.startswith('upanishads/') else f'{title}. Browse the original Sanskrit of the Kumbhakonam edition and use the reader’s study tools on Path to Moksha.')
        if path in GUIDES:
            description = f'{title} · Path to Moksha. ' + GUIDES[path][1][0][0] + '.'
        elif path.startswith(('puranas', 'garuda-purana', 'vedas', 'sources')):
            description = f'{title} · Read the available texts and edition notes at Path to Moksha.'
        discovery = (f'<link rel="canonical" href="{escape(public_url(path), quote=True)}">'
                     f'<meta name="description" content="{escape(description, quote=True)}">')
        if path == 'ramayana' or path.startswith('ramayana/'):
            discovery += (f'<meta property="og:type" content="website">'
                          f'<meta property="og:title" content="{escape(title, quote=True)} · Path to Moksha">'
                          f'<meta property="og:description" content="{escape(description, quote=True)}">')
    else:
        discovery = '<meta name="robots" content="noindex, nofollow, noarchive">'
    library_current = ' aria-current="page"' if path == '' else ''
    source_current = ' aria-current="page"' if path == 'sources' else ''
    progress_current = ' aria-current="page"' if path == 'works-in-progress' else ''
    ramayana_current = ' aria-current="page"' if path == 'ramayana' or path.startswith('ramayana/') else ''
    puranas_current = ' aria-current="page"' if path == 'puranas' or path.startswith('puranas/') else ''
    upanishads_current = ' aria-current="page"' if path == 'upanishads' or path.startswith('upanishads/') else ''
    vedas_current = ' aria-current="page"' if path == 'vedas' or path.startswith('vedas/') else ''
    vedas_script = '<script src="/veda-reader.js" defer></script>' if path == 'vedas' or path.startswith('vedas/') else ''
    vedas_style = '<link rel="stylesheet" href="/veda.css">' if path == 'vedas' or path.startswith('vedas/') else ''
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} · Path to Moksha</title>{discovery}<link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="/style.css"><link rel="stylesheet" href="/design.css">{vedas_style}<script src="/reader.js" defer></script>{vedas_script}</head>
<body><a class="skip" href="#reading">Skip to main content</a><header class="site-header"><div class="frame masthead">
<a class="brand" href="/"><span class="brand-mark" aria-hidden="true">✧</span><span>Path to Moksha</span></a>
<nav aria-label="Main navigation"><a href="/#library"{library_current}>Library</a><a href="/ramayana/"{ramayana_current}>Rāmāyaṇa</a><a href="/puranas/"{puranas_current}>Purāṇas</a><a href="/upanishads/"{upanishads_current}>Upaniṣads</a><a href="/vedas/"{vedas_current}>Vedas</a><a href="/#discovery">Search</a><a href="/sources/"{source_current}>Sources <span class="nav-extra">&amp; method</span></a></nav>
</div></header><main id="reading" class="frame" tabindex="-1">{body}</main>
<footer class="site-footer"><div class="frame"><a href="/">Path to Moksha</a>{guide_links()}<a href="/works-in-progress/">Works in progress</a><a href="/vedas/">Vedas</a><a href="/sources/">Sources &amp; method</a></div></footer>
</body></html>'''

def build():
    optimize_images()
    output = ROOT / 'dist'
    with TemporaryDirectory(dir=ROOT) as tmp:
        stage = Path(tmp) / 'site'
        stage_public_assets(ROOT / 'assets', stage)
        pages = []
        def page(path, title, body):
            target = stage / path / 'index.html'
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(document(path, title, body), encoding='utf-8')
            pages.append(path)
        translation_entries = build_mahabharata_translation_index(page)
        translations = {entry['unit_id']: entry for entry in translation_entries}
        build_corpus(page, study_link=False, translations=translations)
        build_ramayana(page)
        build_garuda(page)
        build_puranas(page)
        build_markandeya(page)
        integrated_upanishads = build_upanishads(page)
        build_vedas(page, ROOT)
        titles = json.dumps(search_titles(integrated_upanishads), ensure_ascii=False, separators=(',', ':'))
        (stage / 'titles.js').write_text('window.upanishadTitles=' + titles + ';', encoding='utf-8')
        build_guides(page)
        install_downloads(stage / 'downloads', translation_entries)

        if len(set(pages)) != len(pages):
            raise ValueError('Two public pages have the same URL')
        sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                   '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                   + ''.join(f'<url><loc>{escape(public_url(path))}</loc></url>\n' for path in sorted(pages))
                   + '</urlset>\n')
        (stage / 'sitemap.xml').write_text(sitemap, encoding='utf-8')
        (stage / 'robots.txt').write_text(f'User-agent: *\nDisallow: /review/\nSitemap: {PRODUCTION_ORIGIN}/sitemap.xml\n', encoding='utf-8')
        (stage / '404.html').write_text(document('404', 'Page not found',
            '<section class="page-intro"><p class="eyebrow">Error 404</p><h1>Page not found</h1>'
            '<p>This address does not point to a page in the scripture library. You can return to the library or browse the Mahābhārata.</p>'
            '<a class="primary" href="/#library">Go to library</a> <a class="secondary" href="/mahabharata/">Browse parvas</a></section>',
            indexable=False), encoding='utf-8')
        if output.exists():
            output.rename(Path(tmp) / 'previous')
        try:
            stage.rename(output)
        except OSError:
            if (Path(tmp) / 'previous').exists():
                (Path(tmp) / 'previous').rename(output)
            raise
    update_publication_manifest(integrated_upanishads)

if __name__ == '__main__':
    build()
