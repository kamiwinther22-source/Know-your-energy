# Results page look: handoff (read after HANDOFF.md and CLAUDE.md)

Everything below is the owner's own words, gathered from one long thread. The owner is out of patience with minimal, safe, plain work. Their rule: **they tell you what NOT to do, which leaves every other thing open.** Do not read their "no" as a fence around a small area. Do something wildly different, but meet every demand here.

## What is live on main right now
- First screen: green version (petrol-green ground, coloured solar system, rendered gold FREE!, engraved rings, new wording around the Unlock button).
- "Download my reading" removed from the results page. "Share the site" stays.
- Text below the charts is large (18 to 21px). The contact line ("Questions: ...@proton.me") stays SMALL (12px) on purpose: the owner does not want to talk to people, it exists only for refund problems.
- Everything else on the results page is unchanged. Its ground is whatever the global green rule gives it (my test harness showed black; the cause was never found).

## On branch ccr-7be50467-smz7fb, NOT live (push to main was blocked by a permission check)
- Pass logic: no pass = pass section shown; active pass = pass section removed until it runs out (uses localStorage `kye_passEmail` + `/check-pass`).
- Order below the charts: Print reading (own button, right under the charts), then the pass options (only without a pass), then New reading LAST. "Save" was renamed "Print" because readings save in the browser automatically.
- The owner has asked for this logic ("make it live"). It needs a push to main.

## What the owner wants below the charts (their words, condensed)
**Order and logic**
- A person without a pass must NOT see "New Reading" before the pass buttons. They cannot do a second reading anyway.
- A person with an active pass must not see any pass-buying section until it is time to buy again.
- Print and New Reading are not a pair. Print belongs with what they are looking at.
- The section after the charts is "not a smooth and obvious place to go". It needs a different layout and it must draw someone in.
- The three passes do not have to be in a straight line. A triangle is fine. No arch, and NO connecting outline or arc line ("how are they connected? That doesn't make sense").
- All three passes are the SAME size and weight. Never make 30 days larger ("why do I want them to pick that one?").

**The passes/buttons**
- They must look obviously touchable and pushable, 3D, coming off the page. "I have no idea how I'm supposed to go about paying."
- Prices must be ENGRAVED into a real material (carved metal), not text slapped on top. "Make it a material."
- No flat blue stickers, no colour blocks behind text, no "chunky" buttons, no soft/blurry edges, no cropping button images, no fake gradient chrome.
- The EXISTING buttons stay (owner: "the ones that exist will do"). Do NOT build a near-copy (same hexagon silver slab, engraved or not): if a new button is even slightly similar to the existing ones, stop. Only build something genuinely different, or leave them. The engraved-plate experiment was stopped for this reason.
- No colour on the buttons.

**Type**
- A huge headline is wanted. The section has to grab attention. No block/extruded lettering on the title (it looked like an elementary school textbook). Use hierarchy logic: offer first, headline, then details.
- No cursive for reading text. Body text must be large and crystal clear. No glow, outline or shadow on text.
- The owner dislikes the current font and the size. Wants a DIFFERENT font and bigger. They never said which. Show fonts on the real page.
- Text does not have to be white. White was never chosen.

**Look and colour**
- Fine jewellery quality as a QUALITY (polish, shine, contrast), not as pictures of jewellery. Not playing cards, not ornaments, not "office template / boardroom handout", not an index.
- NOT flat. "Pop off the screen, feel alive", fragile, glass-like in feeling (but not see-through; they were clear about that).
- The page must not be dark ("I hate how dark the page is") and must not be a blue page. Green is better than black but the ground is NOT chosen. Use the two palettes (blue cosmic dust, metals). Blue as an accent only, and as a real METAL (silver frame with a blue metal inlay was OK), never glowing blue text.
- Owner's meaning (clarified): do NOT put flat yellow on the page and call it gold, or flat orange and call it copper. Real, properly lit warm metals (gold, bronze, copper, brass, champagne, rose gold) are allowed; they must read as metal. No pink/pale rose gold that looks flat.
- Silver frames in "Look A" (Cyan Flow ground, silver frames) were the frames they liked best. Blue palette "last one" (Stellar Core) was the blue they liked best, as an accent.
- NO GREY means MORE colour, never less. A grey result is the signal to add hue and contrast (richer metals, coloured light, saturated accents). It is never a reason to go dark, muted or plain. Run `tools/test/grey_check.py` on every picture and show only passes.
- The three-card fans stay a plain card fan. Chart cards are one size. The Reading and Timeline cards are smaller and one size. The placement of fans, globe, Reading and Timeline cards is NOT to change. The look (colour and lighting) must be about 100 times better.
- Frames: not thick, not wiry, no sharp points, no flat corners, no black inner line, nothing "awkwardly fat". The inner window of the frame must stay a clean tall shape; the flow belongs on the outer edge. Not oval. Waves, one or two crossings at most.

## Quality gate (owner's standing rule)
- If a change would come out LOWER in quality than the live site, or lower than the version being worked on, do NOT show it and do not waste the owner's time. Instead work out what has to change to raise the quality, then act with specific, intentional, measured choices (sizes in px, exact colours, exact light positions, reasons). Random design with no purpose is not acceptable.

