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


ZONES = []
def make_islands(ps):
    rnd = random.Random(23)
    out = []; taken = set()
    def mkp(id_, i, j, dx=0, dy=0): out.append(mk(id_, i, j, dx, dy))
    def island(name, ci, cj, r, ring=None, wob=.2, terrain=None):
        ph = rnd.random() * 6.28; cells = {}
        for i in range(ci - r - 2, ci + r + 3):
            for j in range(cj - r - 2, cj + r + 3):
                di, dj = i - ci, j - cj; d = math.hypot(di, dj); a = math.atan2(dj, di)
                re = r * (1 + wob * math.sin(3 * a + ph) * .8 + wob * .5 * math.sin(5 * a + ph * 2))
                if ring and d < ring: continue
                if d <= re:
                    t = d / re
                    p = 'plate-boardwalk' if (t > .93 and rnd.random() < .5) else 'plate-sand' if t > .78 else (terrain(t, di, dj) if terrain else 'plate-grass')
                    cells[(i, j)] = p
        for (i, j), p in cells.items(): mkp(p, i, j); taken.add((i, j))
        ZONES.append(dict(name=name, i=ci, j=cj, r=r + 3))
        return cells
    def put(ids, cells, n, kinds=('plate-grass', 'plate-garden', 'plate-park'), minc=0, maxc=99, jit=True, spacing=1, cx=None, cy=None):
        spots = [(i, j) for (i, j), p in cells.items() if p in kinds and (i, j) not in taken_objs and minc <= math.hypot(i - cx, j - cy) <= maxc]
        rnd.shuffle(spots); k = 0
        for (i, j) in spots:
            if k >= n: break
            if any((i + a, j + b) in taken_objs for a in range(-spacing + 1, spacing) for b in range(-spacing + 1, spacing)): continue
            taken_objs.add((i, j)); k += 1
            mkp(rnd.choice(ids) if isinstance(ids, list) else ids, i, j, rnd.randint(-18, 18) if jit else 0, rnd.randint(-6, 6) if jit else 0)
    taken_objs = set()
    def water_boats(ci, cj, r, ids, n):
        k = 0; tries = 0
        while k < n and tries < 200:
            tries += 1; a = rnd.random() * 6.28; d = r + 2 + rnd.random() * 3; i, j = round(ci + d * math.cos(a)), round(cj + d * math.sin(a))
            if (i, j) in taken or (i, j) in taken_objs: continue
            taken_objs.add((i, j)); mkp(rnd.choice(ids), i, j); k += 1
    # 1 Lighthouse Rock
    ci, cj = 66, 4; c = island('Lighthouse Rock', ci, cj, 6, wob=.3)
    mkp('lighthouse', ci, cj); taken_objs.add((ci, cj))
    put(['rock-cluster'], c, 9, kinds=('plate-sand', 'plate-boardwalk', 'plate-grass'), minc=3, cx=ci, cy=cj, jit=False)
    put(['tree-palm', 'tree-palm', 'beach-umbrella'], c, 5, kinds=('plate-sand',), cx=ci, cy=cj); put(['bush-round', 'tree-green', 'flowerbed'], c, 6, cx=ci, cy=cj)
    water_boats(ci, cj, 6, ['sailboat-hot', 'sailboat-amber'], 4)
    # 2 Palm Atoll
    ci, cj = 20, 70; c = island('Palm Atoll', ci, cj, 9, ring=3.5, wob=.15)
    put(['tree-palm'], c, 22, kinds=('plate-sand', 'plate-grass'), cx=ci, cy=cj); put(['beach-umbrella'], c, 8, kinds=('plate-sand',), cx=ci, cy=cj)
    put(['lifeguard-hut', 'kiosk', 'market-stall', 'cafe-umbrella', 'cafe-umbrella', 'bench'], c, 8, kinds=('plate-sand', 'plate-boardwalk', 'plate-grass'), cx=ci, cy=cj, spacing=2)
    water_boats(ci, cj, 4, ['sailboat-amber', 'sailboat-hot'], 3); water_boats(ci, cj, 9, ['sailboat-amber', 'sailboat-hot'], 3)
    # 3 Volcano Isle
    ci, cj = -46, 20; c = island('Volcano Isle', ci, cj, 8, wob=.25, terrain=lambda t, di, dj: 'plate-grass' if t < .6 else 'plate-garden')
    mkp('volcano', ci, cj); taken_objs.add((ci, cj)); mkp('mountain-peaks', ci - 3, cj + 2); taken_objs.add((ci - 3, cj + 2))
    put(['rock-cluster'], c, 8, kinds=('plate-grass', 'plate-garden', 'plate-sand'), minc=3, cx=ci, cy=cj, jit=False)
    put(['house-azure', 'house-sunset', 'house-magenta'], c, 7, kinds=('plate-grass', 'plate-garden', 'plate-sand'), minc=5, cx=ci, cy=cj, spacing=2)
    put(['tree-palm', 'tree-green', 'tree-tall', 'bush-round'], c, 12, cx=ci, cy=cj, kinds=('plate-grass', 'plate-garden', 'plate-sand'))
    water_boats(ci, cj, 8, ['sailboat-hot'], 2)
    # 4 Windmill Farm
    ci, cj = 4, -48; c = island('Windmill Farm', ci, cj, 9, wob=.18, terrain=lambda t, di, dj: 'plate-garden' if (di + dj) % 3 == 0 else 'plate-park' if (di - dj) % 5 == 0 else 'plate-grass')
    put(['windmill', 'windmill', 'windmill-voxel'], c, 3, cx=ci, cy=cj, minc=2, spacing=3); put(['wind-turbine'], c, 6, cx=ci, cy=cj, minc=4, spacing=2)
    put(['house-azure', 'house-sunset', 'house-magenta'], c, 6, cx=ci, cy=cj, spacing=2); put(['water-tower', 'market-stall', 'kiosk'], c, 3, cx=ci, cy=cj, spacing=2)
    put(['tree-green', 'tree-blossom', 'tree-amber', 'flowerbed', 'bush-hedge'], c, 22, cx=ci, cy=cj); water_boats(ci, cj, 9, ['sailboat-amber'], 2)
    # 5 Harbour Works
    ci, cj = 62, 56; c = island('Harbour Works', ci, cj, 9, wob=.12, terrain=lambda t, di, dj: 'plate-plaza')
    put(['container-stack'], c, 8, kinds=('plate-plaza',), cx=ci, cy=cj, spacing=2, jit=False); put(['tower-crane', 'tower-crane'], c, 2, kinds=('plate-plaza',), cx=ci, cy=cj, spacing=3, jit=False)
    put(['solar-array', 'bld-sawtooth-azure', 'bld-slab-sunset', 'bld-cantilever-azure'], c, 6, kinds=('plate-plaza',), cx=ci, cy=cj, spacing=3); put(['helipad'], c, 1, kinds=('plate-plaza',), cx=ci, cy=cj, spacing=3, jit=False)
    put(['street-lamp', 'bench', 'trash-bin'], c, 8, kinds=('plate-plaza',), cx=ci, cy=cj)
    water_boats(ci, cj, 9, ['sailboat-hot', 'sailboat-amber'], 3)
    # 6 Fun Fair Island
    ci, cj = -40, -42; c = island('Fun Fair Island', ci, cj, 8, wob=.15, terrain=lambda t, di, dj: 'plate-plaza' if t < .55 else 'plate-park')
    mkp('ferris-wheel', ci, cj); taken_objs.add((ci, cj)); mkp('carousel', ci + 3, cj - 2); taken_objs.add((ci + 3, cj - 2))
    put(['giant-brick-stack', 'wave-sculpture', 'globe', 'fountain'], c, 4, kinds=('plate-plaza', 'plate-park'), cx=ci, cy=cj, minc=3, spacing=2)
    put(['flag-pole', 'street-lamp', 'bench', 'tree-hot', 'tree-blossom', 'market-stall', 'kiosk'], c, 16, kinds=('plate-plaza', 'plate-park'), cx=ci, cy=cj)
    # 7 Garden Terrace (tall towers + greenhouse)
    ci, cj = 44, -40; c = island('Garden Terrace', ci, cj, 7, wob=.2, terrain=lambda t, di, dj: 'plate-plaza' if t < .5 else 'plate-garden')
    put(['bld-greenhouse-azure', 'bld-greenhouse-magenta', 'bld-greenhouse-sunset', 'bld-round-azure', 'bld-pagoda-magenta'], c, 5, kinds=('plate-plaza', 'plate-garden'), cx=ci, cy=cj, spacing=3)
    put(['tree-tall', 'tree-green', 'tree-blossom', 'flowerbed', 'bush-hedge'], c, 14, kinds=('plate-garden', 'plate-plaza'), cx=ci, cy=cj)
    return out


