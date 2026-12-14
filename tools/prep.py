#!/usr/bin/env python3
"""Build web data + downsized images from the Lego asset library (run once; output is committed)."""
import json, os, subprocess, sys
ROOT = os.path.expanduser('~/Desktop/Lego'); A = ROOT + '/assets'; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
cat = json.load(open(A + '/_catalog.json')); K = json.load(open(ROOT + '/_build/scale.json'))
world = json.load(open(os.path.join(OUT, 'tools/world_source.json')))
need = {}   # flat name -> (src, display width)
def reg(src, w):
    rel = os.path.relpath(src, A).replace('/', '__'); need[rel] = (src, w); return rel
pieces = []
for p in world['ps']:
    pieces.append(dict(id=p['id'], img=reg(p['file'], p['w']), x=round(p['cx'], 1), y=round(p['cy'], 1), w=round(p['w'], 1), h=round(p['h'], 1), layer=p['layer'], depth=round(p['depth'], 2)))
items = []
for id_, m in cat.items():
    k = K.get(id_); w = m['w'] * (k or 1); h = m['h'] * (k or 1)
    src = f"{A}/{m['cat']}/{'small/' if k else ''}{id_}.png"
    if id_.startswith('bird-'): src = f"{A}/{m['cat']}/no-shadow/{id_}.png"
    if not os.path.exists(src): src = f"{A}/{m['cat']}/{id_}.png"
    items.append(dict(id=id_, cat=m['cat'], title=m['title'], tags=m['tags'], img=reg(src, w), w=round(w, 1), h=round(h, 1), plate=id_.startswith('plate-')))
os.makedirs(OUT + '/img', exist_ok=True)
for name, (src, w) in need.items():
    dst = OUT + '/img/' + name
    if os.path.exists(dst): continue
    subprocess.run(['sips', '--resampleWidth', str(int(round(w * 2))), src, '--out', dst], check=True, capture_output=True)
json.dump(dict(pieces=pieces, box=world['box']), open(OUT + '/data/world.json', 'w'), separators=(',', ':'))
json.dump(items, open(OUT + '/data/catalog.json', 'w'), separators=(',', ':'))
print(len(pieces), 'pieces,', len(items), 'catalog,', len(need), 'images')
