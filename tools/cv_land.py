import os
"""CV Land v3: terrain first. Mountains and a river decide the districts, roads wind between nodes (A*), landmarks sit where you can see them.
Lynch's five elements: PATHS (winding roads), EDGES (river, cliffs, coast), DISTRICTS (six regions), NODES (plazas), LANDMARKS (hero buildings)."""
import math, random, heapq

W, H = 104, 76
NODES = {'lt': (16, 16, 0), 'dk': (54, 26, 0), 'zd': (84, 28, 3), 'aw': (44, 48, 0), 'rm': (74, 60, 0), 'sk': (16, 58, 2)}
PEAKS = [(90, 16, 6.5, 4.2), (96, 26, 5, 3.6), (84, 8, 4.5, 3.6), (93, 40, 5, 4), (72, 8, 3.5, 3.4), (10, 66, 5.5, 4.2), (4, 8, 4, 3.6), (26, 38, 3.4, 3.4), (62, 3, 3.5, 3.4), (94, 62, 4.5, 4), (30, 68, 3, 3), (70, 70, 3, 3.5)]
CANAL_J = 16
PADS = [(28, 44, 8), (12, 12, 8), (50, 11, 8), (44, 48, 8), (84, 28, 8), (70, 40, 8), (74, 56, 9), (14, 58, 8)]

TOUR = [
 ('lt_degree', 10, 11, .55, 'Lithuania', 'It starts on a Baltic coast: a marketing degree, and a self-taught web designer.'),
 ('ferry_dk', 38, 14, .6, 'The move', 'Curious to learn more, I crossed over to Denmark.'),
 ('dk_uni', 50, 12, .55, 'Denmark · 2013', 'University for concept development, in a square beside the canal.'),
 ('aw_hq', 44, 48, .55, 'AW Media · 2013', 'Head of design at a marketing agency, learning the craft while I studied.'),
 ('zd_pd', 84, 30, .55, 'Zendesk · 2015', 'Zendesk, knowledge management: three steps as an individual contributor, then the move into management.'),
 ('zd_wfm_mgr', 70, 42, .55, 'Workforce mgmt · 2023', 'A team of five across Berlin, Lisbon and Kraków, then Klaus joined: a manager managing a manager.'),
 ('rm_hq', 74, 56, .5, 'Remote · 2025', 'Remote: seven business areas, the design systems team, and the AI vision.'),
 ('sl_hq', 28, 44, .55, 'Strategic leadership', 'Where direction is set: three examples of aligning people, scoping the work and orchestrating the release.'),
 ('sk_lead', 14, 58, .55, 'Skills', 'What I carry forward, and a lighthouse for the road ahead.'),
]


