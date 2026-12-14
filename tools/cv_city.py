"""CV City: a planned map where the avenue (j = 0, running along +i) is Dovile's career timeline, old -> new.
Edit the CARDS / TOUR text below (or the layout) and re-run `python3 -I tools/prep.py`.
Only facts published on dovilejan.com/cv plus what Dovile told us in the planning chat are used."""
import math, random

# land blocks along the avenue: (key, first cell, last cell). Gaps between them are water, crossed by a bridge or a ferry.
LANDS = {'lt': (0, 15), 'dk': (32, 57), 'zkm': (66, 89), 'zw': (98, 131), 'rm': (146, 185), 'sk': (194, 217)}
LINKS = [('lt', 'dk', 'ferry'), ('dk', 'zkm', 'bridge'), ('zkm', 'zw', 'bridge'), ('zw', 'rm', 'ferry'), ('rm', 'sk', 'bridge')]
HALF = 9   # half width (cells) of every district

CARDS = {
 # ---- before the career ----
 'lt_degree': dict(kick='Where it started', title='Marketing degree', years='Lithuania', lines=['Studied marketing at university in Lithuania.', 'The foundation for thinking about people, brands and what makes them choose.']),
 'lt_web': dict(kick='Self-taught', title='Teaching myself web design', years='Lithuania', lines=['While studying, I got curious about web design and learned it on my own.', 'It turned into a wish to learn more, which meant moving abroad.']),
 'ferry_dk': dict(kick='The big move', title='Lithuania to Denmark', years='', lines=['I wanted to learn more about design, so I moved to Denmark.', 'The longest journey on this map.']),
 'ferry_rm': dict(kick='A new chapter', title='Zendesk to Remote', years='2025', lines=['After ten years at Zendesk, I crossed over to Remote as a product design manager.']),
 'dk_uni': dict(kick='Education', title='University: concept development', years='Denmark', lines=['Studied concept development at university in Denmark.', 'I studied and worked at the same time, at AW Media.']),
 'dk_both': dict(kick='Study + work', title='Studying while working', years='2013 – 2015', lines=['University by day or night, the agency in between: two paths, one avenue.']),
 'aw_hq': dict(kick='Role · Head of design', title='AW Media', years='2013 – 2015 · Copenhagen', lines=['Managed the design department and the collaboration with clients.', 'Focused on online marketing strategies and campaigns.'], team='My first design team'),
 'aw_camp': dict(kick='Achievement', title='Campaigns', years='AW Media', lines=['Landing pages, banner campaigns and microsites for online marketing.']),
 'aw_sites': dict(kick='Achievement', title='Websites for internal products', years='AW Media', lines=['Designed and developed websites for the company’s own products.']),
 # ---- Zendesk, knowledge management ----
 'zd_pd': dict(kick='Role · Product designer · individual contributor', title='Zendesk', years='2015 – 2017 · Copenhagen', lines=['Product design on knowledge management.']),
 'zd_spd': dict(kick='Role · Senior product designer · individual contributor', title='Zendesk', years='2017 – 2020 · Copenhagen', lines=['Senior product design on knowledge management.']),
 'zd_lead': dict(kick='Role · Lead product designer · individual contributor', title='Zendesk', years='2020 – 2021 · Copenhagen', lines=['Set the knowledge management vision.', 'Redesigned the information architecture of Zendesk Guide.', 'Ran user research, unmoderated usability tests and discovery research.']),
 'zd_mgr': dict(kick='Role · Product design manager', title='Zendesk, Knowledge management', years='2021 – 2023 · Copenhagen', lines=['The step from individual contributor to manager: moved from lead designer into management and directly managed 3 product designers.', 'Coached designers and aligned product and engineering management with design-led roadmaps.'], team='3 designers'),
 'zd_ia': dict(kick='Achievement', title='Guide information architecture', years='2020 – 2021', lines=['Knowledge management vision and a redesigned information architecture for Zendesk Guide.']),
 'zd_blocks': dict(kick='Achievement', title='Modular content blocks', years='2020 – 2021', lines=['Introduced modular content blocks to the knowledge experience.']),
 'zd_research': dict(kick='Achievement', title='Research that shaped the work', years='2020 – 2021', lines=['Unmoderated usability tests and discovery research behind the knowledge roadmap.']),
 'zd_self': dict(kick='Achievement', title='Self-service and theming', years='2020 – 2021', lines=['Reworked the self-service and theming portal experience and UI.']),
 'zd_team_km': dict(kick='Leadership scale', title='A team of 3', years='2021 – 2023', lines=['Three product designers on knowledge management and self-service.']),
 # ---- Zendesk, workforce management ----
 'zd_wfm_mgr': dict(kick='Role · Product design manager', title='Zendesk, Workforce management', years='2023 – 2024 · Copenhagen', lines=['Built the product design team after the Tymeshift acquisition (now Zendesk WFM).', 'Hired and grew 5 product designers across Berlin, Lisbon and Kraków.', 'Brought a UX researcher and a content designer into the product and development team.', 'Set up user-centric design processes and argued for research and healthier planning cycles.'], team='5 designers + researcher + content designer'),
 'zd_wfm_sr': dict(kick='Role · Senior product design manager', title='Zendesk, WFM and Quality assurance', years='2024 – Apr 2025 · Copenhagen', lines=['Integrated Klaus (now Zendesk QA) into the WEM design organisation.', 'Managed 5 direct reports plus 3 designers from Klaus: 2 individual contributors and a design manager.', 'Worked with other design managers on JTBD practices and on unifying global navigation and visual aesthetics.'], team='5 + 3 · managing a manager'),
 'zd_tyme': dict(kick='Achievement', title='Tymeshift team build', years='2023 – 2024', lines=['A new design team in three cities, hired and grown after an acquisition.']),
 'zd_klaus': dict(kick='Achievement', title='Klaus / Zendesk QA integration', years='2024 – 2025', lines=['Brought an acquired quality-assurance product and its designers into the WEM design organisation.']),
 'zd_org': dict(kick='Achievement', title='Redesigning the design organisation', years='2024 – 2025', lines=['UX designers moved towards product designer roles, and UI designers were separated out for visual design.']),
 'zd_jtbd': dict(kick='Achievement', title='Jobs-to-be-done practice', years='2024 – 2025', lines=['Worked with other design managers on JTBD practices.']),
 'zd_change': dict(kick='Leadership', title='Change management', years='Zendesk', lines=['Led change through acquisitions and a reorganised design organisation.']),
 'zd_lang': dict(kick='Leadership', title='Design direction and design language', years='Zendesk', lines=['Led design direction and influenced product integration and the shared design language across products.', 'Worked on unifying global navigation and visual aesthetics.']),
 'zd_team_a': dict(kick='Leadership scale', title='A team of 5, plus research and content', years='2023 – 2024', lines=['Five product designers across Berlin, Lisbon and Kraków, with a UX researcher and a content designer.']),
 'zd_team_b': dict(kick='Leadership scale', title='Klaus team: 2 designers and a manager', years='2024 – 2025', lines=['Two individual contributors and a design manager joined from Klaus, on top of 5 direct reports.']),
 # ---- Remote ----
 'rm_hq': dict(kick='Role · Product design manager', title='Remote', years='May 2025 – now · Copenhagen', lines=['Leads and manages product designers across 7 business areas.', 'Also oversees the Design systems team.', 'Currently leading a platform redesign: navigation, dashboard, inbox and personalization.'], team='7 business areas + Design systems'),
 'rm_a1': dict(kick='Business area', title='Platform experience', years='Remote', lines=['Navigation, dashboard, inbox and personalization.']),
 'rm_a2': dict(kick='Business area', title='AI agents', years='Remote', lines=['A unified AI vision and framework, and a shared visual identity for AI.']),
 'rm_a3': dict(kick='Business area', title='Reporting & Analytics', years='Remote', lines=['Designers on this area are part of the team I lead.']),
 'rm_a4': dict(kick='Business area', title='Workflow engine (Automations)', years='Remote', lines=['Helped set the Automations vision.']),
 'rm_a5': dict(kick='Business area', title='Employee lifecycle', years='Remote', lines=['Designers on this area are part of the team I lead.']),
 'rm_a6': dict(kick='Business area', title='Identity & access management', years='Remote', lines=['Designers on this area are part of the team I lead.']),
 'rm_a7': dict(kick='Business area', title='Mobile experience', years='Remote', lines=['Designers on this area are part of the team I lead.']),
 'rm_ds': dict(kick='Team', title='Design systems', years='Remote', lines=['The Design systems team, overseen alongside the 7 business areas.']),
 'rm_ai': dict(kick='Achievement', title='Remote AI vision and framework', years='2025', lines=['Principles, widgets, user flows and a behaviour playbook for AI across the product.']),
 'rm_aiid': dict(kick='Achievement', title='A visual identity for AI', years='2025', lines=['Components, colours, voice and tone, shared across teams.']),
 'rm_auto': dict(kick='Achievement', title='Automations vision', years='2025', lines=['Helped set the vision for the workflow engine.']),
 'rm_plat': dict(kick='Achievement · in progress', title='Platform redesign', years='2025 – now', lines=['Navigation, dashboard, inbox and personalization.']),
 # ---- skills ----
 # ---- strategic design leadership: examples ----
 'sl_hq': dict(kick='Strategic design leadership', title='Leading direction and influence', years='Remote', lines=['Setting direction beyond my own team: framing the problem, aligning the people who have to say yes, and shaping how the work is scoped and shipped.', 'Three examples, three kinds of leadership: vision, delivery and care.']),
 'sl_ai': dict(kick='Example · Vision', title='A shared visual direction for Remote AI', years='Remote', lines=['<b>The challenge</b> AI needed one coherent visual language, and a clear position on how to design for it across the platform.', '<b>How I led</b> Led visual design cohesion and language. Worked with my team and key stakeholders to agree the design principles behind the overarching visual direction.', '<b>Influence</b> Aligned stakeholders on the principles first, then on positioning: how we design for AI with those principles in mind.']),
 'sl_auto': dict(kick='Example · Delivery', title='Automations: a canvas for power users', years='Remote', lines=['<b>The challenge</b> Power users needed a faster way to automate the platform, setting up logical expressions without friction.', '<b>How I led</b> Led the project end to end: aligned the direction with stakeholders and made sure the work was scoped in the right way.', '<b>Craft</b> Worked with my designers on the visual details of an interactive canvas.', '<b>Impact</b> The canvas was celebrated as a very innovative part of the platform.']),
 'sl_loa': dict(kick='Example · Care', title='Leave of absence in payroll', years='Remote', lines=['<b>The challenge</b> Leave of absence was a very manual process, at a moment when people are often going through something difficult.', '<b>How I led</b> Set the design direction and strategy for instrumenting and automating it, and made sure the experience is emotionally intelligent: acknowledging the situation, explaining what the law provides and what the company offers, and guiding each step.', '<b>Influence</b> Aligned the investment behind the direction and orchestrated the releases for the greatest impact.']),
 'sk_lead': dict(kick='Skill', title='Design influence', years='', lines=['Shaping product and design decisions beyond my own team, for example through product integration and a shared design language.']),
 'sk_change': dict(kick='Skill', title='Design direction', years='', lines=['Setting where the design is heading: the knowledge management vision, the AI vision and framework, the Automations vision.']),
 'sk_ai': dict(kick='Skill', title='Coaching and guidance of designers', years='', lines=['Coaching designers and guiding their growth, from teams of 3 to a multi-area organisation.']),
 'sk_research': dict(kick='Skill', title='Design direction alignment', years='', lines=['Keeping several teams and products moving in one direction, such as unified navigation and visual aesthetics.']),
 'sk_ds': dict(kick='Skill', title='Design thinking and stakeholder management', years='', lines=['Working with product, engineering and leadership, and aligning them with design-led roadmaps.']),
 'sk_coach': dict(kick='Skill', title='Bringing others along', years='', lines=['Taking people with me on the design vision and direction, through change, acquisitions and reorganisations.']),
 'sk_culture': dict(kick='Skill', title='Managing designers across cultures', years='', lines=['Leading designers in different countries and cultures, such as Berlin, Lisbon and Kraków, and a team that joined through an acquisition.']),
 'sk_auth': dict(kick='Skill', title='Authenticity', years='', lines=['Leading as myself, openly and honestly, so that people feel safe doing the same.']),
 'sk_eq': dict(kick='Skill', title='Emotional intelligence', years='', lines=['Reading people and the moment, especially through change.']),
}

