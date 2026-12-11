# The very first dark-green draft (the owner's chosen baseline)

The owner said: "the only one that's ok is the green one... the original". Start from THIS, not from the later options.
`reference/owner-screenshot-of-the-draft.jpg` is what the owner is looking at. Nothing here is live.

## What this draft is
- Petrol-green background: radial `#0a4a47` -> `#053333` -> `#021b1d`.
- The real path-traced solar system, with a different metal on every ring (sapphire, copper, platinum diamond band, rose gold, cyan, silver). Pearl and diamonds are untouched. File: `assets/hero_colour.webp`.
  - Made with `render/jewel2.py` (a copy of `tools/render/jewel.py` that takes `RINGS=a,b,c,d,e,f`).
  - Command (about 5 min): `SEED=3 SATIN=0.003,0.003,0.003 ROUGH=0.2 RAKE=250 TOPL=100 LEAN=0.18 LM=0.04 WORLD=0.05 FSTOP=16 WL=1.1 VELW=0.03,0.03,0.03 RINGS=sapphire,copper,platinum,rose,cyan,silver python jewel2.py -- hero out.png 1410 140`
  - Needs `pip install bpy pillow numpy fonttools brotli` in a venv.
- A gold FREE!: the live `img/free3d.webp` colour-graded with a gold ramp. File: `assets/free_gold.png`.
- Engraved rings across the page: `assets/engraved-rings.svg`, a flat vector drawing with 8 rings and a tick scale.
- Headline in a "chrome" gradient and a black-faced plate for the button (both in `draft.css`).

## How to see it again (phone screenshot)
1. Make a scratch folder `S` with `m/` inside. Put `assets/*` into `S/m/` (the script serves `/__m/*` from `S/m`).
2. Run from the repo root: `S=<S> node render/first.cjs <outdir> draft <S>/draft.css common.js,deco.js,swap.js`
   - It writes `<outdir>/draft-412x770.png`, plus 375x629 and 320x568 versions.
   - It needs Playwright and the fonts, which it fetches through the proxy.
3. `tools/test/grey_check.py` fails even the live page (about 20%). Ignore that number.

## What is wrong with this draft (the owner has said so, or I can see it)
- **FREE! is "not right".** It is a chunky gold made by recolouring a finished render, and it is dark and cheap-looking. This is the main thing to fix.
- **The layout of this draft is fine.** The owner says it is NOT the thin centred stack; that problem appeared only in the later options. This draft's layout is option A: one shared 304px column, gem dividers removed, even gaps. Keep it exactly as the screenshot shows.
  - One caution: `common.js` rewrites the facts into two lines and drops the dashes without the owner's approval. Check the wording against the live page before using it.
- **The headline and button use CSS "chrome" gradients with a dark band through them.** The owner calls this faking metal. The button also still has a black face and a drop shadow, both of which the owner hates.
- **The engraved rings are flat lines with gradient strokes.**
  - The owner does not want them all gone, only the outer two (and the tick marks) removed.
  - They must not make a hard cut-off, and they should run off the right edge only.
  - Ideally they become real rendered metal.
- **A soft shadow is baked behind the solar system** (the render's shadow catcher). It shows on lighter backgrounds.

## What the owner wants next (their words, condensed)
- Keep this green look, and keep the pearl and diamonds exactly as they are.
- "I thought you would be able to look at the cards and recognise how to create the looks of those colours, and use sound judgement for which colours would be most powerful together, and try out different combos."
  - So: judge, don't ask. Pull colours from the two palettes in `reference/`.
  - Show several different combinations of background, ring colours and FREE!.
- The page base should NOT be blue. Blues are for accents only (a ring, FREE!, a detail).
- Brown is not welcome. The metallic card's brown is its wood backdrop, not a metal.
  - Only metals count from that card: gold, silver, bronze, copper, brass, chrome, platinum, titanium, steel, rose gold, champagne, metallic blue and metallic green.
  - Base colours that survive are green (metallic green, which is why this draft worked) and rose gold.
- FREE! should be bright, one colour, real rendered metal, with no dark patch and no shadow.
- No shadows anywhere, including on the button. Do not put colour on the button.
- Sharp and crisp. High-end jewellery store. Not cartoon, blurry, faded or streaky. Never grey.
- Backgrounds of different options must be completely different from each other.
- Full list and the story of what went wrong: `../HANDOFF-LOOK-THREAD.md`.