def build(mk, DX, DY, LIFT, CARDS):
    rnd = random.Random(21)
    zpx = (mk('terrain-hill-2', 0, 0)['h'] - mk('terrain-hill-1', 0, 0)['h']) / 2.4
    lpx = lambda n: (n * 2.4 - .3) * zpx

    def inside(i, j):
        u, v = (i - 51.5) / 53.0, (j - 37.5) / 39.0; a = math.atan2(v, u)
        lim = 1 + .10 * math.sin(3 * a + 1) + .06 * math.sin(6 * a + 2) + .03 * math.sin(11 * a)
        if (abs(u) ** 4 + abs(v) ** 4) ** .25 > lim: return False
        for ci, cj, r in ((50, 80, 9), (-4, 38, 7), (104, 10, 7), (30, 78, 6)):
            if math.hypot(i - ci, j - cj) < r: return False
        return True
    land = {(i, j) for i in range(-3, W + 3) for j in range(-3, H + 4) if inside(i, j)}

    way = [(82, 14), (76, 17), (70, 16), (36, 16), (34, 10), (35, 2), (36, -4)]
    river = set()
    for (a, b), (c, d) in zip(way, way[1:]):
        n = max(abs(c - a), abs(d - b), 1)
        for t in range(n + 1):
            river.add((round(a + (c - a) * t / n), round(b + (d - b) * t / n)))
    river |= {(i, j + 1) for (i, j) in list(river)}
    river |= {(i, j) for (i, j) in list(river) if False}
    lake = {(i, j) for i in range(18, 34) for j in range(24, 38) if math.hypot(i - 26, j - 30) < 4.2}
    water = river | lake
    land |= water

    def hraw(i, j):
        h = sum(amp * math.exp(-((i - ci) ** 2 + (j - cj) ** 2) / (2 * s * s)) for ci, cj, amp, s in PEAKS) + .5 * math.sin(i * .21 + j * .13) * math.cos(j * .17)
        for (ni, nj, T) in NODES.values():
            w = max(0, 1 - math.hypot(i - ni, j - nj) / 6); w = w * w * (3 - 2 * w); h = h * (1 - w) + T * w
        return h
    level = {}
    for c in land:
        level[c] = 0 if c in water else max(0, min(4, int(round(hraw(*c)))))
    for (pi, pj, pr) in PADS:
        for a in range(-pr, pr + 1):
            for b in range(-pr, pr + 1):
                if (pi + a, pj + b) in level and (pi + a, pj + b) not in water: level[(pi + a, pj + b)] = 0
    lv = lambda i, j: level.get((i, j), 0)
    def nw(i, j, n): return any((i + a, j + b) not in land for a in range(-n, n + 1) for b in range(-n, n + 1) if abs(a) + abs(b) <= n)

    def region(i, j):
        best = None
        for k, (ni, nj, T) in NODES.items():
            d = math.hypot(i - ni, j - nj) * (1 + .18 * math.sin(i * .15 + j * .22 + len(k)))
            if best is None or d < best[0]: best = (d, k)
        return best[1]

    road = set()
    def astar(a, b):
        def cost(c, p):
            if c not in land or c in lake: return None
            k = 1 + .35 * (1 + math.sin(c[0] * .31 + c[1] * .23))
            if c in river: k += 7
            dl = abs(lv(*c) - lv(*p))
            if dl > 1: return None
            k += dl * 2.2
            if c in road: k = .25
            return k
        pq = [(0, a)]; best = {a: 0}; prev = {}
        while pq:
            f, c = heapq.heappop(pq)
            if c == b: break
            for dI, dJ in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (c[0] + dI, c[1] + dJ); k = cost(n, c)
                if k is None: continue
                g = best[c] + k
                if g < best.get(n, 1e9): best[n] = g; prev[n] = c; heapq.heappush(pq, (g + .9 * (abs(n[0] - b[0]) + abs(n[1] - b[1])), n))
        out = [b]
        while out[-1] != a and out[-1] in prev: out.append(prev[out[-1]])
        return out
    nc = {k: (v[0], v[1]) for k, v in NODES.items()}
    for a, b in [('lt', 'dk'), ('dk', 'zd'), ('zd', 'rm'), ('rm', 'aw'), ('aw', 'dk'), ('rm', 'sk'), ('sk', 'lt'), ('aw', 'lt'), ('aw', 'sk'), ('zd', 'aw'), ('dk', 'rm')]:
        road.update(astar(nc[a], nc[b]))
    DEST = [(12, 12), (23, 21), (38, 14), (50, 12), (59, 21), (44, 48), (84, 28), (70, 41), (74, 57), (14, 58), (30, 30), (60, 40), (28, 44)]
    for d in DEST:                                              # every road leads somewhere: connect each destination to the network
        d = min(((c, math.hypot(c[0] - d[0], c[1] - d[1])) for c in land if c not in water and c not in lake), key=lambda x: x[1])[0]
        near = min(road, key=lambda c: math.hypot(c[0] - d[0], c[1] - d[1])) if road else None
        if near is None or math.hypot(near[0] - d[0], near[1] - d[1]) < 2: continue
        for c in astar(near, d):
            if math.hypot(c[0] - d[0], c[1] - d[1]) >= 4: road.add(c)
    def prune():                                                # no dead-end stubs unless they finish at a destination
        for _ in range(30):
            drop = [c for c in road if sum(((c[0] + a, c[1] + b) in road) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) <= 1 and not any(math.hypot(c[0] - d[0], c[1] - d[1]) <= 6 for d in DEST + list(nc.values()))]
            if not drop: break
            road.difference_update(drop)
        if os.environ.get('DBG'):
            print('DEADENDS', sorted(c for c in road if sum(((c[0]+a,c[1]+b) in road) for a,b in ((1,0),(-1,0),(0,1),(0,-1)))<=1))
    road = {c for c in road if c not in water or c in river}
    prune()
    for (ri, rj) in list(road):                                  # roads run on flat ground: no half-buried slabs cutting through terraces
        for a in range(-2, 3):
            for b in range(-2, 3):
                if (ri + a, rj + b) in level: level[(ri + a, rj + b)] = 0
    dist = {c: 0 for c in road}; fr = list(road)
    for step in range(1, 7):
        nf = []
        for (i, j) in fr:
            for dI, dJ in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (i + dI, j + dJ)
                if n in land and n not in dist: dist[n] = step; nf.append(n)
        fr = nf
    d_of = lambda c: dist.get(c, 9)

    occ, objs = set(), []; cellOf = {}
    def obj(id_, i, j, dx=0, dy=0, k=None, t=None, hill=True, **kw):
        L = lv(i, j) if hill else 0
        m = mk(id_, i, j, dx, dy - (lpx(L) if L else 0))
        if k: m['k'] = k
        if t: m['t'] = t
        elif k and k in CARDS: m['t'] = CARDS[k]['title'] + (' · ' + CARDS[k]['years'] if CARDS[k]['years'] else '')
        if not k and not kw.get('k') and m['w'] >= 250 and not id_.startswith(('terrain', 'bridge', 'lm-', 'cloud', 'comet', 'planet', 'sky-', 'floating', 'hot-air')):
            rr = 2 if m['w'] >= 480 else 1                       # wide sprites need breathing room so they never sit on top of buildings
            cells = [(i + a, j + b) for a in range(-rr, rr + 1) for b in range(-rr, rr + 1) if (a, b) != (0, 0)]
            if any(c in occ or c in road or c in water or c not in land for c in cells): return None
            occ.update(cells)
        m.update(kw); objs.append(m); occ.add((i, j)); cellOf[id(m)] = (i, j); return m
    blocked = set()
    def free(c): return c in land and c not in road and c not in water and c not in occ and c not in blocked and not nw(c[0], c[1], 1)
    def near(i, j, L=None, rad=14):
        for r in range(rad):
            cs = [(i + a, j + b) for a in range(-r, r + 1) for b in range(-r, r + 1) if max(abs(a), abs(b)) == r]
            rnd.shuffle(cs)
            for c in cs:
                if free(c) and (L is None or lv(*c) == L): return c
        return None
    def put(id_, ti, tj, L=None, **kw):
        c = near(ti, tj, L) or near(ti, tj)
        if c: return obj(id_, c[0], c[1], **kw)

    def pt(id_, i, j, rad=5, **kw):
        res = None
        for _ in range(120):
            c = near(i, j, 0, rad)
            if not c: break
            res = obj(id_, c[0], c[1], **kw)
            if res: break
            blocked.add(c)
        blocked.clear()
        return res
    plates = {}
    for (i, j) in land:
        if (i, j) in water: plates[(i, j)] = 'plate-water'; continue
        r, d = region(i, j), d_of((i, j))
        if nw(i, j, 1): g = 'plate-dune' if r in ('lt', 'sk') else 'plate-sand'
        elif nw(i, j, 2) and lv(i, j) == 0: g = 'plate-sand'
        elif r == 'lt': g = 'plate-pineground' if d >= 3 and math.sin(i * .5) + math.cos(j * .42) + math.sin((i + j) * .27) > .1 else 'plate-garden' if d == 2 and (i + j) % 3 == 0 else 'plate-grass'
        elif r == 'dk': g = 'plate-cobble' if d <= 1 else 'plate-plaza' if d <= 3 else 'plate-park'
        elif r == 'aw': g = 'plate-brickpave' if d <= 1 else 'plate-cobble' if d == 2 else 'plate-plaza' if d == 3 else 'plate-park'
        elif r == 'zd': g = 'plate-plaza' if d <= 1 else 'plate-park' if d >= 3 else 'plate-grass'
        elif r == 'rm': g = 'plate-plaza' if d <= 2 else 'plate-garden' if d == 3 and (i + j) % 3 == 0 else 'plate-grass'
        else: g = 'plate-grass' if d >= 2 else 'plate-dune'
        plates[(i, j)] = g
    for k, (ni, nj, T) in NODES.items():
        for a in range(-3, 4):
            for b in range(-3, 4):
                c = (ni + a, nj + b)
                if c in land and c not in water and c not in road and math.hypot(a, b) <= 3.4: plates[c] = 'plate-cobble' if k in ('dk', 'lt') else 'plate-plaza'


    # ================= HAND-BUILT SCENES: one dense stage per timeline stop =================
    def at(id_, i, j, dx=0, dy=0, k=None, t=None, **kw):
        c = (i, j)
        if c not in land or c in road or c in water or c in occ:
            if __import__('os').environ.get('DBG'): print('SKIP', id_, c, 'land' if c in land else 'noland', 'road' if c in road else '', 'water' if c in water else '', 'occ' if c in occ else '')
            return None
        return obj(id_, i, j, dx, dy, k=k, t=t, **kw)
    def ground(ci, cj, r, plate, shape='sq'):
        for a in range(-r, r + 1):
            for b in range(-r, r + 1):
                c = (ci + a, cj + b)
                if c in land and c not in water and (shape == 'sq' or math.hypot(a, b) <= r + .3): plates[c] = plate
    def ringp(ids, ci, cj, r, n, a0=0, ks=None, ry=None):
        for q in range(n):
            a = a0 + 6.2832 * q / n
            at(ids[q % len(ids)], round(ci + r * math.cos(a)), round(cj + (ry or r) * math.sin(a)), k=(ks[q] if ks and q < len(ks) else None))
    def people(ci, cj, n, k=None, rr=2, kinds=('designer',)):
        for q in range(n):
            a = 6.2832 * q / max(1, n)
            at('fig-%s-%s' % (rnd.choice(kinds), rnd.choice('LR')), round(ci + rr * math.cos(a)), round(cj + rr * math.sin(a)), rnd.randint(-8, 8), rnd.randint(-3, 3), k=k)
    def line(id_, i0, j0, i1, j1, step=1, k=None):
        n = max(abs(i1 - i0), abs(j1 - j0)) // step
        for q in range(n + 1):
            at(id_ if isinstance(id_, str) else id_[q % len(id_)], round(i0 + (i1 - i0) * q / max(1, n)), round(j0 + (j1 - j0) * q / max(1, n)), k=k)
    def sky(id_, i, j, h=150): objs.append(mk(id_, i, j, 0, -h))

    # --- 1. LITHUANIA: village green on the Baltic coast ---
    ci, cj = 12, 12
    ground(ci, cj, 8, 'plate-grass'); ground(ci, cj, 3, 'plate-cobble', 'rd'); ground(ci - 5, cj + 4, 2, 'plate-pineground', 'rd'); ground(ci + 5, cj - 5, 2, 'plate-garden', 'rd')
    at('lt-well', ci, cj, t='The village well, where it starts')
    at('lt-brick-hall', ci - 4, cj - 2, k='lt_degree', t='Marketing degree · Lithuania'); at('flag-pole', ci - 3, cj, k='lt_degree'); at('bookshelf', ci - 4, cj, 0, 4, k='lt_degree'); people(ci - 4, cj - 2, 3, 'lt_degree', 2, ('intern',))
    at('lt-workshop', ci + 3, cj - 4, k='lt_web', t='Teaching myself web design · Lithuania'); at('desk-workstation', ci + 4, cj - 2, k='lt_web'); at('device-laptop', ci + 2, cj - 2, k='lt_web'); at('idea-lightbulb', ci + 5, cj - 4, k='lt_web'); at('fig-intern-R', ci + 3, cj - 2, k='lt_web')
    at('lt-church', ci + 4, cj + 3); at('lt-stork-nest', ci + 5, cj + 4); at('lt-windmill', ci - 6, cj + 5); at('lt-sauna', ci - 7, cj - 5)
    for q, (a, b) in enumerate([(-2, -5), (1, -6), (-6, -1), (-6, 2), (2, 4), (-1, 5), (6, 0), (7, -2)]): at(['lt-cottage', 'lt-cottage-b', 'lt-cottage-c', 'lt-cottage-d'][q % 4], ci + a, cj + b)
    at('lt-barn', ci + 7, cj + 3); at('lt-amber-stall', ci + 1, cj + 2); at('market-stall', ci - 2, cj + 2); at('lt-beehives', ci + 6, cj - 6); at('lt-haystack', ci + 6, cj + 6); at('lt-haystack', ci - 7, cj + 1)
    line('lt-fence', ci - 8, cj + 7, ci - 3, cj + 7); line('lt-fence', ci + 2, cj + 8, ci + 8, cj + 8)
    for q in range(16): a = 6.2832 * q / 16; at('tree-pine', round(ci + 8 * math.cos(a)), round(cj + 8 * math.sin(a)))
    for (a, b) in [(-1, -1), (1, 1), (-1, 1), (1, -1), (0, 3), (3, 0)]: at(rnd.choice(['flowerbed', 'plant-flower', 'bench', 'street-lamp']), ci + a, cj + b)
    sky('bird-a-R-up', ci, cj, 170); sky('bird-b-L-down', ci + 2, cj - 3, 190)

    # --- 2. THE MOVE: ferry harbour across the strait ---
    hi, hj = 38, 14
    ground(hi, hj, 4, 'plate-boardwalk')
    at('ferry-terminal', hi, hj, k='ferry_dk', t='Crossing to Denmark'); at('pier-dock', hi - 1, hj + 1); at('lighthouse', hi + 3, hj - 3); at('signpost', hi + 2, hj + 1, k='ferry_dk'); at('kiosk', hi + 1, hj + 3)
    at('container-stack', hi + 3, hj + 3); at('tower-crane', hi + 4, hj - 1); at('bus-stop', hi - 2, hj + 3); at('fig-intern-L', hi, hj + 2, k='ferry_dk'); at('device-phone', hi - 1, hj + 3); at('tree-palm', hi + 4, hj + 4)
    wc = sorted(water, key=lambda c: abs(c[0] - 35) + abs(c[1] - 13))
    if wc:
        objs.append(mk('ferry-boat-x', wc[0][0], wc[0][1], hill=False) if False else mk('ferry-boat-x', wc[0][0], wc[0][1]))
        for c in wc[3:12:4]: objs.append(mk(rnd.choice(['sailboat-hot', 'sailboat-amber']), c[0], c[1]))

    # --- 3. DENMARK: university square beside the canal ---
    ci, cj = 50, 11
    ground(ci, cj, 8, 'plate-plaza'); ground(ci, cj, 4, 'plate-cobble', 'rd'); ground(ci, cj + 8, 1, 'plate-park')
    at('dk-university', ci, cj - 3, k='dk_uni', t='University · concept development · Denmark'); at('fountain', ci, cj + 1); at('dk-roundtower', ci - 6, cj - 2); at('dk-townhall', ci + 6, cj - 2)
    for q, (a, b) in enumerate([(-7, 1), (7, 1), (-7, -3), (7, -3)]): at(['dk-brickrow-a', 'dk-brickrow-b', 'dk-brickrow-c', 'dk-nyhavn-red', 'dk-nyhavn-ochre', 'dk-nyhavn-blue'][q % 6], ci + a, cj + b)
    for a in (-3, -2, 2, 3): at('dk-bike-rack', ci + a, cj + 2, rnd.randint(-8, 8))
    for (a, b) in [(-2, 3), (2, 3), (-3, 5), (3, 5)]: at('cafe-umbrella', ci + a, cj + b)
    at('dk-hotdog', ci - 4, cj + 1); at('dk-hotdog', ci + 4, cj + 1); at('flag-pole', ci - 1, cj - 1); at('flag-pole', ci + 1, cj - 1); at('bench', ci - 1, cj + 3); at('bench', ci + 1, cj + 3)
    for q in range(-5, 6, 2): at('tree-blossom', ci + q, cj + 6)
    people(ci, cj + 1, 7, None, 3, ('designer', 'intern', 'researcher')); at('whiteboard', ci - 2, cj - 1, k='dk_uni'); at('fig-presenter-R', ci - 1, cj - 1, k='dk_uni')

    # --- 4. AW MEDIA: the creative agency block ---
    ci, cj = 44, 48
    ground(ci, cj, 8, 'plate-brickpave'); ground(ci, cj, 3, 'plate-plaza', 'rd')
    at('aw-loft-pink', ci - 3, cj - 3, k='aw_hq'); at('aw-billboard-tower', ci + 3, cj - 3, k='aw_camp'); at('aw-loft-blue', ci - 4, cj + 3, k='aw_sites'); at('aw-dome-studio', ci + 4, cj + 3); at('aw-loft-amber', ci, cj - 6)
    at('aw-containers-a', ci - 7, cj); at('aw-containers-b', ci + 7, cj); at('aw-containers-a', ci - 6, cj + 6); at('aw-containers-b', ci + 6, cj + 6); at('container-stack', ci + 7, cj - 5)
    at('rainbow-arch', ci, cj + 1, t='The campaign gateway'); at('easel', ci - 2, cj + 1, k='aw_camp'); at('easel', ci + 2, cj + 1, k='aw_camp'); at('pinboard', ci - 1, cj - 2, k='aw_sites'); at('billboard', ci + 1, cj - 2, k='aw_camp')
    at('food-truck-R', ci - 5, cj + 1); at('beanbag', ci - 1, cj + 4); at('beanbag', ci + 1, cj + 4); at('design-owl', ci, cj + 5); at('giant-brick-stack', ci + 5, cj); at('device-laptop', ci - 2, cj - 4, k='aw_sites')
    at('fig-manager-L', ci - 2, cj - 2, k='aw_hq'); people(ci, cj, 6, 'aw_camp', 3, ('designer', 'presenter'))
    for q in range(-6, 7, 3): at('street-lamp', ci + q, cj + 7)
    for a in (-7, 7): at('tree-hot', ci + a, cj - 7)

    # --- 5. ZENDESK KNOWLEDGE MANAGEMENT: the climb, tower by tower ---
    ci, cj = 84, 28
    ground(ci, cj, 8, 'plate-plaza'); ground(ci, cj, 3, 'plate-park', 'rd'); ground(ci + 5, cj - 5, 2, 'plate-grass', 'rd')
    at('zd-tower-green', ci - 5, cj + 4, k='zd_pd'); at('bld-stepped-azure', ci - 2, cj + 5, k='zd_spd'); at('zd-tower-bridge', ci + 2, cj + 5, k='zd_lead'); at('bld-hq-azure', ci + 5, cj + 4, k='zd_mgr')
    at('fountain', ci, cj, t='Knowledge, flowing'); at('signpost', ci - 3, cj - 1, k='zd_ia'); at('giant-brick-stack', ci + 3, cj - 1, k='zd_blocks'); at('zd-ticket-sculpture', ci, cj - 4, k='zd_blocks')
    at('store-front', ci - 6, cj - 1, k='zd_self'); at('workshop-whiteboard', ci + 6, cj - 1, k='zd_research'); at('zd-hex-hub', ci + 5, cj - 5); at('zd-pavilion', ci - 5, cj - 5); at('zd-pavilion', ci - 7, cj + 2); at('zd-pavilion', ci + 7, cj + 2)
    at('fig-manager-R', ci + 1, cj + 2, k='zd_team_km'); people(ci, cj + 3, 5, 'zd_team_km', 2, ('designer', 'researcher'))
    for q in range(-6, 7, 2): at('flag-pole', ci + q, cj - 7)
    at('helipad', ci + 7, cj + 7); at('ferris-wheel', ci - 7, cj - 7); at('team-table', ci - 2, cj + 2, k='zd_team_km'); at('plant-tall', ci + 2, cj + 2); at('tree-blossom', ci - 4, cj + 1); at('tree-blossom', ci + 4, cj + 1)
    sky('hot-air-balloon', ci - 2, cj + 1, 210)

    # --- 6. WORKFORCE MANAGEMENT: three cities, one team ---
    ci, cj = 70, 40
    ground(ci, cj, 8, 'plate-cobble'); ground(ci, cj, 2, 'plate-plaza', 'rd')
    at('zd-hex-hub', ci - 5, cj - 4, k='zd_tyme'); at('zd-tower-ring', ci + 5, cj - 4, k='zd_klaus'); at('bld-campus-azure', ci - 5, cj + 4, k='zd_wfm_mgr'); at('bld-hq-sunset', ci + 5, cj + 4, k='zd_wfm_sr')
    at('workshop-whiteboard', ci, cj - 5, k='zd_jtbd'); at('bld-slab-sunset', ci - 7, cj, k='zd_org'); at('balance-scale', ci + 7, cj, k='zd_change'); at('train-station', ci, cj + 7, k='zd_lang', t='Berlin · Lisbon · Kraków')
    for (nm, a, b) in (('Berlin', -3, 1), ('Lisbon', 0, 3), ('Kraków', 3, 1)):
        at('meeting-table', ci + a, cj + b, k='zd_team_a', t='Design team · ' + nm); people(ci + a, cj + b, 4, 'zd_team_a', 1, ('designer',)); at('flag-pole', ci + a, cj + b - 1, t=nm)
    at('fig-manager-R', ci, cj, k='zd_team_a'); at('signpost-30-60-90', ci + 2, cj - 2, k='zd_jtbd'); at('fig-researcher-R', ci - 1, cj - 2, k='zd_team_a')
    at('fig-manager-L', ci + 6, cj + 1, k='zd_team_b'); at('fig-designer-L', ci + 7, cj + 2, k='zd_team_b'); at('fig-designer-L', ci + 6, cj + 3, k='zd_team_b')
    for q in range(-6, 7, 3): at('street-lamp', ci + q, cj - 7)
    for (a, b) in [(-2, -6), (2, -6), (-7, -3), (7, -3)]: at('tree-green', ci + a, cj + b)
    at('milestone-9m', ci - 2, cj + 6); at('milestone-18m', ci + 2, cj + 6); at('stat-board-6pct', ci - 6, cj - 1)

    # --- 7. REMOTE: the global district ---
    ci, cj = 74, 56
    ground(ci, cj, 9, 'plate-plaza'); ground(ci, cj, 4, 'plate-park', 'rd')
    at('rm-tower-rings', ci, cj - 2, k='rm_hq'); at('rm-globe-big', ci, cj + 2, t='Design for a world of work'); at('fig-manager-R', ci - 2, cj, k='rm_hq')
    areas = ['bld-slab-azure', 'bld-round-magenta', 'bld-stepped-sunset', 'rm-clock-tower', 'bld-twin-sunset', 'bld-cantilever-magenta', 'bld-pagoda-azure']
    for q, b in enumerate(areas):
        a = -2.9 + 2.6 * q / 6 * 1.0 * 2.4
        ti, tj = round(ci + 7 * math.cos(a)), round(cj + 7 * math.sin(a))
        at(b, ti, tj, k='rm_a%d' % (q + 1))
        for dq, dd in enumerate(((1, 0), (0, 1))): at('fig-designer-' + 'LR'[(q + dq) % 2], ti - dd[0] * 1 + (0 if dq else -1), tj + dd[1] - (1 if dq == 0 else 0), k='rm_a%d' % (q + 1))
    at('bld-greenhouse-sunset', ci - 4, cj - 4, k='rm_ds'); at('bld-greenhouse-azure', ci + 4, cj - 4, k='rm_ds'); at('portal-gate', ci - 3, cj + 3, k='rm_ai'); at('robot-buddy', ci - 2, cj + 3, k='rm_aiid'); at('icon-sync', ci + 3, cj + 3, k='rm_auto'); at('screen-web-home', ci + 2, cj + 3, k='rm_plat')
    at('idea-lightbulb', ci - 4, cj + 2, k='rm_ai'); at('brick-cat', ci - 4, cj + 3, k='rm_ai'); at('rm-terminal', ci + 8, cj + 1); at('helipad', ci - 8, cj - 1); at('solar-array', ci - 8, cj + 4); at('wind-turbine', ci + 8, cj - 5); at('wind-turbine', ci + 8, cj - 3)
    for q in range(-8, 9, 4): at('rm-flags', ci + q, cj + 8)
    for q in range(-7, 8, 7): at('tree-palm', ci + q, cj - 8)
    sky('sky-whale', ci + 3, cj - 6, 230); sky('hot-air-balloon', ci - 5, cj + 1, 200)

    # --- 8. SKILLS: the lighthouse headland ---
    ci, cj = 14, 58
    ground(ci, cj, 8, 'plate-grass'); ground(ci, cj, 3, 'plate-plaza', 'rd')
    at('sk-lighthouse', ci - 7, cj + 7, t='A lighthouse for the road ahead'); at('sk-observatory', ci + 5, cj - 5); at('sk-library', ci - 5, cj - 5); at('rainbow-arch', ci, cj - 7, t='The road ahead')
    SKB = [('bld-round-azure', 'sk_lead'), ('bld-stepped-magenta', 'sk_change'), ('bld-hq-azure', 'sk_ai'), ('bld-twin-sunset', 'sk_research'), ('bld-slab-azure', 'sk_ds'),
           ('bld-campus-magenta', 'sk_coach'), ('bld-greenhouse-azure', 'sk_culture'), ('bld-cantilever-sunset', 'sk_auth'), ('bld-pagoda-magenta', 'sk_eq')]
    for q, (b, k) in enumerate(SKB):
        a, bb = q % 3 - 1, q // 3 - 1; put(b, ci + a * 5 - 1, cj + bb * 5, k=k, lbl=CARDS[k]['title'])
    at('icon-trophy', ci - 3, cj + 2, k='sk_lead'); at('icon-compass', ci + 1, cj + 2, k='sk_change'); at('icon-heart', ci + 1, cj + 6, k='sk_eq'); at('icon-star', ci - 3, cj + 6, k='sk_auth'); at('icon-medal', ci + 5, cj + 2, k='sk_coach')
    for q in range(10): a = 6.2832 * q / 10; at('tree-pine' if q % 2 else 'tree-palm', round(ci + 7.5 * math.cos(a)), round(cj + 7.5 * math.sin(a)))
    people(ci, cj, 6, None, 2, ('designer', 'manager', 'presenter')); sky('comet', ci, cj, 240); sky('hot-air-balloon', ci + 3, cj + 5, 200)

    # ---------- THE HEART OF THE MAP: the CV experience sign, and Dovile's car parked beside it ----------
    mi, mj = 52, 34
    ground(mi, mj, 5, 'plate-plaza'); ground(mi, mj, 1, 'plate-cobble')
    clear_zone = {(mi + a, mj + b) for a in range(-5, 6) for b in range(-5, 6)}
    for q in list(objs):
        pass
    for q in range(-3, 4): at('flag-pole', mi + q, mj - 3)
    for q in range(-3, 4, 2): at('flowerbed', mi + q, mj + 3)
    rc = [c for c in sorted(road, key=lambda c: abs(c[0] - mi) + abs(c[1] - mj)) if (c[0] + 1, c[1]) in road and (c[0] - 1, c[1]) in road and lv(*c) == 0 and c not in river]
    objs.append(mk('sign-cv-experience', mi, mj, 0, 0)); occ |= {c for c in clear_zone if c not in road}
    if rc: objs.append(mk('car-dovile-R', rc[0][0], rc[0][1]))
    sky('hot-air-balloon', mi - 2, mj + 2, 230);

    # ---------- SHOWPIECE LANDMARKS: one bold silhouette per chapter ----------
    ci, cj = 12, 12; at('lm-lt-dawn-gate', ci - 1, cj - 6, t='The gate where it began · Lithuania')
    at('lm-dk-spiral-spire', 50, 7, k='dk_uni', t='Denmark · a spire that twists upward')
    at('lm-aw-megaphone', 41, 45, k='aw_camp', t='AW Media · make some noise')
    at('lm-zd-ziggurat', 80, 24, k='zd_lead', t='Zendesk · four steps up'); at('lm-zd-ziggurat', 88, 32, k='zd_mgr', t='Zendesk · four steps up')
    at('lm-wfm-tv-tower', 66, 36, k='zd_klaus', t='Berlin · Lisbon · Kraków')
    at('lm-rm-orbit-globe', 68, 60, k='rm_hq', t='Remote · a world of work')
    at('lm-sk-star-beacon', 9, 62, t='A beacon for what comes next')

    # ---------- VILNIUS OLD TOWN (Lithuania) ----------
    vi, vj = 23, 21
    ground(vi, vj, 8, 'plate-vilnius-cobble'); ground(vi, vj, 2, 'plate-plaza', 'rd')
    pt('lt-cathedral', vi, vj - 5, t='Vilnius Cathedral Square'); pt('lt-gediminas', vi + 6, vj - 6, t='Gediminas Tower, over the old town'); pt('lt-st-anne', vi - 6, vj - 1, t='St. Anne’s, brick gothic')
    pt('lt-angel', vi + 6, vj + 4, t='The angel of Užupis'); pt('lt-tv-tower', vi + 9, vj + 8, t='Vilnius TV tower')
    for q in range(-5, 6, 2): pt(['lt-vilnius-a', 'lt-vilnius-b', 'lt-vilnius-c', 'lt-vilnius-d'][q % 4], vi + q, vj + 6)
    for q in range(-4, 5, 2): pt(['lt-vilnius-c', 'lt-vilnius-d', 'lt-vilnius-a', 'lt-vilnius-b'][q % 4], vi + q, vj + 3 if abs(q) > 2 else vj + 8)
    for q in range(-7, 8, 3): pt(['lt-vilnius-b', 'lt-vilnius-a'][q % 2], vi - 7, vj + q)
    pt('lt-flag-pole', vi - 2, vj - 2); pt('lt-flag-trio', vi + 2, vj - 2); pt('fountain', vi, vj)
    for (a, b) in [(-3, 1), (3, 1), (-2, 2), (2, 2)]: pt('cafe-umbrella', vi + a, vj + b)
    for (a, b) in [(-1, -2), (1, -2), (0, 4), (4, 0), (-4, 0)]: pt(rnd.choice(['street-lamp', 'bench', 'flowerbed', 'tree-blossom']), vi + a, vj + b)
    pt('market-stall', vi + 4, vj + 2); pt('lt-amber-stall', vi - 4, vj + 2); people(vi, vj, 6, None, 3, ('designer', 'intern', 'researcher'))
    sky('hot-air-balloon', vi + 2, vj - 3, 210)

    # ---------- COPENHAGEN: bike-lane city by the harbour ----------
    pi_, pj_ = 59, 21
    ground(pi_, pj_, 8, 'plate-plaza'); ground(pi_, pj_, 3, 'plate-cobble', 'rd')
    pt('dk-tivoli', pi_ - 4, pj_ - 4, t='Tivoli · lights and rides'); pt('dk-townhall', pi_ + 4, pj_ - 5); pt('dk-roundtower', pi_ - 6, pj_ + 1)
    pt('dk-mermaid', pi_ + 7, pj_ + 6, t='The Little Mermaid'); pt('dk-bike-park', pi_ + 2, pj_ + 2, t='Thousands of bikes, parked'); pt('dk-flower-cart', pi_ - 2, pj_ + 3); pt('dk-smorrebrod', pi_ + 3, pj_ + 5, t='Smørrebrød')
    for q, (a, b) in enumerate([(-7, -2), (-7, 3), (-7, 6), (6, -1), (7, 1), (-2, -7), (2, -7), (-1, 6), (1, 6)]): pt(['dk-nyhavn-red', 'dk-nyhavn-ochre', 'dk-nyhavn-blue', 'dk-nyhavn-cream', 'dk-brickrow-a', 'dk-brickrow-c'][q % 6], pi_ + a, pj_ + b)
    for a in (-4, 0, 4): pt('dk-flag-pole', pi_ + a, pj_ - 1)
    pt('dk-flag-banner', pi_, pj_ - 7, t='Dannebrog'); pt('dk-bunting', pi_ - 4, pj_ + 5); pt('dk-bunting', pi_ + 4, pj_ - 2)
    for a in (-3, 3): pt('dk-bike-rack', pi_ + a, pj_ + 4)
    for (a, b) in [(-2, 0), (2, 0), (0, 2), (0, -3)]: pt(rnd.choice(['tree-blossom', 'bench', 'street-lamp', 'flowerbed']), pi_ + a, pj_ + b)
    people(pi_, pj_ + 1, 8, None, 3, ('designer', 'intern', 'researcher'))
    # Danish flags around the Denmark university square, the canal and the ferry landing
    ci, cj = 50, 11
    for a in (-7, -4, 4, 7): pt('dk-flag-pole', ci + a, cj + 1)
    pt('dk-flag-trio', ci - 2, cj - 4); pt('dk-flag-banner', ci + 3, cj - 6, t='Dannebrog'); pt('dk-bunting', ci - 4, cj + 4); pt('dk-bunting', ci + 2, cj + 4)
    pt('dk-flag-pole', 39, 14); pt('dk-flag-pole', 37, 15); pt('dk-flag-trio', 40, 16)

    # ---------- PILLAR SHOWCASES: each key place gets a clear stage and the real monuments of its city ----------
    KEEP = ('fig-', 'flowerbed', 'fountain', 'bench', 'street-lamp', 'dk-flag', 'lt-flag', 'tree-blossom', 'plant-flower')
    def clear_area(i0, j0, i1, j1):
        keep = []
        for m in objs:
            c = cellOf.get(id(m))
            if c and i0 <= c[0] <= i1 and j0 <= c[1] <= j1 and not m.get('k') and not m['id'].startswith(KEEP) and m['id'] not in ('dk-university', 'lt-brick-hall', 'fountain'):
                occ.discard(c); continue
            keep.append(m)
        objs[:] = keep
    def path(a, b, plate, w=1):
        n = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
        for q in range(n + 1):
            ci_, cj_ = round(a[0] + (b[0] - a[0]) * q / max(1, n)), round(a[1] + (b[1] - a[1]) * q / max(1, n))
            for da in range(w):
                for db in range(w):
                    c = (ci_ + da, cj_ + db)
                    if c in land and c not in water and c not in road: plates[c] = plate
    # DENMARK: the university square gets the city's famous monuments around it, joined to Copenhagen by a promenade
    clear_area(43, 3, 57, 12)
    ground(50, 9, 7, 'plate-plaza'); ground(50, 8, 3, 'plate-cobble', 'rd')
    for (id_, a, b, t) in [('dk-christiansborg', 55, 6, 'Christiansborg Palace'), ('dk-green-spire-church', 45, 6, 'A copper-green spire'), ('dk-tivoli', 57, 11, 'Tivoli'), ('dk-townhall', 43, 10, 'Copenhagen City Hall')]: pt(id_, a, b, t=t)
    pt('dk-mermaid', 47, 13, t='The Little Mermaid'); pt('dk-flower-cart', 53, 12); pt('dk-smorrebrod', 48, 12)
    for a in (-4, -2, 2, 4): pt('dk-flag-pole', 50 + a, 10)
    path((50, 13), (59, 21), 'plate-cobble', 2)
    for q in range(2, 9, 2): pt('street-lamp', 50 + q, 13 + round(q * 8 / 9) + 2)
    # LITHUANIA: village green linked to Vilnius Old Town
    path((14, 14), (23, 21), 'plate-vilnius-cobble', 2)
    for q in range(15, 23, 2): pt('street-lamp', q + 2, q)

    if os.environ.get('PROBE'):
        for c in [(30,44),(32,50),(30,52),(28,48),(34,46),(58,56),(60,50),(32,40)]:
            print('PROBE', c, c in land, level.get(c), c in road, c in lake, region(*c))
    # ---------- STAGES FOR THE OTHER KEY PLACES: clear space, a plaza, the city's/company's own monuments, a path to the road ----------
    def stage(ci_, cj_, r_, plate, items, link=None):
        clear_area(ci_ - r_, cj_ - r_, ci_ + r_, cj_ + r_)
        ground(ci_, cj_, r_ - 1, plate); ground(ci_, cj_, 2, 'plate-plaza', 'rd')
        for it in items:
            id_, a_, b_ = it[0], it[1], it[2]; kw = it[3] if len(it) > 3 else {}
            pt(id_, ci_ + a_, cj_ + b_, 3, **kw)
        if link: path((ci_, cj_), link, plate, 2)
    stage(44, 48, 9, 'plate-plaza', [('lm-aw-megaphone', -5, -5), ('aw-billboard-tower', 5, -5), ('aw-dome-studio', 6, 2), ('aw-loft-blue', -6, 3), ('ob-desk-lamp', 0, 6), ('ob-palette', -3, 6), ('aw-loft-amber', 0, -7), ('street-lamp', -2, 2), ('street-lamp', 2, 2)], (44, 40))
    stage(84, 28, 10, 'plate-plaza', [('zd-tower-ring', -6, -5), ('zd-hex-hub', 6, -5), ('zd-pavilion', -7, 4), ('ob-book-tower', 7, 4), ('zd-tower-green', 0, -8), ('ob-heart', 0, 7), ('street-lamp', -3, 3), ('street-lamp', 3, 3)], (78, 34))
    stage(70, 41, 9, 'plate-plaza', [('flag-germany', -4, 4), ('flag-portugal', 0, 5), ('flag-poland', 4, 4), ('ob-chess', 6, -3), ('ob-sundial', -6, -3), ('street-lamp', -2, -2), ('street-lamp', 2, -2)], (66, 46))
    stage(74, 57, 10, 'plate-plaza', [('rm-tower-rings', -6, -5), ('rm-clock-tower', 6, -5), ('rm-globe-big', 0, -7), ('ob-stage', 0, 7), ('rm-flags', -7, 3), ('rm-flags', 7, 3), ('ob-sundial', 6, 5), ('street-lamp', -3, 2), ('street-lamp', 3, 2)], (80, 62))
    stage(28, 44, 8, 'plate-plaza', [('sl-north-star', 0, 0, {'k': 'sl_hq', 't': 'Strategic design leadership'}), ('sl-ai-principles', -4, -3, {'k': 'sl_ai', 'lbl': 'Remote AI direction'}), ('sl-automation-canvas', 4, -3, {'k': 'sl_auto', 'lbl': 'Automations canvas'}), ('sl-leave-care', 0, 5, {'k': 'sl_loa', 'lbl': 'Leave of absence'}), ('street-lamp', -6, 2), ('street-lamp', 6, 2), ('tree-blossom', -6, 6), ('tree-blossom', 6, 6)], None)
    stage(14, 58, 9, 'plate-plaza', [('sk-lighthouse', -6, 5), ('sk-observatory', 6, -5), ('sk-library', -6, -5), ('ob-dome-garden', 6, 5)], None)

    pt('logo-zendesk', 84, 33, 6, t='Zendesk'); pt('logo-zendesk', 80, 24, 6); pt('logo-remote', 74, 52, 6, t='Remote'); pt('logo-remote', 79, 60, 6)

    # ---------- MORE VILNIUS + COPENHAGEN LANDMARKS ----------
    for (id_, a, b, t) in [('lt-arch-passage', 21, 18, 'Vilnius: an arched passage'), ('lt-arch-passage', 27, 23, None), ('lt-old-town-block', 20, 22, 'Old Town rooftops'), ('lt-old-town-block', 26, 19, None), ('lt-old-town-block', 23, 25, None),
                           ('lt-onion-church', 19, 16, 'Vilnius: onion domes'), ('lt-uni-arcade', 28, 16, 'Vilnius University courtyards'), ('lt-amber-market', 24, 21, 'Amber market'), ('lt-amber-market', 20, 26, None)]:
        pt(id_, a, b, 14, **({'t': t} if t else {}))
    for (id_, a, b, t) in [('dk-coaster', 62, 17, 'Tivoli rollercoaster'), ('dk-market-hall', 56, 25, 'Torvehallerne market hall'), ('dk-opera', 64, 24, 'The Opera House'), ('dk-market-hall', 52, 17, None)]:
        pt(id_, a, b, 14, **({'t': t} if t else {}))
    for (id_, a, b, t) in [('dk-rosenborg', 54, 18, 'Rosenborg Castle'), ('dk-amalienborg', 61, 27, 'Amalienborg Palace'), ('dk-marble-church', 66, 20, 'The Marble Church'), ('dk-black-diamond', 49, 24, 'The Black Diamond library'), ('dk-borsen', 46, 18, 'Børsen and its dragon spire'), ('dk-central-station', 58, 31, 'Copenhagen Central Station')]:
        pt(id_, a, b, 14, t=t)
    for i in range(41, 70, 9):
        if (i, CANAL_J) in river and (i, CANAL_J) not in road: objs.append(mk('dk-tall-ship', i, CANAL_J))

    # ---------- NEW SHOWPIECE OBJECTS, placed where they tell something ----------
    pt('ob-giant-pencil', 17, 11, 12, t='Self-taught: the first pencil'); pt('ob-book-tower', 8, 9, 12, t='A marketing degree, in books')
    pt('ob-coffee', 56, 15, 12, t='Copenhagen coffee'); pt('ob-palette', 46, 14, 12, t='Concept development')
    pt('ob-desk-lamp', 41, 50, 12, t='Late nights at AW Media'); pt('ob-palette', 48, 46, 12); pt('ob-giant-pencil', 49, 52, 12)
    pt('ob-chess', 74, 42, 12, t='Strategy'); pt('ob-book-tower', 78, 36, 12, t='Knowledge management'); pt('ob-heart', 84, 33, 12, t='Teams I love')
    pt('ob-sundial', 70, 55, 12, t='Time zones'); pt('ob-kite-tree', 78, 60, 12); pt('ob-stage', 80, 58, 12, t='Stage for the AI vision'); pt('ob-dome-garden', 18, 56, 12, t='Growing what comes next')

    # ---------- IMAGINATION BURSTS: each chapter gets its own colourful dreamscape ----------
    def burst(ci, cj, ground_ids, sky_ids, r=7, n=7, h0=170):
        for q in range(n):
            a = 6.2832 * q / n + rnd.random() * .5; rr = r + 4 + rnd.randint(0, 2)
            at(ground_ids[q % len(ground_ids)], round(ci + rr * math.cos(a)), round(cj + rr * math.sin(a)))
        for q, id_ in enumerate(sky_ids):
            a = 6.2832 * q / len(sky_ids) + 1; sky(id_, round(ci + (r + 3) * math.cos(a)), round(cj + (r + 3) * math.sin(a)), h0 + 30 * (q % 3))
    burst(12, 12, ['rainbow-arch', 'plant-flower', 'lt-stork-nest', 'carousel', 'plant-flower'], ['cloud-a', 'bird-a-L-up', 'cloud-b', 'hot-air-balloon', 'comet'])
    burst(38, 14, ['wave-sculpture', 'rainbow-arch', 'beach-umbrella'], ['cloud-c', 'sky-whale', 'bird-b-R-up'], 5, 4)
    burst(50, 11, ['wave-sculpture', 'exploding-ideas', 'carousel', 'rainbow-arch', 'plant-flower'], ['comet', 'hot-air-balloon'], 8, 6)
    burst(44, 48, ['exploding-ideas', 'rainbow-arch', 'icon-paper-plane', 'volcano', 'idea-lightbulb', 'icon-pixel-grid', 'carousel'], ['comet', 'cloud-c', 'sky-whale', 'rocket'], 8, 9)
    burst(84, 28, ['icon-puzzle', 'exploding-ideas', 'idea-lightbulb', 'rainbow-arch', 'icon-compass', 'icon-star'], ['planet-ring', 'cloud-a', 'floating-island', 'comet', 'hot-air-balloon'], 8, 9)
    burst(70, 40, ['icon-sync', 'hourglass', 'icon-versus', 'countdown-clock', 'rainbow-arch', 'icon-calendar-30'], ['cloud-b', 'floating-island', 'sky-whale', 'comet'], 8, 8)
    burst(74, 56, ['rainbow-arch', 'exploding-ideas', 'icon-bolt', 'rocket', 'icon-eye', 'icon-shield', 'icon-key'], ['planet-ring', 'sky-whale', 'comet', 'floating-island', 'hot-air-balloon', 'cloud-c'], 9, 10, 200)
    burst(14, 58, ['rainbow-arch', 'icon-heart', 'icon-star', 'icon-trophy', 'exploding-ideas'], ['comet', 'planet-ring', 'cloud-a', 'sky-whale', 'rocket'], 8, 8, 220)
    for q in range(40): sky(rnd.choice(['cloud-a', 'cloud-b', 'cloud-c']), rnd.randint(0, 104), rnd.randint(0, 76), rnd.randint(260, 380))
    for q in range(10): sky(rnd.choice(['bird-a-L-up', 'bird-a-R-down', 'bird-b-L-up', 'bird-b-R-down']), rnd.randint(5, 100), rnd.randint(5, 70), rnd.randint(120, 260))

    # ---------- LANDMARKS ----------
    put('lt-brick-hall', 9, 9, L=2, k='lt_degree', t='Marketing degree · Lithuania'); put('lt-workshop', 21, 12, k='lt_web', t='Teaching myself web design · Lithuania'); put('fig-intern-R', 20, 14, k='lt_web')
    put('lt-church', 22, 20); put('lt-windmill', 26, 6, L=1)
    put('lt-cottage-b', 28, 30); put('lt-sauna', 30, 34); put('lt-amber-stall', 20, 40)
    def straight(lo, hi):
        return [c for c in sorted(road) if lo <= c[0] <= hi and (c[0] - 1, c[1]) in road and (c[0] + 1, c[1]) in road and (c[0], c[1] - 1) not in road and (c[0], c[1] + 1) not in road and lv(*c) == 0 and c not in river]
    a1 = straight(6, 14)
    if a1: obj('welcome-arch-R', *a1[0], t='Welcome to Dovile Janule’s career world')
    a2 = straight(34, 42)
    if a2: obj('welcome-arch-R', *a2[0], k='ferry_dk', t='Crossing to Denmark')
    cols = ['ochre', 'red', 'teal', 'pink', 'blue', 'cream', 'green', 'orange']
    for n, i in enumerate(range(37, 70)):
        c = (i, CANAL_J - 1)
        if free(c) and lv(*c) == 0: obj('dk-nyhavn-' + cols[(n * 3) % 8], *c)
    for i in range(40, 70, 5):
        if (i, CANAL_J) in river and (i, CANAL_J) not in road: obj('dk-canal-boat', i, CANAL_J, hill=False)
    put('dk-university', 48, 8, k='dk_uni', t='University · concept development · Denmark'); put('dk-townhall', 56, 24); put('dk-roundtower', 42, 24); put('dk-warehouse', 62, 19); put('dk-hotdog', 50, 19); put('dk-hotdog', 60, 20)
    put('aw-loft-pink', 44, 44, k='aw_hq'); put('aw-billboard-tower', 50, 46, k='aw_camp'); put('aw-loft-blue', 40, 52, k='aw_sites'); put('fig-manager-L', 45, 46, k='aw_hq')
    put('fig-intern-L', 52, 40, k='dk_both'); put('fig-intern-R', 53, 41, k='dk_both'); put('icon-sync', 54, 40, k='dk_both')
    put('zd-tower-green', 80, 30, L=1, k='zd_pd'); put('bld-stepped-azure', 83, 27, L=2, k='zd_spd'); put('zd-tower-bridge', 86, 24, L=3, k='zd_lead'); put('bld-hq-azure', 88, 21, L=4, k='zd_mgr')
    for (id_, k, i, j) in [('signpost', 'zd_ia', 78, 22), ('giant-brick-stack', 'zd_blocks', 82, 33), ('workshop-whiteboard', 'zd_research', 90, 28), ('store-front', 'zd_self', 86, 32), ('zd-ticket-sculpture', 'zd_blocks', 76, 34)]: put(id_, i, j, k=k)
    put('fig-manager-R', 85, 29, k='zd_team_km')
    for (i, j) in [(86, 29), (86, 31), (87, 30)]: put('fig-designer-' + rnd.choice('LR'), i, j, k='zd_team_km')
    put('zd-hex-hub', 74, 42, k='zd_tyme'); put('zd-tower-ring', 80, 42, k='zd_klaus'); put('bld-campus-azure', 68, 38, k='zd_wfm_mgr'); put('bld-hq-sunset', 76, 46, k='zd_wfm_sr')
    put('workshop-whiteboard', 66, 44, k='zd_jtbd'); put('bld-slab-sunset', 90, 44, k='zd_org'); put('balance-scale', 84, 46, k='zd_change'); put('lighthouse', 94, 50, k='zd_lang')
    put('zd-pavilion', 72, 36); put('zd-pavilion', 84, 38)
    put('fig-manager-R', 78, 38, k='zd_team_a')
    for (i, j) in [(79, 39), (79, 40), (80, 38), (80, 40), (81, 39)]: put('fig-designer-' + rnd.choice('LR'), i, j, k='zd_team_a')
    put('fig-researcher-R', 82, 38, k='zd_team_a'); put('fig-presenter-R', 82, 40, k='zd_team_a')
    put('fig-manager-L', 70, 48, k='zd_team_b'); put('fig-designer-L', 71, 49, k='zd_team_b'); put('fig-designer-L', 69, 49, k='zd_team_b')
    put('rm-globe-big', 74, 60); put('rm-tower-rings', 74, 54, k='rm_hq'); put('fig-manager-R', 72, 58, k='rm_hq'); put('bld-greenhouse-sunset', 64, 56, k='rm_ds')
    areas = ['bld-slab-azure', 'bld-round-magenta', 'bld-stepped-sunset', 'rm-clock-tower', 'bld-twin-sunset', 'bld-cantilever-magenta', 'bld-pagoda-azure']
    for n, b in enumerate(areas):
        a = math.pi * (.05 + n / 6.0); ti, tj = round(74 + 11 * math.cos(a)), round(66 + 6 * math.sin(a))
        m = put(b, ti, tj, k='rm_a%d' % (n + 1))
        if m: put('fig-designer-' + 'LR'[n % 2], ti, tj - 1, k='rm_a%d' % (n + 1))
    for n, (b, k) in enumerate([('portal-gate', 'rm_ai'), ('robot-buddy', 'rm_aiid'), ('icon-sync', 'rm_auto'), ('screen-web-home', 'rm_plat')]): put(b, 82 + n * 3, 58, k=k)
    put('rm-terminal', 92, 66); put('rm-flags', 80, 52); put('rm-flags', 66, 64)
    put('sk-lighthouse', 8, 68, t='A lighthouse for the road ahead'); put('sk-observatory', 20, 56, L=2); put('sk-library', 10, 52, L=2)

    # ---------- DENSE FILL ----------
    FRONT = {
     'lt': ['lt-cottage', 'lt-cottage-b', 'lt-cottage-c', 'lt-cottage-d', 'lt-cottage', 'lt-barn', 'lt-sauna'],
     'dk': ['dk-brickrow-a', 'dk-brickrow-b', 'dk-brickrow-c', 'dk-nyhavn-red', 'dk-nyhavn-ochre', 'dk-nyhavn-blue', 'dk-nyhavn-cream'],
     'aw': ['aw-loft-pink', 'aw-loft-blue', 'aw-loft-amber', 'aw-containers-a', 'aw-containers-b', 'aw-loft-blue'],
     'zd': ['zd-tower-green', 'zd-pavilion', 'zd-hex-hub', 'zd-pavilion', 'zd-tower-ring', 'zd-tower-bridge', 'zd-pavilion', 'zd-tower-green'],
     'rm': ['rm-tower-rings', 'bld-round-azure', 'rm-terminal', 'rm-clock-tower', 'bld-twin-azure', 'rm-flags', 'bld-greenhouse-azure'],
     'sk': ['house-azure', 'house-sunset', 'house-magenta', 'lt-cottage-b']}
    SECOND = {
     'lt': ['lt-fence', 'lt-haystack', 'tree-pine', 'tree-pine', 'lt-beehives', 'flowerbed', 'tree-pine', 'lt-cottage-b'],
     'dk': ['dk-brickrow-a', 'dk-brickrow-c', 'tree-blossom', 'dk-bike-rack', 'cafe-umbrella', 'bench', 'tree-green'],
     'aw': ['aw-containers-a', 'aw-billboard-tower', 'aw-dome-studio', 'aw-containers-b', 'bench', 'tree-hot'],
     'zd': ['tree-green', 'zd-pavilion', 'tree-blossom', 'bush-round', 'bench', 'flowerbed'],
     'rm': ['tree-palm', 'rm-flags', 'bush-round', 'bench', 'tree-hot', 'bld-greenhouse-azure'],
     'sk': ['tree-pine', 'tree-green', 'rock-cluster', 'flowerbed', 'bush-round']}
    INTERIOR = {
     'lt': ['tree-pine', 'tree-pine', 'tree-pine', 'tree-green', 'lt-haystack', 'flowerbed', 'bush-round'],
     'dk': ['tree-blossom', 'tree-green', 'bench', 'dk-bike-rack', 'flowerbed'],
     'aw': ['tree-hot', 'bench', 'tree-blossom', 'street-lamp'],
     'zd': ['tree-green', 'tree-green', 'tree-blossom', 'bush-round', 'tree-tall', 'rock-cluster'],
     'rm': ['tree-palm', 'tree-green', 'bush-round', 'tree-hot', 'street-lamp'],
     'sk': ['tree-pine', 'tree-green', 'tree-palm', 'rock-cluster', 'bush-round']}
    DENS = {'lt': (.7, .55, .5), 'dk': (.95, .8, .4), 'aw': (.9, .75, .45), 'zd': (.7, .55, .5), 'rm': (.75, .5, .45), 'sk': (.5, .45, .5)}
    # ---- GROVES & PARKS: tidy clusters instead of scattered single trees ----
    forest = {}
    def grove_noise(i, j): return math.sin(i * .13 + 1.7) * math.cos(j * .11 + .4) + .6 * math.sin((i + j) * .07 + 2.1) + .5 * math.cos((i - j) * .09)
    for (i, j) in sorted(land):
        c = (i, j)
        if c in road or c in occ or c in water or lv(i, j) >= 3 or plates.get(c) in ('plate-sand', 'plate-dune'): continue
        if any(abs(i - ni) < 6 and abs(j - nj) < 6 for ni, nj, T in NODES.values()): continue
        n = grove_noise(i, j)
        if n > .75:
            r = region(i, j); blk = ((i // 9) * 7 + (j // 9) * 13) % 3
            sp = ['tree-pine', 'tree-pine', 'tree-pine'] if r in ('lt', 'sk') else (['tree-green', 'tree-tall', 'tree-green'] if blk == 0 else ['tree-blossom', 'tree-green', 'tree-blossom'] if blk == 1 else ['tree-hot', 'tree-green', 'tree-tall'])
            forest[c] = sp[(i * 3 + j) % 3] if n > .95 else 'bush-round'
            plates[c] = 'plate-pineground' if r in ('lt', 'sk') else 'plate-park'
    for pi2 in range(9, 100, 13):
        for pj2 in range(9, 72, 13):
            pc = (pi2 + (pj2 // 13) % 2 * 6, pj2)
            if pc not in land or pc in road or pc in water or lv(*pc) or any(abs(pc[0] - ni) < 7 and abs(pc[1] - nj) < 7 for ni, nj, T in NODES.values()) or grove_noise(*pc) > .5: continue
            if any((pc[0] + a, pc[1] + b) in road or (pc[0] + a, pc[1] + b) not in land or (pc[0] + a, pc[1] + b) in water for a in range(-3, 4) for b in range(-3, 4)): continue
            for a in range(-3, 4):
                for b in range(-3, 4):
                    plates[(pc[0] + a, pc[1] + b)] = 'plate-park'; forest.pop((pc[0] + a, pc[1] + b), None)
                    if max(abs(a), abs(b)) == 3 and (a + b) % 2 == 0: obj('tree-blossom', pc[0] + a, pc[1] + b)
            pk_n = globals().get('_pk', 0); globals()['_pk'] = pk_n + 1
            pt(['ob-ferris-wheel', 'ob-treehouse', 'ob-stage', 'ob-dome-garden', 'ob-rocket-slide', 'ob-kite-tree', 'ob-heart', 'ob-sundial', 'ob-chess'][pk_n % 9], pc[0], pc[1], 4); at('bench', pc[0] - 1, pc[1] + 2); at('bench', pc[0] + 1, pc[1] - 2); at('flowerbed', pc[0] + 2, pc[1] + 1); at('flowerbed', pc[0] - 2, pc[1] - 1); at('street-lamp', pc[0] + 2, pc[1] + 2); at('street-lamp', pc[0] - 2, pc[1] - 2)

    for (i, j) in sorted(land):
        c = (i, j)
        if c in road or c in occ or c in water: continue
        g = plates.get(c); r = region(i, j); d = d_of(c); L = lv(i, j)
        if g in ('plate-sand', 'plate-dune'):
            x = rnd.random()
            if x < .1: obj('tree-pine' if r in ('lt', 'sk') else 'tree-palm', i, j, rnd.randint(-14, 14))
            elif x < .17: obj('rock-cluster' if r in ('lt', 'sk') else 'beach-umbrella', i, j)
            continue
        p1, p2, p3 = DENS[r]
        if L >= 3: p1, p2, p3 = .1, .25, .6
        elif L == 2: p1, p2, p3 = .3, .4, .6
        if any(abs(i - ni) < 4 and abs(j - nj) < 4 for ni, nj, T in NODES.values()): continue
        if d == 1 and rnd.random() < p1: obj(rnd.choice(FRONT[r]), i, j)
        elif d == 2 and rnd.random() < p2: obj(rnd.choice(SECOND[r]), i, j, rnd.randint(-8, 8), rnd.randint(-3, 3))
        elif d >= 3 and c in forest: obj(forest[c], i, j, 0, 0)
        elif d >= 3: continue
        elif d == 1 and rnd.random() < .3: obj(rnd.choice(['street-lamp', 'bench']), i, j)
    for n in range(24):
        i, j = rnd.choice([(-5, rnd.randint(0, 74)), (rnd.randint(0, 104), -5), (108, rnd.randint(0, 74)), (rnd.randint(0, 104), 80)])
        if (i, j) not in land: objs.append(mk(rnd.choice(['sailboat-hot', 'sailboat-amber']), i, j))

    # ---------- traffic ----------
    cells = sorted(road); vehicles = ['car-hot', 'car-blue', 'car-amber', 'car-cream', 'bus', 'van', 'food-truck', 'bike']; taken = []
    for n in range(120):
        c = rnd.choice(cells)
        if c in river or lv(*c) or any(abs(c[0] - a) + abs(c[1] - b) < 5 for a, b in taken): continue
        ni = [(c[0] + 1, c[1]) in road or (c[0] - 1, c[1]) in road, (c[0], c[1] + 1) in road or (c[0], c[1] - 1) in road]
        if ni[0] == ni[1]: continue
        taken.append(c); suf = rnd.choice(['R', 'UL']) if ni[0] else rnd.choice(['L', 'UR'])
        v = rnd.choice(vehicles)
        if region(*c) in ('dk', 'aw') and rnd.random() < .6: v = 'bike-cph' + rnd.choice('abcd')
        objs.append(mk(v + '-' + suf, c[0], c[1]))

    # keep the approaches to every bridge clear of houses and props
    bc = [c for c in road if c in river]
    keep2 = []
    for m in objs:
        c = cellOf.get(id(m))
        if c and not m.get('k') and not m['id'].startswith(KEEP) and any(abs(c[0]-b[0]) <= 1 and abs(c[1]-b[1]) <= 1 for b in bc) and not m['id'].startswith(('bike-', 'car-', 'bus', 'taxi', 'van', 'truck', 'dk-tall-ship')):
            occ.discard(c); continue
        keep2.append(m)
    objs[:] = keep2

    # ---------- assemble ----------
    out = []
    for (i, j), id_ in plates.items():
        if (i, j) in road and (i, j) not in water and not lv(i, j): continue
        out.append(mk(id_, i, j))
    for (i, j) in road:
        hx = (i + 1, j) in road or (i - 1, j) in road; hy = (i, j + 1) in road or (i, j - 1) in road
        ax = 'c' if (hx and hy) else 'y' if hy else 'x'; L = lv(i, j)
        if (i, j) in river:
            out.append(mk('plate-water', i, j)); m = mk('bridge-deck-' + ('x' if ax != 'y' else 'y'), i, j, 0, 50); m['depth'] = (i + j) * 10 + 1; m['cell'] = [i, j]; out.append(m)
        elif L:
            m = mk('terrain-road-%d-%s' % (L, ax), i, j, 0, 50); m['depth'] = (i + j) * 10 + 4; out.append(m); LIFT[(i, j)] = round(lpx(L), 1)
        else:
            cph = region(i, j) in ('dk', 'aw', 'zd', 'rm', 'sk'); out.append(mk(('plate-cph-' if cph else 'plate-road-') + ('cross' if ax == 'c' else ('' if cph else 'bike-') + ax), i, j))
    for (i, j) in land:
        L = lv(i, j)
        if L and (i, j) not in road and (i, j) not in water:
            m = mk('terrain-hill-%d' % L, i, j, 0, 50); m['depth'] = (i + j) * 10 + 4; out.append(m)
    out += objs
    return dict(ps=out, zones=[dict(name='land', i=52, j=38, r=70)], tour=TOUR)
