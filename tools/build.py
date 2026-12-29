#!/usr/bin/env python3
"""Pack vesper-hollow.html and assets/ into one file that opens by double-click (browsers block fetch on file://).

    python tools/build.py            writes dist/vesper-hollow.html
"""
import base64, gzip, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
html = (root / 'vesper-hollow.html').read_text(encoding='utf-8')
used = sorted(p for p in (root / 'assets').iterdir() if p.suffix in {'.glb', '.webp', '.jpg'})
blocks = '\n'.join(f'<script type="application/octet-stream" data-asset="{p.name}"{' data-gz' if p.suffix == '.glb' else ''}>{base64.b64encode(gzip.compress(p.read_bytes(), 9, mtime=0) if p.suffix == '.glb' else p.read_bytes()).decode()}</script>' for p in used)   # models shrink by half, pictures are already compressed
i = html.index('<script type="importmap">')
out = root / 'dist' / 'vesper-hollow.html'
out.parent.mkdir(exist_ok=True)
out.write_text(html[:i] + blocks + '\n' + html[i:], encoding='utf-8')
print(f'{out}  {out.stat().st_size / 1e6:.1f} MB, {len(used)} assets')
