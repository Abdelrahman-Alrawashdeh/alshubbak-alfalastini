"""Build the Cloudflare Pages site into ./site using only the Python standard library.

Cloudflare Pages rejects files of 25 MB or more. The two longest videos therefore ship as the
web encodes kept in ./web-encodes (made by tools/build_cloudflare.py); every other file is copied
unchanged from the library. Used as the Pages build command: python3 tools/build_pages.py
"""
from pathlib import Path
from html.parser import HTMLParser
import json, shutil

root = Path(__file__).resolve().parents[1]
destination = root / 'site'
encodes = root / 'web-encodes'
limit = 25_000_000

if destination.exists():
    shutil.rmtree(destination)
manifest = json.loads((root / 'assets/media-manifest.json').read_text(encoding='utf-8'))
items = [i for i in manifest['items'] if 'duplicateOf' not in i]
files = {'index.html'}
for folder in ['css', 'js', 'brand']:
    files.update(p.relative_to(root).as_posix() for p in (root / 'assets' / folder).rglob('*') if p.is_file())
for item in items:
    files.update([item['src'], item['thumbnail']])

for name in sorted(files):
    source = encodes / name if (encodes / name).is_file() else root / name
    if source.stat().st_size >= limit:
        raise SystemExit(f'{name} is {source.stat().st_size} bytes; add a web encode under web-encodes/')
    target = destination / name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

class References(HTMLParser):
    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ('src', 'href') and value and value.startswith('assets/'):
                assert (destination / value).is_file(), f'Missing reference: {value}'
References().feed((destination / 'index.html').read_text(encoding='utf-8'))
print(f'Built {len(files)} files into {destination.name}/')
