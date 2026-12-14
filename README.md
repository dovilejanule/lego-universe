# Dovile Janule’s LEGO City Universe

An interactive, animated isometric LEGO-brick world. ~930 hand-built brick pieces (downtown, campus,
harbour, old town, suburbs, sky fair) rendered on a canvas with no dependencies.

**The island**
- A ring road circles the island; the four main roads run out from downtown, cross the ring and end in roundabouts on the beach. Suburbs fill the outer land, the south-east keeps its harbour lagoon

**An endless LEGO world**
- The island floats on an infinite baseplate sea; pan and zoom as far as you like. Every direction is generated from bricks: lighthouses, palm islands, sailboats, whales, balloons, clouds, and flocks of brick-built seagulls with flapping wings
- Vehicles only drive where they can: they follow the road and rail plates and stop at obstacles; minifigs only walk on walkable ground

**Explore**
- Drag to pan · scroll / pinch to zoom · double-click to zoom in · arrow keys, `+` / `-`
- Click any piece to bounce it and read what it is; hover for a glow and a name
- District chips fly the camera around the island; **Tour** does it automatically
- **Day / Dusk / Night** (`1` `2` `3`): street lamps and the lighthouse glow after dark
- **Motion** (`Space`): cars, buses, trams, trains, walking minifigs, boats, swaying trees, drifting clouds,
  balloons, volcano smoke, fountain spray, birds. Respects `prefers-reduced-motion`
- The world is fully built while the loading screen runs, so it opens finished; **Rebuild** replays the brick-by-brick build-in · **Photo** saves a PNG of the current view

**Build mode** (`B`)
- Pick any of the 272 pieces, click the island to place it on the iso grid. Plates replace the plate underneath
- Right-click or **Eraser** removes, **Undo** (`Cmd/Ctrl+Z`), **Export** downloads your changes as JSON
- Changes persist in your browser (localStorage); **Reset** restores the original world

## Run locally
It loads JSON, so serve the folder over http:
```
python3 -m http.server 8800     # then open http://localhost:8800
```

## Publish on GitHub Pages
Push this folder to a repo, then Settings → Pages → Deploy from branch → `main` / root.

## Layout
```
index.html  style.css  app.js     the app
data/world.json                   the island layout (position, size, depth of each piece)
data/catalog.json                 all 272 pieces for the build palette
img/                              web-sized PNGs (2x display size, ~30 MB)
tools/prep.py                     regenerates data + img from the full asset library
```

## Living world
- **24-hour cycle** – dawn → morning → day → dusk → night runs automatically (≈2.5 min per day). Dawn/Day/Dusk/Night buttons (keys 1–4) jump the clock; **Auto** (T) resumes it. Windows, lamps and headlights glow as it gets dark.
- **Traffic** – vehicles follow a road graph: they keep to a lane, turn at junctions, U-turn at dead ends and queue behind each other. Nothing fades or vanishes.
- **Ocean islands** – seven designed islands (Lighthouse Rock, Palm Atoll, Volcano Isle, Windmill Farm, Harbour Works, Fun Fair Island, Garden Terrace) around the dense core island.

## Connections
- **Bridges** – four bike-laned bridges run from the core island's roundabouts to Lighthouse Rock, Palm Atoll, Volcano Isle and Windmill Farm; cars and cyclists cross them.
- **Ferries** – five sea lanes link the other islands; ferries dock at piers, wait, then sail back.
- **Bike lanes** – the ring road and arms have painted cycle lanes; cyclists ride in them.
- **Night lights** – each window is its own light that switches on and off through the evening; shops, houses and towers light up.

## CV City
The map is a planned career timeline: one avenue from Lithuania (2013 and earlier) to Remote (now), with bridges and ferries for each move.
- Edit the text on every card, the tour captions and the timeline labels in `tools/cv_city.py` (`CARDS`, `TOUR`).
- Edit the layout (districts, buildings, team plazas) in the same file, then run `python3 -I tools/prep.py`.
- Only facts from dovilejan.com/cv and from the planning notes are used; skills cards are drafts to review.
