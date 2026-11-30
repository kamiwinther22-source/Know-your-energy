# Look thread 2: handoff (read after HANDOFF.md and CLAUDE.md)
Nothing from this thread is live. The owner has not said "go". Open PR #268 on the branch was an accidental click: it is not merged, do not merge it.

## How the owner works (this cost the most credits)
- When they interrupt, STOP and read what they wrote before doing anything else. They watch every step.
- Do exactly what is said. Do not add, subtract or reinterpret. Do not decide what they "probably" mean.
- Think it through before showing anything. They judge whole pages, so show the whole page, one decision at a time.
- Never use shortcuts they call cheap: speckle texture, fake gradient "metal", invented light sources, CSS tricks. Real renders only.
- Short messages. No jargon ("render" means: a picture made in a 3D program). Do not explain how.
- Do not make the words quieter. The words are the only reason anyone would press the button.

## Hard rules
- NO GREY (see CLAUDE.md). Run tools/test/grey_check.py before showing any picture.
- COLOURS: only the two palette cards (look-draft-green/reference/). Backgrounds: only colours from the METALLIC card, NOT blue. Rejected backgrounds: sage green, melon/rose-copper, bright mustard gold, garnet, blush pink, any blue.
  FREE! colour: any metallic-card colour or blue-card colour (cyan, ice, metallic blue).
- Real card metal colours sampled: gold #d4b477, rose gold #b68871, champagne #bda88b, brass #b69760, copper #b17550, bronze #9f7449, antique gold #9a7237, metallic green #496c4e. They read grey or muddy as flat fills, so a background needs to be a rich version of the metal and still pass the grey check.
- No shadows anywhere, no dark glow behind text, no blue backgrounds, no hard-cut lines, no boxes around words.
- The solar system must ROTATE. Everything rendered in this thread is a still picture, so none of it rotates. Do not move its position on the page. How rotation should work is open: ask the owner or look at how the live page does it.
- FREE! size is NOT settled. It was stretched across the whole page, which the owner hated. The owner's actual complaint: do not cram the text into the middle of the screen. That is not a request to enlarge FREE!.
- The button: put the LIVE button back, shape exactly as live. I kept changing its shape into something worse and the owner hates that. The silver is open: it does not have to be silver, but it must not be dead grey next to the solar system. Do not rebuild the shape.
- The Individual / Relational toggle goes below the fold.
- Page must not be a mirror-symmetrical stack. It needs a clear order of attention and flow, but the words must stay prominent.

## Approved wording (do not change)
Before the button: "No Credit Card. Try before you buy" on ONE line (a period is fine), then "Your results will be saved in your browser" on ONE line.
After the button (use the width of the screen, not a narrow centred block):
"Your device unlock method will unlock / your free reading." and "This allows us to not save your / personal data".
The sentences must stay readable size (about 17-18px): do not shrink them to fit one line.

## What I learned about the page (use it)
- The site has its own script that zooms the first screen so the last line fits above the fold. It silently shrinks everything if the content gets taller. Measure the last line's bottom (it should be clearly visible, not jammed at the bottom, roughly 700-735 on a 770 screen).
- #hookStep is a flex column with fixed order: title, sys line, headline, hero image, FREE!, facts, button (hero-email-wrap), fine print.
- The live button's old plate is drawn by `.rb-wrap::before`, not only by the button.
- Flat engraved rings (the SVG) must blend out softly around the headline words and around "FIRST READING IS": use a soft mask, never a hard cut.

## What exists
- Branch `ccr-8418c36a-7ewsbj`. `look-draft-green/options/` holds the last round: renders (FREE! in gold, rose gold, platinum, metallic blue, cyan, ice, champagne are in the scratchpad, some in assets/), Blender scripts (render/free.py makes FREE! in any metal, needs `pip install bpy pillow numpy fonttools brotli`), per-option CSS/JS, screenshots.
- Screenshot script: `look-draft-green/render/first.cjs` (see README there).
- Best layout so far (wide text, live button, toggle pushed down): css/A.css + A.js in `look-draft-green/options/`.

## Open
- Background and FREE! colour combinations from the metallic card (owner has NOT settled gold). Show several whole pages, truly different from each other.
- Rotation of the solar system.
- Thin dark seams between the FREE! letters.
- The flat ring lines still cross the headline on some versions.
- The button's silver (shape stays live).

## Suggested first message in the new thread
"Read HANDOFF.md, HANDOFF-LOOK-THREAD-2.md and CLAUDE.md. Do exactly what I say. Show me whole-page options with backgrounds only from the metallic card (not blue, no sage, no melon). Use the live button. Words stay prominent."

---

# HOW THINGS WORK (learn this BEFORE changing anything; I lost hours to each of these)

