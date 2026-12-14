#!/usr/bin/env python3
"""Build web data + downsized images from the Lego asset library (run once; output is committed)."""
import json, os, subprocess, sys
ROOT = os.path.expanduser('~/Desktop/Lego'); A = ROOT + '/assets'; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
cat = json.load(open(A + '/_catalog.json')); K = json.load(open(ROOT + '/_build/scale.json'))
world = json.load(open(os.path.join(OUT, 'tools/world_source.json')))
need = {}   # flat name -> (src, display width)
def reg(src, w):
    rel = os.path.relpath(src, A).replace('/', '__'); need[rel] = (src, w); return rel
DX, DY = 110.9, 64.0
import random, math
def src_of(id_):
    m = cat[id_]; k = K.get(id_)
    src = f"{A}/{m['cat']}/{'small/' if k else ''}{id_}.png"
    return src if os.path.exists(src) else f"{A}/{m['cat']}/{id_}.png"
def mk(id_, i, j, dx=0, dy=0):
    m = cat[id_]; k = K.get(id_) or 1; w, h = m['w'] * k, m['h'] * k; plate = id_.startswith('plate-')
    cx, cy = (i - j) * DX, (i + j) * DY
    return dict(id=id_, file=src_of(id_), cx=cx + (0 if plate else dx), cy=cy if plate else cy - h / 2 + dy + 14, w=w, h=h, layer=0 if plate else 1, depth=(i + j) * 10 + (0 if plate else 5))
def cell_plate(p): a, b = p['cx'] / DX, p['cy'] / DY; return round((a + b) / 2), round((b - a) / 2)
def cell_obj(p): a, b = p['cx'] / DX, (p['cy'] + p['h'] / 2 - 14) / DY; return round((a + b) / 2), round((b - a) / 2)

