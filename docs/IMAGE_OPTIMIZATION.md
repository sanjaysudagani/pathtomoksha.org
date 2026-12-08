# Image optimization

Source images under `assets/` remain authoritative and are not overwritten.
The local original archive is excluded from Git and deployment. The build
verifies hashes and emits 240×360 and 400×600 maximum-bound WebP variants at
Pillow quality 82, without upscaling or changing aspect ratio. Only generated
WebP files are staged for publication. The archived originals' SHA-256 values,
dimensions, output sizes, and output hashes are recorded in the local archive
manifest; `reports/image-optimization.json` records public build measurements.

Install the pinned build dependency with `python3 -m pip install -r
requirements-build.txt`. `python3 scripts/build.py` runs conversion and the
complete static build. Never delete or replace source originals to save public
transfer bytes.

All 21 book-cover originals were visually compared with their 240 px variants; titles and key figures remained recognizable at thumbnail size. On 2026-12-08, 23 source images totaled 74,434,564 bytes. Their 46 WebP
variants totaled 2,908,164 bytes: the 240-bound set totaled 810,286 bytes and
the 400-bound set totaled 2,097,878 bytes. The four-brothers Vālmīki Rāmāyaṇa
cover is the site's Ramayana cover source. The artwork supplied later that day
was removed from active source, generated output, and the original archive.