# camera stops for the guided tour and the timeline strip: (card, i, j, zoom, nav label or None, caption)
TOUR = [
 ('lt_degree', 6, -2, .5, 'Lithuania', 'It starts in Lithuania: a marketing degree, and a self-taught web designer.'),
 ('ferry_dk', 23, 0, .42, 'The move', 'Curious to learn more, I crossed the sea to Denmark.'),
 ('dk_uni', 44, 0, .5, 'Denmark · 2013', 'University for concept development, and a first design-lead job at AW Media, at the same time.'),
 ('zd_pd', 72, 0, .5, 'Zendesk · 2015', 'Zendesk, knowledge management: three steps as an individual contributor (product designer, senior, lead), then the move into management.'),
 ('zd_team_km', 84, -1, .55, 'Manager · 2021', 'From lead designer to managing a team of three.'),
 ('zd_wfm_mgr', 112, 0, .46, 'Workforce mgmt · 2023', 'Workforce management: a new team of five across three cities, then Klaus joined: a manager managing a manager.'),
 ('zd_lang', 121, 0, .5, 'Change & design language', 'Change management, design direction and a shared design language across products.'),
 ('ferry_rm', 139, 0, .42, 'The move', 'A new chapter: crossing to Remote.'),
 ('rm_hq', 166, 0, .42, 'Remote · 2025', 'Remote: seven business areas, the design systems team, and the AI vision.'),
 ('sk_lead', 205, 0, .5, 'Skills', 'What I carry forward.'),
]