def make_bridges(new, rnd):
    C = 12
    zone = {z['name']: z for z in ZONES}
    def in_z(p, z): a, b = cell_plate(p); return math.hypot(a - z['i'], b - z['j']) < z['r']
    land = {z['name']: {cell_plate(p) for p in new if p['layer'] == 0 and p['id'].startswith('plate-') and in_z(p, z)} for z in ZONES}
    road = {}; extra = []; arches = []; deckinfo = {}; clear = set(); LIFT.clear()
    DIRSUF = {(1, 0): 'R', (-1, 0): 'UL', (0, 1): 'L', (0, -1): 'UR'}
    def lamp(i, j, side, ax, h):
        dj = .4 * side if ax == 'x' else 0; di = .4 * side if ax == 'y' else 0
        extra.append(mk('street-lamp', i, j, -(di - dj) * DX, (di + dj) * DY - h))
    ROUTES = [  # core arm end -> roundabouts at every bend -> island landing; every straight span arches up like a brick bridge
        ('Lighthouse Rock', [(34, 12), (44, 12), (44, 4), (63, 4)]),
        ('Palm Atoll', [(12, 34), (12, 46), (20, 46), (20, 65)]),
        ('Volcano Isle', [(-10, 12), (-22, 12), (-22, 20), (-41, 20)]),
        ('Windmill Farm', [(12, -10), (12, -26), (4, -26), (4, -43)])]
    RING = {'Lighthouse Rock': 2, 'Palm Atoll': 4, 'Volcano Isle': 4, 'Windmill Farm': 4, 'Harbour Works': 5, 'Fun Fair Island': 4, 'Garden Terrace': 4}
    for name, s_ in RING.items():                                   # every island gets its own ring road
        z = zone[name]; ci, cj = z['i'], z['j']
        for i in range(ci - s_, ci + s_ + 1):
            for j in range(cj - s_, cj + s_ + 1):
                if max(abs(i - ci), abs(j - cj)) != s_: continue
                if abs(i - ci) == s_ and abs(j - cj) == s_: road[(i, j)] = 'plate-roundabout'
                else: road[(i, j)] = 'plate-road-bike-x' if abs(j - cj) == s_ else 'plate-road-bike-y'
        a1 = (ci + s_ // 2 + 1, cj - s_); extra.append(mk('car-hot-R', *a1)); extra.append(mk('bike-UL', ci - 1, cj + s_)); 
        if s_ >= 4: extra.append(mk('car-blue-L', ci - s_, cj + 1)); extra.append(mk('car-amber-UR', ci + s_, cj - 1))
    for name, wp in ROUTES:
        L = land[name]
        for si in range(len(wp) - 1):
            (i0, j0), (i1, j1) = wp[si], wp[si + 1]
            d = ((i1 > i0) - (i1 < i0), (j1 > j0) - (j1 < j0)); ax = 'x' if d[0] else 'y'
            n = abs(i1 - i0) + abs(j1 - j0); seg = []
            for k in range(1, n):
                c_ = (i0 + d[0] * k, j0 + d[1] * k)
                if c_ in L: road[c_] = 'plate-road-bike-' + ax
                else: road[c_] = 'DECK'; seg.append(c_)
            road[wp[si + 1]] = 'plate-roundabout'
            m_ = len(seg); A = 70 if m_ >= 8 else 40 if m_ >= 4 else 0
            for n_, (i, j) in enumerate(seg):
                t = (n_ + 1) / (m_ + 1); h = A * math.sin(math.pi * t)
                dax = A * math.pi / (m_ + 1) * math.cos(math.pi * t) * (d[0] + d[1])
                sl = (-dax / DX) if ax == 'x' else (dax / DX)
                deckinfo[(i, j)] = (ax, h, sl); LIFT[(i, j)] = round(h, 1)
                if n_ % 4 == 2: lamp(i, j, 1 if (n_ // 4) % 2 else -1, ax, h)
                if n_ in (0, m_ - 1) or (m_ > 12 and n_ == m_ // 2): arches.append((i, j, ax, h))
                if h > 14 and n_ % 3 == 1: extra.append(('PIER', i, j, h))
            for n_, (i, j) in enumerate(seg[:: max(1, m_ // 2)][:2]):
                vid = ['car-hot', 'car-blue', 'car-amber', 'car-cream'][(n_ + si) % 4]
                suf = DIRSUF[d] if (n_ + si) % 2 == 0 else DIRSUF[(-d[0], -d[1])]
                extra.append(mk(vid + '-' + suf, i, j))
            for n_, (i, j) in enumerate(seg[3::7]):
                extra.append(mk('bike-' + (DIRSUF[d] if n_ % 2 else DIRSUF[(-d[0], -d[1])]), i, j))
        end = wp[-1]; dl = ((wp[-1][0] > wp[-2][0]) - (wp[-1][0] < wp[-2][0]), (wp[-1][1] > wp[-2][1]) - (wp[-1][1] < wp[-2][1]))
        road[(end[0] + dl[0], end[1] + dl[1])] = 'plate-road-cross'         # the bridge meets the island ring
    # ferries: terminals + a spur road from each ring to the pier, cars waiting on the quay and cars riding the ferries
    ferries = []
    def ferry(a, b, axis, fixed):
        za, zb = zone[a], zone[b]
        key = (lambda t: (fixed, t)) if axis == 'j' else (lambda t: (t, fixed))
        ca, cb = (za['j'], zb['j']) if axis == 'j' else (za['i'], zb['i']); sg = 1 if cb > ca else -1
        def shore(name, c0, s):
            t = c0
            while key(t) in land[name]: t += s
            return t - s
        sa = shore(a, ca, sg); sb = shore(b, cb, -sg)
        ends = []
        for name, t, so in ((a, sa, sg), (b, sb, -sg)):
            ends.append(t + so * 3)
            extra.append(('PLATE', 'pier-dock', *key(t + so)))
            for k in range(0, 14):                                    # spur inland until it meets a road
                c_ = key(t - k * so)
                if c_ in road:
                    if road[c_] in ('plate-road-bike-x', 'plate-road-bike-y'): road[c_] = 'plate-road-cross'
                    break
                if c_ not in land[name]: break
                road[c_] = 'plate-road-bike-' + ('y' if axis == 'j' else 'x')
            lat = (lambda o: (fixed + o, t)) if axis == 'j' else (lambda o: (t, fixed + o))
            suf = DIRSUF[(0, so) if axis == 'j' else (so, 0)]
            for o, kind in ((1, 'term'), (-1, 'car'), (-1, 'car2')):
                c_ = lat(o) if kind != 'car2' else ((fixed + o, t - so) if axis == 'j' else (t - so, fixed + o))
                if c_ in road or c_ not in land[name]: continue
                clear.add(c_)
                extra.append(('PLATE', 'ferry-terminal', *c_) if kind == 'term' else ('PARK', 'car-hot' if kind == 'car' else 'car-cream', suf, *c_))
        ea, eb = ends
        for ph in (0, .5):
            i0, j0 = key(ea); i1, j1 = key(eb); f = mk('ferry-boat' if axis == 'j' else 'ferry-boat-x', i0, j0); f['rt'] = [i0, j0, i1, j1, ph]; extra.append(f)
            dd = (0, sg) if axis == 'j' else (sg, 0)
            for off, cid in ((-.3, 'car-amber'), (.3, 'car-blue')):
                r = mk(cid + '-' + DIRSUF[dd], i0, j0); r['rt'] = [i0, j0, i1, j1, ph]; r['rd'] = off; extra.append(r)
    ferry('Harbour Works', 'Lighthouse Rock', 'j', 64)
    ferry('Palm Atoll', 'Harbour Works', 'i', 63)
    ferry('Windmill Farm', 'Garden Terrace', 'i', -44)
    ferry('Fun Fair Island', 'Windmill Farm', 'i', -45)
    ferry('Volcano Isle', 'Fun Fair Island', 'j', -43)
    # clear whatever stood on the new road cells, then lay the road
    keep = []
    for p in new:
        c = cell_plate(p) if p['layer'] == 0 else cell_obj(p)
        if p['layer'] == 1 and c in clear and p['id'].split('-')[0] not in ('car', 'bus', 'van', 'bike'): continue
        if c in road and (p['layer'] == 0 or not p['id'].split('-')[0] in ('car', 'bus', 'van', 'bike', 'tram', 'train', 'food')): continue
        keep.append(p)
    for (i, j), id_ in road.items():
        if id_ == 'DECK':
            ax, h, sl = deckinfo[(i, j)]
            m = mk('bridge-deck-' + ax, i, j, 0, 50 - h); m['depth'] = (i + j) * 10 + 1; m['cell'] = [i, j]
            if abs(sl) > 1e-5: m['sl'] = round(sl, 5)
            keep.append(m)
        else: keep.append(mk(id_, i, j))
    for (i, j, ax, h) in arches:
        m = mk('bridge-arch-' + ax, i, j, 0, 50 - h); m['depth'] = (i + j) * 10 + 8; keep.append(m)
    for e in extra:
        if isinstance(e, tuple):
            if e[0] == 'PIER':
                _, i, j, h = e; m = mk('bridge-pier', i, j); H = h + 44; m['h'] = H; m['cy'] = (i + j) * DY - H / 2 + 14; m['depth'] = (i + j) * 10 + .5; keep.append(m)
            elif e[0] == 'PLATE': keep.append(mk(e[1], e[2], e[3]))
            elif e[0] == 'PARK': m = mk(e[1] + '-' + e[2], e[3], e[4]); m['park'] = 1; keep.append(m)
        else: keep.append(e)
    return keep
LIFT = {}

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
    def inland(i, j): di, dj = i - C, j - C; return max(abs(di), abs(dj)) <= 22 and abs(di) + abs(dj) <= 34
    def mm(i, j): return max(abs(i - C), abs(j - C))
    new = []
    plates = {}
    def P(i, j, id_): plates[(i, j)] = id_
    for i in range(C - 22, C + 23):
        for j in range(C - 22, C + 23):
            if not inland(i, j) or (i, j) in have: continue
            m, s = mm(i, j), (i - C) + (j - C)
            if m <= 12:
                if s >= 9: continue                               # SE harbour lagoon: left as water
                P(i, j, 'plate-sand' if s >= 7 else ('plate-plaza' if rnd.random() < .78 else rnd.choice(['plate-park', 'plate-garden'])))
            elif m == 13: P(i, j, 'plate-road-bike-x' if j in (C - 13, C + 13) else 'plate-road-bike-y')
            elif m <= 16: P(i, j, rnd.choice(['plate-grass'] * 4 + ['plate-garden', 'plate-park']))
            elif m == 17: P(i, j, 'plate-road-bike-x' if j in (C - 17, C + 17) else 'plate-road-bike-y')      # outer ring road
            elif m <= 19: P(i, j, rnd.choice(['plate-park'] * 3 + ['plate-grass', 'plate-garden']))
            else: P(i, j, 'plate-boardwalk' if m == 22 else 'plate-sand')
    # arms continue from the old road ends out to a roundabout on the beach
    for k in range(13, 21):
        for (i, j, ax) in [(C, C - k, 'y'), (C, C + k, 'y'), (C - k, C, 'x'), (C + k, C, 'x')]:
            if mm(i, j) in (13, 17): P(i, j, 'plate-road-cross')
            elif mm(i, j) == 20: P(i, j, 'plate-roundabout')
            else: P(i, j, 'plate-road-bike-' + ax)
    for (i, j) in [(C - 13, C - 13), (C + 13, C - 13), (C - 13, C + 13), (C + 13, C + 13), (C - 17, C - 17), (C + 17, C - 17), (C - 17, C + 17), (C + 17, C + 17)]: P(i, j, 'plate-roundabout')   # ring corners
    for k in (21, 22):
        for (i, j) in [(C, C - k), (C, C + k), (C - k, C), (C + k, C)]:
            if inland(i, j): P(i, j, 'plate-road-bike-' + ('y' if i == C else 'x'))
    for (i, j), id_ in plates.items(): new.append(mk(id_, i, j))
    # objects
    arms = lambda i, j: (abs(i - C) <= 1 or abs(j - C) <= 1)
    placed = set(used)
    def O(id_, i, j, dx=0, dy=0):
        if (i, j) in placed: return
        placed.add((i, j)); new.append(mk(id_, i, j, dx, dy))
    for (i, j), id_ in plates.items():
        m = mm(i, j)
        if id_ in ('plate-grass', 'plate-garden', 'plate-park') and m >= 14 and m != 17:
            r = rnd.random()
            if arms(i, j): 
                if r < .3: O(rnd.choice(['bush-round', 'bush-hedge', 'flowerbed']), i, j)
            elif m in (14, 16) and r < .5: O(rnd.choice(['house-azure', 'house-sunset', 'house-magenta']), i, j)
            elif r < .6: O(rnd.choice(['tree-green', 'tree-green', 'tree-blossom', 'tree-amber', 'tree-hot', 'tree-tall', 'bush-round']), i, j, rnd.randint(-22, 22), rnd.randint(-6, 6))
        elif m <= 12 and not arms(i, j) and id_ != 'plate-sand':
            di, dj = i - C, j - C
            fam = rnd.choice(['azure', 'magenta', 'sunset'])
            if (i + j) % 2 == 0 and id_ == 'plate-plaza' and (i % 2 == 0):
                if di + dj < -6: O('bld-' + rnd.choice(['twin', 'stepped', 'slab', 'hq', 'round', 'pagoda', 'twin', 'stepped']) + '-' + fam, i, j)     # midtown towers (north)
                elif di - dj > 6: O('bld-' + rnd.choice(['campus', 'greenhouse', 'sawtooth', 'cantilever', 'hq']) + '-' + fam, i, j)                    # tech park (east)
                else: O(rnd.choice(['house-azure', 'house-sunset', 'house-magenta', 'store-front', 'bld-sawtooth-' + fam]), i, j)                      # old town (west)
            elif id_ != 'plate-plaza':
                O(rnd.choice(['tree-green', 'tree-blossom', 'tree-amber', 'tree-hot', 'tree-tall', 'bush-round', 'plant-bushy', 'fountain']), i, j, rnd.randint(-22, 22), rnd.randint(-6, 6))
            elif rnd.random() < .22: O(rnd.choice(['street-lamp', 'bench', 'tree-hot', 'tree-blossom', 'market-stall', 'kiosk']), i, j)
        elif id_ == 'plate-sand':
            r = rnd.random()
            if r < .16: O('tree-palm', i, j, rnd.randint(-18, 18))
            elif r < .26: O('beach-umbrella', i, j)
    # street lamps along the ring, benches by the beach, a lifeguard hut and lighthouse on the coast
    for (i, j), id_ in plates.items():
        if mm(i, j) in (14, 18) and (i + j) % 4 == 0 and not arms(i, j): O('street-lamp', i, j)
    O('lifeguard-hut', C - 20, C + 5); O('lighthouse', C + 14, C - 19); O('lighthouse', C - 19, C + 14)
    # traffic on the ring road (R drives along +i on the horizontal sides, L along +j on the vertical sides)
    for id_, i, j in [('car-blue-R', 2, C - 13), ('bus-R', 17, C - 13), ('car-amber-R', 5, C + 13), ('van-R', 18, C + 13), ('car-cream-L', C - 13, 4), ('van-L', C - 13, 19), ('car-hot-L', C + 13, 4), ('bus-L', C + 13, 18), ('food-truck-R', 9, C - 13), ('car-hot-R', 22, C + 13), ('car-cream-R', 10, C + 13), ('car-hot-R', 4, C - 17), ('bus-R', 20, C - 17), ('car-blue-UL', 9, C + 17), ('van-UL', 26, C + 17), ('car-amber-L', C - 17, 2), ('bus-L', C - 17, 21), ('car-cream-UR', C + 17, 22), ('bike-L', C + 17, 8), ('bike-R', 14, C + 17), ('bike-UL', 20, C + 13), ('bike-UR', C - 13, 10)]:
        placed.discard((i, j)); placed.add((i, j)); new.append(mk(id_, i, j))
    new += make_islands(ps)
    new = make_bridges(new, rnd)
    return ps + new

pieces = []
import importlib.util
_sp = importlib.util.spec_from_file_location('cv_city', os.path.join(OUT, 'tools/cv_city.py')); cvm = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(cvm)
_sp2 = importlib.util.spec_from_file_location('cv_land', os.path.join(OUT, 'tools/cv_land.py')); lm = importlib.util.module_from_spec(_sp2); _sp2.loader.exec_module(lm)
_r = lm.build(mk, DX, DY, LIFT, cvm.CARDS); world['ps'] = _r['ps']; ZONES.extend(_r['zones'])
json.dump(dict(cards=cvm.CARDS, tour=_r['tour']), open(OUT + '/data/cv.json', 'w'), indent=1, ensure_ascii=False)
for p in world['ps']:
    pieces.append(dict(id=p['id'], img=reg(p['file'], p['w']), x=round(p['cx'], 1), y=round(p['cy'], 1), w=round(p['w'], 1), h=round(p['h'], 1), layer=p['layer'], depth=round(p['depth'], 2), **{k: p[k] for k in ('rt', 'rd', 'sl', 'park', 'cell', 'k', 't', 'lbl') if k in p}))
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
def in_zone(p):
    a, b = p['x'] / DX, (p['y'] + p['h'] / 2 - 14) / DY; i, j = (a + b) / 2, (b - a) / 2
    return any(math.hypot(i - z['i'], j - z['j']) < z['r'] for z in ZONES)
cp_ = [q for q in pieces if not in_zone(q)]
cx_ = [q['x'] - q['w'] / 2 for q in cp_] + [q['x'] + q['w'] / 2 for q in cp_]; cy_ = [q['y'] - q['h'] / 2 for q in cp_] + [q['y'] + q['h'] / 2 for q in cp_]
core = box
json.dump(dict(pieces=pieces, box=box, core=core, zones=ZONES, lift={f'{i},{j}': h for (i, j), h in LIFT.items()}), open(OUT + '/data/world-cv.json', 'w'), separators=(',', ':'))
json.dump(items, open(OUT + '/data/catalog.json', 'w'), separators=(',', ':'))
print(len(pieces), 'pieces,', len(items), 'catalog,', len(need), 'images')