## Shadows: the exact meaning
- "No shadows" means ONLY this: never cast a SHADOW or dark band over words or over anything important (headlines, prices, labels, charts). Glow is a separate thing: the owner has not ruled on glow as a rule. Keep text crisp and clear, but do not treat glow as a shadow.
- It does NOT mean "no shadows at all". Shadow used to make something 3D (a button standing off the page, a card floating, a pearl with a cast shadow under it, depth between layers) is wanted. The page must not be flat.
- The old line "No shadows anywhere" (in `HANDOFF-LOOK-THREAD-2.md`, `HANDOFF-LOOK-THREAD.md` and `look-draft-green/README.md` on branch `ccr-8418c36a-7ewsbj`) is out of context as written and the owner wants it deleted from those notes. Also: "no boxes around words" and "huge headlines are a reaction against" do not apply; a huge headline is wanted.

## Sparkle and glow (owner's position)
- The site must be bold, high contrast, alive, and must pop off the screen. REAL sparkle is wanted: glints that come from real light on polished facets and edges (path-traced highlights, bright point/strip lights on cut metal and stones), never a drawn cartoon glint, CSS star, or a blur filter faking it.
- Whether something counts as "glow" does not matter. What matters is whether it is physically produced light (acceptable) or a cheap shortcut (not acceptable). Judge by the result and by the method.

## No haze, no fade, no blur (owner)
- Nothing may look faded, hazy, soft or blurry. Depth must come from CRISP means: sharp mirror reflections on a polished surface, tight hard contact shadows where objects touch it, strong light/dark contrast, clean overlap, small sharp real highlights. No atmospheric fog, no distance fade, no soft-focus layers, no lightening a flat colour (lighter green looked like construction paper), no stripes or beams over a flat colour (that read as busy and flat).
- Do not take one or two swatches from a palette card and fill the page with them. Use the whole range of both palettes as lit, shaded material.

## Saturation (owner, absolute)
- Desaturated is ALWAYS wrong. Every colour, fill, light and metal must be fully saturated and rich. Muted palette swatches (Silver Mist, Galactic, Chromo Frost, champagne, pale rose gold, pale pearl) must not be used as flat fills; use the rich version of the hue. Grey is the result of low saturation, so NO GREY is a saturation rule first.

## How the owner wants to work
- Show before live, ON THE REAL PAGE. Two or three truly different options, whole page, never a pile of renders ("9 renders is ridiculous"). One decision at a time.
- A specific change they state (wording, size) is live IMMEDIATELY. Look decisions are shown first.
- Never show anything below the quality of what already exists (the solar system and FREE! are the bar: path-traced, lit, real).
- Tell them which rules you are following whenever they ask. They overrule rules they feel are over-generalised. Do not widen a rule they stated about one thing.
- Stop asking how. Decide, then show.

## What was tried and failed (do not repeat)
- 2D borders, CSS gradients, thin tubes/wire/ropes, round tube ribbons, playing-card borders, flat colour grounds, glow text, cursive body text, extruded 3D block lettering for headline/prices (looked like a textbook), copper labels, coloured hexagon fills behind prices, arch lines, arc-shaped decorative outlines, "see-through glass" frames, gold frames (too yellow), boolean-cut engraving (EXACT solver returned a broken mesh).
- Crop/stretch of the existing button images (rejected as a shortcut).

## Technical notes
- Needed tools exist: Blender as `bpy` (`pip install bpy pillow numpy fonttools brotli` in a venv), Playwright, Node. Rendering is quick here (10 to 60s per picture).
- Studio recipe that looks like the solar system: near-black world with a banded sky ramp plus strip lights (see `scripts/jw.py`, `scripts/mould3.py`). Flat metal facing the camera renders dead white or black; give it curvature or banded reflections.
- Engraving: boolean cutting failed. The working idea is a finely divided grid with a Displace modifier driven by a mask image of the numerals (`scripts/engrave3.py`). Its first test came out as a flat white plate: the top light blows it out and the displacement was not visible. Needs lower exposure and a visible bevel, plus checking the displacement strength.
- A site rule outranks mine: `#resultsWrap .xpass ...` text rules in `extras.js` set `-webkit-text-fill-color:#fff !important`. Override both `color` and `-webkit-text-fill-color`.
- Test harness: `css/res8.cjs` (results page with sample chart data, mock `/check-pass` as no-pass, CSS and JS injection). Needs `$KYE_SCRATCH/chart.json` from `tools/test/make_sample_chart.mjs` (see `tools/README.md`).
- Sampled palette colours (cosmic dust): Deep Cosmos #020718, Nebula Blue #152f60, Stellar Core #1168a6, Cyan Flow #0289b5, Luminous Ether #3ba8c5, Silver Mist #91b4c7, Icy Halo #488bac, Pastel Aura #63a4b8, Chromo Frost #85aab5. Metals: use the metals card directly (silver, platinum, chrome, titanium, steel, metallic blue and green).
- Working files for all of the above: `results-look-draft/` (scripts, css, renders, both palette cards). Nothing in it is used by the site.

## Open
- Ground colour (light, not blue, not black, from the palettes).
- A different layout for the whole area under the charts that draws the eye.
- Pushable, engraved, same-size pass buttons.
- A different, larger font (owner has not named one).
- Pushing the pass-logic branch to main.
