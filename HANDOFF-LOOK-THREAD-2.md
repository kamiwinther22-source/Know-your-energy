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