def build(mk, DX, DY, LIFT):
    rnd = random.Random(7)
    plates, objs, road, extra = {}, [], {}, []
    zones = []

    def obj(id_, i, j, dx=0, dy=0, k=None, t=None, **kw):
        m = mk(id_, i, j, dx, dy)
        if k: m['k'] = k
        if t: m['t'] = t
        elif k and k in CARDS: m['t'] = CARDS[k]['title'] + (' · ' + CARDS[k]['years'] if CARDS[k]['years'] else '')
        m.update(kw); objs.append(m); occ.add((i, j)); return m
    occ = set()
    DIRSUF = {(1, 0): 'R', (-1, 0): 'UL', (0, 1): 'L', (0, -1): 'UR'}

    # ---------- land ----------
    land = set()
    for key, (a, b) in LANDS.items():
        if key == 'lt':
            ph = 1.3
            for i in range(a, b + 1):
                for j in range(-10, 11):
                    di, dj = (i - 7) / 8.7, j / 8.6; d = math.hypot(di, dj); ang = math.atan2(dj, di)
                    lim = 1 + .12 * math.sin(3 * ang + ph) + .07 * math.sin(5 * ang + 2 * ph)
                    if d > lim: continue
                    land.add((i, j)); t = d / lim
                    plates[(i, j)] = 'plate-sand' if t > .84 else 'plate-boardwalk' if (t > .8 and (i + j) % 3 == 0) else 'plate-garden' if (i * 7 + j * 3) % 11 == 0 else 'plate-plaza' if abs(j) <= 1 and 2 <= i <= 14 else 'plate-grass'
            for i in range(a + 2, b + 1):
                if (i, 0) in land: road[(i, 0)] = 'plate-road-bike-x'
            road[(a + 2, 0)] = 'plate-roundabout'
            zones.append(dict(name=key, i=(a + b) / 2, j=0, r=(b - a) / 2 + 6)); continue
        for i in range(a, b + 1):
            for j in range(-HALF, HALF + 1):
                if (i in (a, b) and abs(j) >= HALF - 1) or (abs(j) == HALF and (i <= a + 1 or i >= b - 1)): continue
                land.add((i, j)); edge = i in (a, b) or abs(j) == HALF
                if edge: plates[(i, j)] = 'plate-sand'
                elif i in (a + 1, b - 1) and abs(j) >= HALF - 1: plates[(i, j)] = 'plate-sand'
                elif abs(j) <= 3: plates[(i, j)] = 'plate-plaza'
                elif abs(j) == 4: plates[(i, j)] = rnd.choice(['plate-garden', 'plate-park', 'plate-grass'])
                else: plates[(i, j)] = rnd.choice(['plate-grass'] * 4 + ['plate-garden', 'plate-park'])
        # road: avenue, loop, roundabouts
        for i in range(a, b + 1): road[(i, 0)] = 'plate-road-bike-x'
        for s in (-5, 5):
            for i in range(a + 3, b - 2): road[(i, s)] = 'plate-road-bike-x'
        for i in (a + 2, b - 2):
            for j in range(-4, 5): road[(i, j)] = 'plate-road-cross' if j == 0 else 'plate-road-bike-y'
            for s in (-5, 5): road[(i, s)] = 'plate-roundabout'
        zones.append(dict(name=key, i=(a + b) / 2, j=0, r=(b - a) / 2 + 6))

    # ---------- bridges and ferries ----------
    arches, deckinfo = [], {}
    def lamp(i, j, side, h): extra.append(mk('street-lamp', i, j, side * .4 * DX, side * .4 * DY - h))
    for ka, kb, kind in LINKS:
        a0, a1 = LANDS[ka][1], LANDS[kb][0]
        if kind == 'bridge':
            seg = [(i, 0) for i in range(a0 + 1, a1)]; m_ = len(seg); A = 70 if m_ >= 8 else 40
            for n_, (i, j) in enumerate(seg):
                t = (n_ + 1) / (m_ + 1); h = A * math.sin(math.pi * t); dax = A * math.pi / (m_ + 1) * math.cos(math.pi * t)
                deckinfo[(i, j)] = ('x', h, -dax / DX); LIFT[(i, j)] = round(h, 1); road[(i, j)] = 'DECK'
                if n_ % 4 == 2: lamp(i, j, 1 if (n_ // 4) % 2 else -1, h)
                if n_ in (0, m_ - 1): arches.append((i, j, 'x', h))
                if h > 14 and n_ % 3 == 1: extra.append(('PIER', i, j, h))
            for n_, (i, j) in enumerate(seg[::max(1, m_ // 2)][:2]):
                extra.append(mk(['car-hot', 'car-blue', 'car-amber'][n_ % 3] + '-' + DIRSUF[(1, 0) if n_ % 2 == 0 else (-1, 0)], i, j))
            extra.append(mk('bike-R', *seg[m_ // 2]))
            for n_, (i, j) in enumerate([(seg[2][0], 3), (seg[-3][0], -3), (seg[m_ // 2][0], -4)]):
                if n_ < 2: extra.append(mk(['sailboat-hot', 'sailboat-amber'][n_], i, j))
        else:
            sa, sb = a0, a1
            for t_, so in ((sa, 1), (sb, -1)):
                extra.append(('PLATE', 'pier-dock', t_ + so, 0))
                for o, kd in ((1, 'term'), (-1, 'car'), (-1, 'car2')):
                    c_ = (t_, o) if kd != 'car2' else (t_ - so, o)
                    suf = DIRSUF[(so, 0)]
                    extra.append(('PLATE', 'ferry-terminal', *c_) if kd == 'term' else ('PARK', 'car-hot' if kd == 'car' else 'car-cream', suf, *c_))
                    occ.add(c_)
            ea, eb = sa + 3, sb - 3
            fk = 'ferry_dk' if ka == 'lt' else 'ferry_rm'
            for ph in (0, .5):
                f = mk('ferry-boat-x', ea, 0); f['rt'] = [ea, 0, eb, 0, ph]; f['k'] = fk; f['t'] = CARDS[fk]['title']; extra.append(f)
                for off, cid in ((-.3, 'car-amber'), (.3, 'car-blue')):
                    r = mk(cid + '-R', ea, 0); r['rt'] = [ea, 0, eb, 0, ph]; r['rd'] = off; extra.append(r)
            for s in (-3, 3):
                extra.append(mk(rnd.choice(['sailboat-hot', 'sailboat-amber']), (sa + sb) // 2 + s * 2, 4 * (1 if s > 0 else -1)))

    # ---------- content ----------
    Lt, Dk, Zk, Zw, Rm, Sk = [LANDS[k][0] for k in ('lt', 'dk', 'zkm', 'zw', 'rm', 'sk')]
    def sign(name, i, j=-7): obj('sign-' + name, i, j)
    obj('welcome-arch-R', 3, 0, t='Welcome to Dovile Janule’s career city')
    # Lithuania: its own Baltic island (organic coast, pines, timber cottages, storks, amber)
    obj('sign-lithuania', 6, 6)
    obj('lt-brick-hall', 5, -3, k='lt_degree', t='Marketing degree · Lithuania'); obj('lt-workshop', 10, -3, k='lt_web', t='Teaching myself web design · Lithuania')
    for (i, j) in [(3, 3), (7, 3), (12, 3), (3, -5), (8, -6), (12, -5)]: obj('lt-cottage', i, j)
    obj('lt-stork-nest', 8, -2); obj('lt-stork-nest', 13, 2); obj('lt-well', 9, 3); obj('lt-amber-stall', 14, -4)
    obj('fig-intern-R', 8, -4, k='lt_web'); obj('flag-pole', 4, 2); obj('bench', 10, 1); obj('street-lamp', 6, 1); obj('street-lamp', 12, -1)
    for (i, j) in [(1, 3), (2, -3), (2, 5), (4, 6), (5, 7), (9, 6), (10, 5), (13, 6), (14, 4), (1, -2), (3, -7), (6, -7), (10, -6), (11, -7), (13, -6), (14, -1), (7, 7)]:
        if (i, j) in land and (i, j) not in occ: obj('tree-pine', i, j, rnd.randint(-14, 14), rnd.randint(-5, 5))
    for (i, j) in [(0, 0), (14, 6), (15, -3), (1, 6), (9, 8), (4, -8)]:
        if (i, j) in land and plates.get((i, j)) == 'plate-sand' and (i, j) not in occ: obj('rock-cluster', i, j)

    # Denmark: university + AW Media
    sign('denmark', 37); sign('awmedia', 51)
    obj('bld-campus-magenta', 40, -3, k='dk_uni'); obj('bld-sawtooth-magenta', 49, -3, k='aw_hq')
    obj('fig-intern-L', 43, 3, k='dk_both'); obj('fig-intern-R', 44, 2, k='dk_both'); obj('icon-sync', 46, 3, k='dk_both')
    obj('fig-manager-L', 50, -1, k='aw_hq'); obj('billboard', 52, 3, k='aw_camp'); obj('device-laptop', 53, -3, k='aw_sites')
    # Zendesk knowledge management: the promotion staircase
    sign('zendesk', 71)
    for n, (b, k) in enumerate([('bld-slab-azure', 'zd_pd'), ('bld-stepped-azure', 'zd_spd'), ('bld-twin-azure', 'zd_lead'), ('bld-hq-azure', 'zd_mgr')]): obj(b, 70 + 3 * n, -3, k=k)
    for n, (b, k) in enumerate([('signpost', 'zd_ia'), ('giant-brick-stack', 'zd_blocks'), ('workshop-whiteboard', 'zd_research'), ('store-front', 'zd_self')]): obj(b, 70 + 3 * n, 3, k=k)
    obj('fig-manager-R', 82, -2, k='zd_team_km'); obj('fountain', 83, 3)
    for c in [(84, -3), (84, -1), (85, -2)]: obj('fig-designer-' + rnd.choice('LR'), *c, k='zd_team_km')
    # Zendesk workforce management
    sign('zendesk', 103)
    obj('bld-campus-azure', 104, -3, k='zd_wfm_mgr'); obj('bld-hq-sunset', 108, -3, k='zd_wfm_sr'); obj('workshop-whiteboard', 112, -3, k='zd_jtbd'); obj('bld-slab-sunset', 116, -3, k='zd_org')
    obj('bld-greenhouse-azure', 104, 3, k='zd_tyme'); obj('bld-cantilever-azure', 108, 3, k='zd_klaus'); obj('balance-scale', 112, 3, k='zd_change'); obj('lighthouse', 116, 3, k='zd_lang')
    obj('fig-manager-R', 121, -3, k='zd_team_a')
    for c in [(122, -4), (122, -3), (122, -2), (123, -4), (123, -3)]: obj('fig-designer-' + rnd.choice('LR'), *c, k='zd_team_a')
    obj('fig-researcher-R', 124, -3, k='zd_team_a'); obj('fig-presenter-R', 124, -2, k='zd_team_a')
    obj('fig-manager-L', 121, 3, k='zd_team_b'); obj('fig-designer-L', 122, 2, k='zd_team_b'); obj('fig-designer-L', 122, 4, k='zd_team_b')
    obj('fountain', 126, 3); obj('icon-compass', 126, -3, k='zd_lang')
    # Remote
    sign('remote', 151)
    obj('bld-hq-azure', 152, -3, k='rm_hq'); obj('fig-manager-R', 154, -2, k='rm_hq'); obj('bld-greenhouse-sunset', 156, -3, k='rm_ds')
    areas = ['bld-slab-azure', 'bld-round-magenta', 'bld-stepped-sunset', 'bld-sawtooth-azure', 'bld-twin-sunset', 'bld-cantilever-magenta', 'bld-pagoda-azure']
    for n, b in enumerate(areas):
        obj(b, 152 + 4 * n, 3, k='rm_a%d' % (n + 1)); obj('fig-designer-' + 'LR'[n % 2], 152 + 4 * n, 2, k='rm_a%d' % (n + 1))
    for n, (b, k) in enumerate([('portal-gate', 'rm_ai'), ('robot-buddy', 'rm_aiid'), ('icon-sync', 'rm_auto'), ('screen-web-home', 'rm_plat')]): obj(b, 160 + 4 * n, -3, k=k)
    obj('fountain', 178, -3); obj('fountain', 180, 3)
    # Skills
    sign('skills', 199)
    SK = [('bld-round-azure', 'sk_lead'), ('bld-stepped-magenta', 'sk_change'), ('bld-hq-azure', 'sk_ai'), ('bld-twin-sunset', 'sk_research'), ('bld-slab-azure', 'sk_ds'),
          ('bld-campus-magenta', 'sk_coach'), ('bld-greenhouse-azure', 'sk_culture'), ('bld-cantilever-sunset', 'sk_auth'), ('bld-pagoda-magenta', 'sk_eq')]
    for n, (b, k) in enumerate(SK): obj(b, 199 + 3 * (n // 2), -3 if n % 2 == 0 else 3, k=k)

    # ---------- decoration ----------
    for (i, j), id_ in list(plates.items()):
        if (i, j) in occ or (i, j) in road or i <= 15: continue
        r = rnd.random()
        if id_ == 'plate-sand':
            if r < .12: objs.append(mk('tree-palm', i, j, rnd.randint(-18, 18))); occ.add((i, j))
            elif r < .2: objs.append(mk('beach-umbrella', i, j)); occ.add((i, j))
        elif id_ in ('plate-grass', 'plate-garden', 'plate-park') and abs(j) >= 4 and abs(j) != 5:
            if r < .55: objs.append(mk(rnd.choice(['tree-green', 'tree-green', 'tree-blossom', 'tree-amber', 'tree-hot', 'tree-tall', 'bush-round', 'house-azure', 'house-sunset', 'house-magenta']) if r < .08 else rnd.choice(['tree-green', 'tree-blossom', 'tree-amber', 'tree-hot', 'tree-tall', 'bush-round', 'flowerbed']), i, j, rnd.randint(-20, 20), rnd.randint(-6, 6))); occ.add((i, j))
        elif id_ == 'plate-plaza':
            if abs(j) == 1 and i % 4 == 1: objs.append(mk('street-lamp', i, j)); occ.add((i, j))
            elif abs(j) == 4 and r < .6: objs.append(mk(rnd.choice(['tree-hot', 'tree-blossom', 'tree-green', 'bush-round', 'flowerbed', 'bush-hedge']), i, j, rnd.randint(-16, 16), rnd.randint(-5, 5))); occ.add((i, j))
            elif abs(j) in (2, 3) and r < .16: objs.append(mk(rnd.choice(['bench', 'flowerbed', 'bush-round', 'cafe-umbrella', 'tree-blossom']), i, j)); occ.add((i, j))

    # ---------- traffic on the loops ----------
    extra += [mk('car-amber-R', 5, 0), mk('car-hot-UL', 12, 0), mk('bike-R', 8, 0)]
    for key, (a, b) in LANDS.items():
        if key == 'lt': continue
        i1, i2 = a + 2, b - 2; mid = (a + b) // 2
        spec = [('car-blue-R', a + 6, -5), ('car-amber-UL', b - 6, 5), ('bus-R', mid, -5), ('car-hot-UL', mid + 2, 5), ('car-cream-L', i1, -2), ('van-UR', i2, 2), ('bike-R', a + 8, 0), ('car-hot-R', b - 4, 0)]
        for id_, i, j in spec:
            if (i, j) in road or True: extra.append(mk(id_, i, j))

    # ---------- assemble ----------
    out = []
    for (i, j), id_ in plates.items():
        if (i, j) in road: continue
        out.append(mk(id_, i, j))
    for (i, j), id_ in road.items():
        if id_ == 'DECK':
            ax, h, sl = deckinfo[(i, j)]
            m = mk('bridge-deck-' + ax, i, j, 0, 50 - h); m['depth'] = (i + j) * 10 + 1; m['cell'] = [i, j]
            if abs(sl) > 1e-5: m['sl'] = round(sl, 5)
            out.append(m)
        else: out.append(mk(id_, i, j))
    for (i, j, ax, h) in arches:
        m = mk('bridge-arch-' + ax, i, j, 0, 50 - h); m['depth'] = (i + j) * 10 + 8; out.append(m)
    for e in extra:
        if isinstance(e, tuple):
            if e[0] == 'PIER':
                _, i, j, h = e; m = mk('bridge-pier', i, j); H = h + 44; m['h'] = H; m['cy'] = (i + j) * DY - H / 2 + 14; m['depth'] = (i + j) * 10 + .5; out.append(m)
            elif e[0] == 'PLATE': out.append(mk(e[1], e[2], e[3]))
            elif e[0] == 'PARK': m = mk(e[1] + '-' + e[2], e[3], e[4]); m['park'] = 1; out.append(m)
        else: out.append(e)
    out += objs
    return dict(ps=out, zones=zones)