# ---------- grow the island: ring road + four arms to roundabouts + suburbs + beach (lagoon stays in the SE) ----------
def expand(ps):
    rnd = random.Random(11)
    ps = [p for p in ps if p['id'] != 'plate-water']
    # lift the sky fair clear of the bigger island
    SKY = {'plate-cloud', 'rainbow-arch', 'planet-ring', 'comet', 'exploding-ideas', 'idea-lightbulb', 'rocket', 'portal-gate', 'robot-buddy', 'design-owl', 'brick-cat'}
    for p in ps:
        if p['id'] in SKY and p['cy'] < -300: p['cy'] -= 520
    have = {cell_plate(p) for p in ps if p['layer'] == 0 and p['id'] != 'plate-cloud' and p['cy'] > -300}
    used = {cell_obj(p) for p in ps if p['layer'] == 1}
    C = 12
    def inland(i, j): di, dj = i - C, j - C; return max(abs(di), abs(dj)) <= 18 and abs(di) + abs(dj) <= 28
    def mm(i, j): return max(abs(i - C), abs(j - C))
    new = []
    plates = {}
    def P(i, j, id_): plates[(i, j)] = id_
    for i in range(C - 18, C + 19):
        for j in range(C - 18, C + 19):
            if not inland(i, j) or (i, j) in have: continue
            m, s = mm(i, j), (i - C) + (j - C)
            if m <= 12:
                if s >= 9: continue                               # SE harbour lagoon: left as water
                P(i, j, 'plate-sand' if s >= 7 else rnd.choice(['plate-grass'] * 3 + ['plate-garden', 'plate-park']))
            elif m == 13: P(i, j, 'plate-road-straight-x' if j in (C - 13, C + 13) else 'plate-road-straight-y')
            elif m <= 15: P(i, j, rnd.choice(['plate-grass'] * 4 + ['plate-garden', 'plate-park']))
            elif m == 16: P(i, j, 'plate-sand')
            else: P(i, j, 'plate-boardwalk' if m == 18 else 'plate-sand')
    # arms continue from the old road ends out to a roundabout on the beach
    for k in range(13, 17):
        for (i, j, ax) in [(C, C - k, 'y'), (C, C + k, 'y'), (C - k, C, 'x'), (C + k, C, 'x')]:
            if mm(i, j) == 13: P(i, j, 'plate-road-cross')
            elif mm(i, j) == 16: P(i, j, 'plate-roundabout')
            else: P(i, j, 'plate-road-straight-' + ax)
    for (i, j) in [(C - 13, C - 13), (C + 13, C - 13), (C - 13, C + 13), (C + 13, C + 13)]: P(i, j, 'plate-roundabout')   # ring corners
    for k in (17, 18):
        for (i, j) in [(C, C - k), (C, C + k), (C - k, C), (C + k, C)]:
            if inland(i, j): P(i, j, 'plate-boardwalk')
    for (i, j), id_ in plates.items(): new.append(mk(id_, i, j))
    # objects
    arms = lambda i, j: (abs(i - C) <= 1 or abs(j - C) <= 1)
    placed = set(used)
    def O(id_, i, j, dx=0, dy=0):
        if (i, j) in placed: return
        placed.add((i, j)); new.append(mk(id_, i, j, dx, dy))
    for (i, j), id_ in plates.items():
        m = mm(i, j)
        if id_ in ('plate-grass', 'plate-garden', 'plate-park') and m >= 14:
            r = rnd.random()
            if arms(i, j): 
                if r < .3: O(rnd.choice(['bush-round', 'bush-hedge', 'flowerbed']), i, j)
            elif m == 14 and r < .55: O(rnd.choice(['house-azure', 'house-sunset', 'house-magenta']), i, j)
            elif r < .6: O(rnd.choice(['tree-green', 'tree-green', 'tree-blossom', 'tree-amber', 'tree-hot', 'tree-tall', 'bush-round']), i, j, rnd.randint(-22, 22), rnd.randint(-6, 6))
        elif id_ in ('plate-grass', 'plate-garden', 'plate-park') and m <= 12 and not arms(i, j):
            r = rnd.random()
            if r < .5: O(rnd.choice(['tree-green', 'tree-blossom', 'tree-amber', 'tree-hot', 'tree-tall', 'bush-round', 'plant-bushy']), i, j, rnd.randint(-22, 22), rnd.randint(-6, 6))
            elif r < .6: O(rnd.choice(['house-azure', 'house-sunset', 'house-magenta']), i, j)
        elif id_ == 'plate-sand':
            r = rnd.random()
            if r < .16: O('tree-palm', i, j, rnd.randint(-18, 18))
            elif r < .26: O('beach-umbrella', i, j)
    # street lamps along the ring, benches by the beach, a lifeguard hut and lighthouse on the coast
    for (i, j), id_ in plates.items():
        if mm(i, j) == 14 and (i + j) % 4 == 0 and not arms(i, j): O('street-lamp', i, j)
    O('lifeguard-hut', C - 17, C + 5); O('lighthouse', C + 13, C - 16); O('lighthouse', C - 16, C + 14)
    # traffic on the ring road (R drives along +i on the horizontal sides, L along +j on the vertical sides)
    for id_, i, j in [('car-blue-R', 2, C - 13), ('bus-R', 17, C - 13), ('car-amber-R', 5, C + 13), ('van-R', 18, C + 13), ('car-cream-L', C - 13, 4), ('van-L', C - 13, 19), ('car-hot-L', C + 13, 4), ('bus-L', C + 13, 18), ('food-truck-R', 9, C - 13), ('car-hot-R', 22, C + 13), ('car-cream-R', 10, C + 13)]:
        placed.discard((i, j)); placed.add((i, j)); new.append(mk(id_, i, j))
    return ps + new

pieces = []
world['ps'] = expand(world['ps'])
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
xs=[p['x']-p['w']/2 for p in pieces]+[p['x']+p['w']/2 for p in pieces]; ys=[p['y']-p['h']/2 for p in pieces]+[p['y']+p['h']/2 for p in pieces]
box=[min(xs),max(xs),min(ys),max(ys)]
json.dump(dict(pieces=pieces, box=box), open(OUT + '/data/world.json', 'w'), separators=(',', ':'))
json.dump(items, open(OUT + '/data/catalog.json', 'w'), separators=(',', ':'))
print(len(pieces), 'pieces,', len(items), 'catalog,', len(need), 'images')