## The page (first screen)
- `#hookStep` is a flex column. Order is set by CSS `order`: title (.r-h1), .r-sys, .r-fcr (headline), .hero-illustration (the solar-system image), .r-free (FREE!), .r-b22-1 (facts), .hero-email-wrap (button wrapper, order 7), .r-b22-2 (fine print, order 8). Forcing `display:block` breaks this order. Never do it.
- #hookStep's content box is only 350px wide and starts at x=31 on a 412 phone (parent .content has 20px padding). Children wider than 350 overflow to the right and the `margin:auto` does NOT centre them. If you want wider content, set #hookStep to `width:412px;margin-left:-10px` (measured: with the old CSS its natural left was 10, so -10 puts it at 0), then children centre normally.
- THE SITE SHRINKS THE FIRST SCREEN BY ITSELF. A script in index.html (search "phones only: scale the first screen down") measures `.r-b22-2` bottom and applies `zoom` to every child of #hookStep until the last line is above 100svh - 12. If your layout is taller than the screen, EVERYTHING shrinks (that is why text kept ending up smaller and spacing changed). Keep content height under the fold so zoom stays 1. Check: a child's `style.zoom` is empty when it is not shrinking. Do not disable it with `zoom:1 !important`: that changes the solar system's size and position.
- The big spacing rules in my CSS had `margin-top:0 !important` coming from a more specific selector (`#hookStep>*:not(.hero-illustration):not(.deco)` counts the :not() arguments). To override margins use `html.red #hookStep>.r-free:not(.q1):not(.q2){...}` (more classes = wins).
- The old silver plate behind the Unlock label is drawn by `.rb-wrap::before` (260x138, gradient + image), not only by the button. Hide that too if you replace the button.
- The flat ring lines are `.deco` (an SVG img). Soft fade near text: use `mask-image` with a radial-gradient (feathered ellipse around the headline) intersected (`mask-composite:intersect`) with a vertical gradient above "FIRST READING IS". Never a hard clip.
- How to measure instead of guessing: write a temporary copy of look-draft-green/render/first.cjs that prints getBoundingClientRect of the elements before the screenshot (this is how every layout bug was found). Delete the copy afterwards (it showed up as an "untracked file" once).
- `tools/test/grey_check.py` treats muted desaturated colours as grey. Real card metals like sage (#496c4e), champagne and rose gold as flat fills FAIL (up to 67%). The live page itself scores about 15-20%. A background that fails is a signal to use a richer, more saturated version of the same metal, not to argue.

## Lighting and metal (what worked, what failed and why)
- The solar system hero was rendered with `look-draft-green/render/jewel2.py` (Blender 5.3 as the `bpy` Python module, Cycles). Its lights are area lights in cm (1 unit = 1 cm, S=0.01): key_top (-18,-26,95) 70x45 power 300; strip_L (-62,-8,22) 14x85 260; strip_R (64,-14,18) 14x85 200; front_soft (6,-120,50) 90x55 40; rim_back (34,70,40) 22x22 560; spark1 (-30,-45,62) 7x7 180; spark2 (28,-38,48) 6x6 160; all multiplied by LM=0.04; world colour 0.03 grey at strength 0.05 (almost black). Camera: 1.2 m away, lens = 36*(D*100)/((2*PEARL_R)/(130/FW)) with PEARL_R=4.6, 15 degrees above, jewel tilted 12 degrees. The rings look bright with black reflections because they are CURVED tubes catching those strips against a near-black world.
- FLAT METAL FACING THE CAMERA RENDERS BLACK (it mirrors the dark space behind the camera). Flat faceted plates in that studio come out either black or dead flat grey. That is exactly why every button and "silver" attempt looked dead or cartoonish. A flat plate needs real curvature (a crowned or domed face, curved bevels) and a bright, structured environment to reflect, or it reads as flat.
- FREE! lettering recipe that worked (look-draft-green/options/render/free.py): Bodoni Moda SemiBold (the live font, fetched as TTF via the Google Fonts CSS with an old User-Agent), extrude 0.24, bevel 0.03, camera lens 100 about 10.5 m back at elevation about 14 degrees, `AgX - High Contrast`, roughness 0.07, bright white world strength 0.16 plus three front/top/side area lights, transparent background, then crop to the alpha box. Different metal = different base colour. `crop.py` trims it. About 1-2 min per colour at 2000px wide, so render in the background (foreground calls time out at 2 min and get stuck).
- Known flaw: thin dark seams between the letters (they touch). A tiny letter spacing or separate extrusion would fix it.
- The pearl button attempt used jewel2.py's pearl material (lines 92-143) verbatim. A flat pearl slab looks plain white; the sun only looks 3D because it is a sphere. The owner asked to see it but did not choose it.
- Things that were rejected as cheap: CSS gradient "chrome", speckle/sparkle texture on the button (that is how the live button image is made), emissive gradient cards used as fake reflections, recolouring a finished render with a gradient map.

## Process mistakes to avoid (all of these happened)
1. Blind retries (changing numbers and hoping). Measure first.
2. Showing a picture before looking at it carefully, or showing one that failed the grey check.
3. Reinterpreting words: "no hard cut" became a hard-edged fade box; "don't centre" became "left-align everything"; "spread out" became "make FREE! huge".
4. Asking nothing and building for many minutes while the owner watched something clearly wrong.
5. Quieting the facts to "improve hierarchy" when the owner said the words carry the weight.
