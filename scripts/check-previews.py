#!/usr/bin/env python3
"""Render every components/*/preview.html and check what a reader would see. Fails (exit 1) on a defect.

Run from the project folder:  uv run python scripts/check-previews.py [--browser webkit] [--fallbacks] [--out DIR] [--only Button,...]
Needs: playwright and pillow (pyproject.toml; uv run installs them), and the engine for
Playwright (uv run python -m playwright install chromium; a cloud session already has it).

--browser picks the engine, Playwright's own build of each: chromium (the default), webkit (as
Safari and every iOS browser) or firefox (D40). The run prints the engine and its version, and
fails if the page's user agent is another engine's. Not every check runs in every engine; the run
names what it left out and why (ENGINE_GAPS, and forced colours where an engine only pretends).

--fallbacks draws the two fallbacks in the browser target that no engine Playwright 1.64 drives
draws (D60): the View… menu without position-area (Firefox ESR 140 skips bundle.css's @supports
block, so the menu opens unanchored, mid-screen, as a popover does), and labels without the font's
metric overrides (released Safari reads none of ascent-override, descent-override and
line-gap-override: MDN lists all three as Technology Preview only, so taking out one alone would
draw what no browser draws). The pages load copies of tokens.css and bundle.css with that block
and those three descriptors taken out, as such a browser reads them, and every check runs on
them: the menu as the fallback's rules say (it opens on the screen with its items, and a pick
closes it), and labels and marks within CENTRE_TOL. Labels are measured in WebKit only, the engine
of the one browser that draws them so (FALLBACK_LABELS); CI runs the pass there. The run fails if
there is nothing to take out, if a page still anchors the menu or loads a face with an override,
or if no menu opened unanchored. It is the engine's own handling of the font's metrics, not
Safari's: the nearest a run here gets to it.

Each preview is loaded with tokens.css then components/bundle.css, in every theme, on a phone
(375 px wide, touch) and a desktop (960 px), each in a fresh page, and screenshot into DIR
(default build/previews) after it is checked. Chromium switches the touch emulation off for any
capture beyond the window (Playwright's full-page screenshot, and CDP's captureBeyondViewport),
so the window is grown to the page's height and that is captured (vh units grow with it). The
run fails if the emulation is not what the device says, before the checks, after them, or when
the screenshot is drawn.
Checks, per page:
1. fonts:    every glyph is drawn from the bundled font, as Chromium reports it; a fallback
             means a missing glyph or an element that sets its own family (e.g. <code>).
             Chromium only: it reads through CDP.
2. overflow: on the phone, the page does not scroll sideways and no box cuts off content it
             hides (overflow:hidden; an ellipsis, and text for assistive tech only, clipped to
             nothing as .ws-sr is, are cut on purpose); on both devices, no box's content sticks out sideways
             beyond it or scrolls sideways inside it (a popover is overflow:auto by default).
             FIXED_SIZE previews are fixed-size art and skipped on the phone.
3. choice:   the chosen Choice is action-tint with an action ring and its radio shows an action
             dot; the others are surface-raised with a hollow radio (D26). Selected states are
             tint and ring: only a primary button is filled with action. A Sides button draws
             its box pressed or not, the same size, so pressing never moves the layout, and the
             box is the radio's size.
   marks:    the tick in a pressed Sides box sits within CENTRE_TOL of the box's centre, both
             ways, measured on its pixels, as a label does: drawn in its own cell, or with its
             own gap, it misses the box.
4. centring: the capitals of each control's label sit within CENTRE_TOL of the box's centre,
             measured on the pixels of a capital H drawn in place of the label. Each control
             is scrolled into view first (a toolbar or sidebar may scroll), and fails if
             something else is drawn over it.
   icons:    a control's icon sits on its label's capitals: the ink centre of its glyph within
             ICON_TOL of the H's, on the same pixels (D88). The font centres its icons 88.5
             units under the capitals, and tokens.css raises them by that (--icon-rise).
5. height:   buttons (a Stepper's too), inputs, Sides toggles, rail buttons and one-line Choice
             faces are exactly control-h tall (D68); PieceMap cells, Disclosure summaries, tiles
             and a Choice face that wraps a long label on a narrow screen are at least that tall.
             On a touch screen control-h is at least TAP_MIN (44px, WCAG 2.5.5), whatever the tap
             token says.
6. names:    no accessible name carries an icon glyph (Private Use Area): icons are hidden. The
             names are Chromium's own accessibility tree, and in WebKit and Firefox Playwright's
             reading of the page, as Playwright 1.64 reads no other engine's tree. No part
             of a button's label but an icon is display:none, visibility:hidden or aria-hidden, so
             its name is whole: a phone's short label hides the rest from view only (D39).
7. stage:    everything drawn in a stage view lies inside it, on both devices: the part
             always fits the stage (DESIGN.md, D15). A large canvas put into each stage view,
             as a tool puts its 3D view, fills it exactly and leaves its size alone (a canvas
             that sizes its stage feeds every resize back into itself); an empty stage
             message takes no room, and a message with text sits on surface-raised, not on
             the model. The view works without a pointer (D30): its drawing takes focus, with a
             ring inside the view, and is an image named and described by the plan line;
             Reset view, Zoom in, Zoom out and a view choice sit in it, none over another, and
             a drag between them still reaches the drawing. On a phone or a short screen only
             Reset view and View… show, and View… opens the rest in a menu (D36) below the
             view, in its column and on the screen, covering none of it (D42). An engine without
             position-area cannot anchor it: there it opens on the screen with its items (D40),
             as --fallbacks draws it (D60).
8. scheme:   the page's color-scheme is its theme, so the browser's own controls (scroll
             bars, number spinners, lists) follow it.
9. hints:    a status bar shows the touch hint on a touch screen and the mouse hint
             otherwise, never both.
10. notice:  the error and warning Notices take their border and headline colour from
             their token, and an empty Notice takes no room.
    Empty live regions (a Notice, the stage message) take no room but stay in the page and
    the accessibility tree (not display:none), so a screen reader announces them when they fill.
15. live:    errors (.ws-error), the plan line, and every empty Notice or stage message are
             aria-live regions; an invalid field (aria-invalid) is described by an element
             that says what is wrong (aria-describedby), so its error is read with it (Field).
11. plan:    on every screen the plan bar is one row: the sentence, at most two lines, beside
             the primary button, pinned under the view on a phone (D25) and beside the sidebar
             too (D75, D79). The sentence is at least plan-line-min wide: as the bar is one
             row, the primary button shows a short label (D39). Its first sentence shows whole,
             its last word on the two lines and clear of the clamp's ellipsis: the clamp cuts
             the end, so what must be read goes first (A86).
17. data:    the plan line, inputs, the status bar and code show text as typed: ligatures off
             (calt 0), so "1280x420mm" never becomes "1280×420mm" (D29).
18. rail:    a step button says its step's name beside its number ("2 Window"), so the name
             is seen and announced (D31).
16. view:    the 3D view gets at least 40 % of the screen's height (D25), and a control in the
             sidebar, once focused and scrolled into view as Tab brings it, going down the form
             and back up, is on screen and not
             covered by the pinned stage (WCAG 2.4.11). LAYOUT_DEVICES add a short phone, six
             landscape phones (667 x 375 and 740 x 360 side by side from 40rem, D98, and 568 x 320,
             narrower than breakpoint-side-min, which stacks, D41), a short desktop window (a
             mouse's longer hint), a landscape window taller than breakpoint-short, three zoomed
             screens (1280 x 1024 at 400 %, 1280 x 720 at 200 % and 400 %), the narrowest wide
             screen (the breakpoint),
             the narrowest with the header's actions in its row (breakpoint-header), and the
             least screen side by side, breakpoint-side-min wide and H tall (build-tokens.py
             derives H, D75), on a touch screen, the worst, with one a pixel shorter and one a
             pixel narrower, which stack, for the previews with a workbench or a header.
             scripts/sweep-side-by-side.py measures every short screen between them.
12. primary: at most one primary button in view (Button).
13. units:   a field whose label ends in a unit in brackets, "Width (mm)", asks for a numeric
             keyboard: inputmode decimal or numeric, or type number (Field).
14. markup:  read from the files, not rendered: every component folder has a preview.html and a
             README.md; a preview's inline styles set only the card's own size (STYLE_OK), never
             spacing, colour, font or display, so a preview shows the stylesheet, not an
             override of it; a <style> block only in the covers and the Icons catalogue. An
             ellipsis is the one character "…", never three full stops, in a preview or in
             what a doc tells a tool to write (outside its code blocks of script) (D89).
19. selectors: read from this file: every class it looks for is one a preview uses, so a
             misspelt selector, which would check nothing, fails.
20. states:  focused, every control shows an action ring at least RING_MIN (2px, WCAG 2.4.13)
             wide that no box clips; hovered (CDP forces :hover, so in Chromium only), an enabled one changes and a
             disabled one does not; selected (pressed, chosen or current), it is tinted and
             ringed, with an action border and a bold label (D26); a PieceMap cell, whose bold
             says it has its own fill, has a mark instead, and only when selected (D47); nothing
             else is tinted; disabled, it is faded;
             an invalid field is outlined in error, and an error message is in error.
21. header:  from breakpoint-header up the header's actions are all on show in its row and More…
             is not; narrower, More… opens them in a menu under the header, on the screen (D28),
             its items lined up, their icons in one column (A86).
             From breakpoint-wide up, the tool's name is whole, never cut to an ellipsis (D49).
             The version tag: below breakpoint-header none is in the row, where it cut the name,
             and the open More… menu shows exactly one; from it, exactly one shows, beside the
             name, so a screen reader hears one version (D51).
22. pinned:  scrolled down on a phone, the 3D view is pinned to the top and the plan bar under it
             (D25); stacked on a short or a landscape screen, both move with the page (D41).
23. aria:    every tile, PieceMap cell and Sides toggle has aria-pressed; every Choice is a named
             radiogroup of radios; Sides is a named group; the step rail is named and has a
             current step; every popovertarget names a popover; the theme toggle has aria-pressed.
24. text:    every run of text, as drawn and with each control hovered, has 4.5:1 against the
             background behind it, its own and its ancestors' composed (3:1 when large): what is
             drawn, not the token pairs check-contrast.py lists. Text in a faded (disabled)
             control, text for assistive tech only, SVG text and icons are left out.
25. coverage: read from the files: every class bundle.css styles is shown by a preview and named
             in a doc (README.md, DESIGN.md, a component README), and every class a doc names is
             one the system has; so a deleted component, a dropped variant or a README left
             naming a removed class fails, which no total would show.
26. forced:  in forced colours (once per preview, on a desktop, where the engine draws them:
             not WebKit), a chosen Choice and an unchosen
             one, a pressed toggle and one not pressed, and the current, a done and a later step
             each look different, by what is drawn; a Choice's radio, a Sides box and tick and a
             PieceMap cell's mark differ on their own (--device forced runs this alone).
27. dialog:  each dialog, opened as a modal as a tool opens it, keeps space-4 from the screen's
             edges and has the scrim behind it, not the browser's own backdrop.
28. rhythm:  the first item under a fieldset's legend sits space-3 below it, and a note space-1
             under the group it explains, as tokens.json's usage says.
29. close:   wherever View… shows, the lines the Workbench README gives a tool's script, run on
             the page, close the open menu when a view is picked, so the new view shows (D42); and
             wherever More… shows, the lines the Header README gives, run likewise, close it when
             any action in it is picked, each in turn, so what it does shows at once (D87).
30. layout:  on each screen the workbench puts the sidebar beside the stage or under it as the
             screen's entry in DEVICES or LAYOUT_DEVICES says, which every screen has: so a breakpoint that moves a screen
             fails even where the view keeps 40 %, phones held sideways from 640 x 360 go side by
             side (D98), 568 x 320 stacks, and the least screen side by side, breakpoint-side-min by
             H, 640 x 264, has its edges a pixel either way (D75).
31. hidden:  the hidden attribute hides anything the system styles (D57): on each page, every HTML
             element in it is given the attribute in turn, and fails if it is still drawn (its
             display is not none; a display:contents box draws its children). The browser's own
             [hidden] rule loses to any class that sets display, as a Choice does.
32. theme:   theme-init.js, loaded at the top of a page's head as README says, sets data-theme on
             <html> as it runs, before the stylesheet is read, so the first paint is in the theme
             (D58): the stored "dark" or "light" under its key (data-key, by default
             printable-parts-theme), else the system's setting, when nothing is stored, a value it
             does not know, or storage refused; it never throws. Once per run, in pages the check
             serves from a reserved name (example.test), an origin as a tool's page has
             (--device theme runs this alone).
33. stepper: a Stepper is its field and two Buttons after it, reading ↓ and ↑, named "Smaller <label>"
             and "Larger <label>" (aria-label, the label without its unit), outside the field's label,
             so their names do not join the field's; each button is at least control-h wide, so a
             touch target each way on a touch screen (and control-h tall, as the field is: check 5),
             and lines up with the field, its top and bottom within half a pixel of the field's; the
             field has a data-step (D56).
34. step:    the lines the Stepper README gives a tool's script, run on the page: on every Stepper, ↑
             and ↓ (pressed) and ArrowUp and ArrowDown (real key presses, in the field as it is and
             switched to type=number, where the browser would step as well) move the value by its
             step, onto its steps counted from data-min where it has data-on-step, read "," as a
             decimal point, stop at data-min and data-max, where the button says so (aria-disabled)
             and nothing else, fire one input event per change and none at a limit, and from 0 reach
             below zero where data-min is below it, as the decimal keypad has no minus sign. A
             type=number field in a Stepper hides the browser's spin buttons: appearance is
             textfield (the ::-webkit- spin buttons' own rule has no computed style to read) (D56).
35. select:  every select is a Select (D69): a select.ws-input alone in a span.ws-select, with a label,
             its appearance none, so the browser draws no arrow of its own. Its chevron, the span's
             ::after, is one glyph with empty alternative text, set in the system's font and held by
             it (read from the font files, in every engine; check 1 reads the face Chromium drew), in
             the select's text colour. Where it is drawn is measured, not assumed: the pixels that
             change when it is hidden. Some must (or something is drawn over it, or it is blank),
             none over the select's text, and a press at its centre must land on the select, not on
             it. Also in forced colours, where its colour is the user's.
36. help:    an icon never stands alone in a button, but in a help toggle (D94): a button whose only
             text on show is an icon's (text for assistive tech only, .ws-sr, is not on show) fails
             unless it is one. A help toggle is a quiet Button holding one icon, Codicons' info
             (U+EA74), aria-hidden; named "About <label>" (aria-label, the label without its unit);
             with aria-expanded, and aria-controls naming its help, a .ws-note, hidden exactly while
             aria-expanded is false and still in the field's aria-describedby (a fieldset's, for a
             legend). It sits in a .ws-label-row after its label, a label.ws-label or a legend's words
             in a span, outside the label, and a fieldset is named by those words alone
             (aria-labelledby). It is a control-h square, the row no taller than its label, and its
             icon's ink centre within CENTRE_TOL of its box's centre, both ways, on the pixels. Then
             the lines the Help README gives a tool's script, run on the page: two presses on each
             toggle show its help, under its field, and hide it again, aria-expanded saying which.
37. busy:    each busy ring (D95), a .ws-busy > .ws-busy__chip > .ws-busy__ring in a stage view,
             aria-hidden, with its view marked aria-busy and back, as a tool marks it while a part is
             rebuilt, on both devices, with and without reduced motion. At rest it neither shows nor
             turns, and the drawing is whole. Marked, it waits busy-delay, read at once (no time
             passes), so a quick rebuild never flickers; then it shows, a control-h ring on a
             surface-raised chip centred over the view, the drawing dimmed to opacity-disabled, the
             stage message hidden, a press at its centre landing on the drawing. It turns in twelve
             steps (steps(12)), only once shown, and not at all with reduced motion. Unmarked, it
             goes at once.
38. sidebar: every component a tool puts in the sidebar (all but SIDEBAR_OUT) fits the least
             one: half of breakpoint-side-min wide, as side by side makes it on the narrowest screen
             that goes so (320px at 40rem, D98), and about what a phone 320px wide held upright
             leaves it. Rendered in it on a touch screen, where controls are tallest, once per run in
             the light theme (--device sidebar runs this alone): nothing reaches past the controls'
             padding.
Every check counts what it looked at, prints the counts, and fails the run if one is zero: a
selector that matches nothing passes everything. --only, --device and --theme render a part of
the run, for tests/test-check-previews.sh, which holds every check to a control; a part may count
zero, so the zero rule applies to the whole run only.
"""
import argparse, io, json, math, pathlib, re, shutil, subprocess, sys, tempfile
from fontTools.ttLib import TTFont
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

root = pathlib.Path(__file__).resolve().parent.parent
tok = json.loads((root / "tokens.json").read_text())
themes = [t["id"] for t in tok["color"]["themes"]]
families = {f["family"] for f in tok["type"]["fonts"]}
# The code points every bundled face holds: a glyph outside them is drawn from another font, or as a box
FONT_CPS = set.intersection(*(set(TTFont(root / f["file"]).getBestCmap()) for f in tok["type"]["fonts"]))
SPACE = {x["name"]: x["value"] for x in tok["spacing"]["tokens"]}
def rem_px(name):
    """A spacing token in rem (a breakpoint), in whole CSS px, as a screen's size."""
    return round(16 * float(SPACE[name].removesuffix("rem")))
# The screens: a name, the context's options, and where the workbench puts the sidebar there, as the
# decisions say: beside the stage (True) or under it (False). So a breakpoint that moves a screen fails
# even where its view keeps 40 %: 844 x 390 side by side has 41 %. Every screen says it: a screen
# without the third field cannot be read, and the run stops.
DEVICES = [("phone", dict(viewport={"width": 375, "height": 800}, has_touch=True, is_mobile=True), False),
           ("desktop", dict(viewport={"width": 960, "height": 800}), True)]
# H, the least height side by side (D75): build-tokens.py derives it from the bars' tokens, and the
# screens at its edge are drawn from it, never typed here
SIDE_H = subprocess.run([sys.executable, str(root / "scripts/build-tokens.py"), "--query", "side-h"],
                        capture_output=True, text=True, check=True).stdout.strip()
SIDE_W, SIDE_H_PX = rem_px("breakpoint-side-min"), round(16 * float(SIDE_H.removesuffix("rem")))
LAYOUT_DEVICES = [("phone-667", dict(viewport={"width": 375, "height": 667}, has_touch=True, is_mobile=True), False),
                  ("landscape", dict(viewport={"width": 844, "height": 390}, has_touch=True, is_mobile=True), True),   # a phone held sideways: side by side from H (D75)
                  ("landscape-wide", dict(viewport={"width": 932, "height": 430}, has_touch=True, is_mobile=True), True),   # a large phone held sideways
                  ("landscape-667", dict(viewport={"width": 667, "height": 375}, has_touch=True, is_mobile=True), True),   # small landscape phones, side by side from 40rem (D98)
                  ("landscape-740", dict(viewport={"width": 740, "height": 360}, has_touch=True, is_mobile=True), True),
                  ("landscape-568", dict(viewport={"width": 568, "height": 320}, has_touch=True, is_mobile=True), False),   # narrower than breakpoint-side-min: stacks, nothing pinned (D41, D98)
                  ("landscape-800", dict(viewport={"width": 800, "height": 360}, has_touch=True, is_mobile=True), True),   # short: stacked before D75, as its bars then left the view 31 % (D52)
                  ("window-short", dict(viewport={"width": 900, "height": 400}), True),   # a short desktop window: a mouse's longer hint, cut short side by side (D75)
                  ("landscape-tall", dict(viewport={"width": 720, "height": 520}), True),   # a landscape window taller than breakpoint-short, side by side from 40rem (D98)
                  ("zoomed", dict(viewport={"width": 320, "height": 256}), False),   # 1280 x 1024 at 400 %
                  ("zoomed-200", dict(viewport={"width": 640, "height": 360}), True),   # 1280 x 720 at 200 %: side by side from 40rem (D98)
                  ("zoomed-16x9", dict(viewport={"width": 320, "height": 180}), False),   # 1280 x 720 at 400 %
                  ("breakpoint", dict(viewport={"width": rem_px("breakpoint-wide"), "height": 800}), True),   # the narrowest wide screen
                  ("header", dict(viewport={"width": rem_px("breakpoint-header"), "height": 800}), True),   # the narrowest with the header's actions in its row
                  ("side-least", dict(viewport={"width": SIDE_W, "height": SIDE_H_PX}, has_touch=True, is_mobile=True), True),   # the least screen side by side, on touch the worst: the view 40.2 % (D75)
                  ("side-least-low", dict(viewport={"width": SIDE_W, "height": SIDE_H_PX - 1}, has_touch=True, is_mobile=True), False),   # a pixel shorter than H
                  ("side-least-narrow", dict(viewport={"width": SIDE_W - 1, "height": SIDE_H_PX}, has_touch=True, is_mobile=True), False)]   # a pixel narrower than breakpoint-side-min
BP_PX = rem_px("breakpoint-wide")
WIDE, SHORT = f"(min-width:{SPACE['breakpoint-wide']})", f"(max-height:{SPACE['breakpoint-short']})"   # as bundle.css has them
HEADER = f"(min-width:{SPACE['breakpoint-header']})"
LANDSCAPE = f"(min-aspect-ratio:{SPACE['landscape-ratio']})"
DPR = 2                 # screenshots at 2x, so the centring scan resolves half pixels
CENTRE_TOL = 1.5        # px; Chromium rounds the baseline to whole pixels (up to about 1.2 px measured)
# px: an icon against its label's capitals (D88). Chromium places the label's baseline and the icon's box
# to whole pixels apart, so up to 1px between them, and the scan steps a quarter pixel at 2x. Raised, they
# read 0.75px at most in Chromium 156 (1.0px in CI's, on Linux) and 0.5px in WebKit 27.2 and Firefox 157,
# 1.0px in the fallback pass (244 icons an engine); left 88.5 units low, Chromium reads 1.75px on 12 of 14
# (measured)
ICON_TOL = 1.25
RING_MIN = 2            # px: the thinnest focus ring, the 2 CSS px WCAG 2.4.13 asks for (not the ring token, which a mistake can shrink)
TAP_MIN = 44            # px: the least control-h on a touch screen, WCAG 2.5.5's 44 x 44 (not the tap token, likewise)
FIXED_SIZE = {"Cover", "CoverSkadisAir"}  # 960 x 288 art for use outside the tools, never in them (their READMEs)
SIDEBAR_OUT = FIXED_SIZE | {"Workbench", "Header", "Icons", "Dialog"}   # whole pages, the catalogue and a modal: never in a sidebar
CONTROLS = ".ws-btn, .ws-choice__face, .ws-sides__btn, .ws-rail__btn, .ws-piece"
SIZED = ".ws-btn, .ws-input, .ws-sides__btn, .ws-rail__btn"   # exactly control-h: a field and a Stepper's buttons too (D68)
MARKS = '.ws-sides__btn[aria-pressed="true"]'   # a glyph drawn in a box: the Sides tick
# control-h or more; a Choice face of one line is exact
AT_LEAST = ".ws-piece, .ws-summary, .ws-choice__face, .ws-tile"
PUA = re.compile("[\ue000-\uf8ff]")
STYLE_OK = {"max-width", "width", "height", "grid-template-columns"}   # the card's own size
STYLE_BLOCK_OK = FIXED_SIZE | {"Icons"}   # art, and the catalogue of glyphs
ELLIPSIS = re.compile(r"[^\n<>\"]{0,24}\.\.\.")   # three full stops, with the words before them; the ellipsis is "…" (D89)
# The engines --browser can pick, each with the user agent its pages must report, so a run that
# asks for one engine and renders in another fails instead of checking the wrong browser.
ENGINES = {"chromium": r"Chrome/\d", "webkit": r"^(?!.*(Chrome|Firefox)/).*AppleWebKit/.*Safari/", "firefox": r"Firefox/\d"}
# What a run outside Chromium leaves out. Playwright opens a Chrome DevTools Protocol session in
# Chromium only, and two checks read through it: which font each glyph was drawn in
# (CSS.getPlatformFontsForNode; the font files and the stylesheet are the same in every engine)
# and a forced :hover (CSS.forcePseudoState; the hover rules are plain selectors). The accessible
# names run everywhere, but only Chromium's are read from the engine's own tree (CDP): Playwright
# 1.64 reads no other engine's tree, so in WebKit and Firefox they are Playwright's own reading of
# the page (icon_names), and the run says so.
ENGINE_GAPS = {"fonts": "the font each glyph is drawn in is read through CDP, Chromium only",
               "hovers": ":hover is forced through CDP, Chromium only",
               "tree": "the accessible names are Playwright's reading of the page; it reads only Chromium's own tree"}
# Every engine has a phone mode (is_mobile: touch, the window's size, the pixel ratio and the
# <meta name=viewport> handling) in Playwright 1.64: its Firefox 157 lays a page with no viewport
# tag out 980px wide on a 375px phone, as Chromium and WebKit do (measured).

# The fallback pass (--fallbacks, D60): what a browser in the target without a feature skips. Firefox
# ESR 140 has no position-area, so it skips an @supports block that asks for it whole; released Safari
# reads none of the three font-metric overrides. Only the plain "@supports (position-area: …)" form is
# read so: a "not", "or" or "and" around it would mean something else to such a browser, and the run
# says it cannot draw that rather than draw it wrong.
FALLBACK_BLOCK = re.compile(r"@supports\s*\(\s*position-area\s*:[^()]*\)\s*\{")
FALLBACK_ANY = re.compile(r"@supports[^{]*position-area[^{]*\{")
FALLBACK_OVERRIDES = re.compile(r"^[ \t]*(?:ascent|descent|line-gap)-override\s*:[^;]*;[ \t]*\r?\n", re.M)
# Labels without the overrides are Safari's fallback alone (Chrome and Firefox read them), so the pass
# measures them in WebKit only. Without the overrides Chromium 156 sets the font's own ascent and
# descent to whole pixels and puts labels up to 2px high (524 of 920 past CENTRE_TOL), a drawing no
# browser in the target makes; WebKit 27.2 and Firefox 157 keep every label within 1px (measured).
# The marks are measured in every engine: within 0.5px in all three.
FALLBACK_LABELS = "webkit"

PAGE = """<!doctype html><html data-theme="{theme}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="{tokens}"><link rel="stylesheet" href="{bundle}">
</head><body class="ws-page">{fragment}</body></html>"""

# The theme setter a tool loads first in its head (D58), in a page that loads it as README says. An
# inline script just after it records data-theme as the setter left it, before the stylesheet is even
# read; one after the stylesheet, which a script waits for, the color-scheme the page is first drawn in.
# Only this page has inline scripts: a tool's has none, which is why the setter is a file. The pages
# are served by the check from a reserved name (RFC 2606), an http origin as a tool's page has; each
# case is a fresh context, its storage seeded before any script runs, or refused.
THEME_INIT = root / "theme-init.js"
THEME_ORIGIN = "http://example.test/"
THEME_KEY = "printable-parts-theme"   # theme-init.js's key without data-key: a new one would forget every choice made
THEME_PAGE = """<!doctype html><html><head><meta charset="utf-8">
<script src="theme-init.js"{key}></script>
<script>window.atScript = document.documentElement.getAttribute('data-theme');</script>
<link rel="stylesheet" href="tokens.css">
<script>window.atStyle = getComputedStyle(document.documentElement).colorScheme;</script>
</head><body class="ws-page"><p>Theme</p></body></html>"""
REFUSED = "(refused)"   # storage that throws, as in a private window or with site data blocked
THEME_CASES = [   # what, stored, the system's setting, data-key, data-theme wanted
    ("stored dark", "dark", "light", None, "dark"),
    ("stored light", "light", "dark", None, "light"),
    ("nothing stored, a dark system", None, "dark", None, "dark"),
    ("nothing stored, a light system", None, "light", None, "light"),
    ("a value it does not know stored", "blue", "dark", None, "dark"),
    ("storage refused, a dark system", REFUSED, "dark", None, "dark"),
    ("storage refused, a light system", REFUSED, "light", None, "light"),
    ("stored dark under the tool's own key", "dark", "light", "tool-theme", "dark"),
]
THEME_READ_JS = """([key]) => {
  let got; try { got = localStorage.getItem(key); } catch (e) { got = '(refused)'; }
  return { got, dark: matchMedia('(prefers-color-scheme: dark)').matches, atScript: window.atScript,
           atStyle: window.atStyle, end: document.documentElement.getAttribute('data-theme') };
}"""

def theme_server(page_html):
    """A route handler serving the case's page at THEME_ORIGIN, and theme-init.js, tokens.css and the
    fonts from the files; anything else is not found."""
    def serve(route):
        path = route.request.url[len(THEME_ORIGIN):].split("?")[0]
        if path == "":
            route.fulfill(body=page_html, content_type="text/html; charset=utf-8")
        elif (path in ("theme-init.js", "tokens.css") or path.startswith("fonts/")) and (root / path).is_file():
            route.fulfill(path=str(root / path))
        else:
            route.fulfill(status=404, body="")
    return serve

THEME_WHERE = "theme-init.js"   # what a theme failure names

def theme_said(v):
    return "unset" if v is None else f'"{v}"'

def theme_seed(ctx, stored, key):
    """Seed the context's storage before any script runs: refused, a value, or left empty."""
    if stored == REFUSED:
        ctx.add_init_script("Object.defineProperty(window, 'localStorage', { configurable: true, get() { throw new DOMException('The operation is insecure.', 'SecurityError'); } });")
    elif stored is not None:
        ctx.add_init_script(f"localStorage.setItem({json.dumps(key or THEME_KEY)}, {json.dumps(stored)});")

def theme_setup_check(fail, case, stored, system, r, errors):
    """The case ran as asked (its storage and the system's setting), and theme-init.js threw nothing."""
    if r["got"] != stored or r["dark"] != (system == "dark"):
        fail(THEME_WHERE, f"setup: {case}: storage reads {r['got']!r} and the system is {'dark' if r['dark'] else 'light'}; the case asks for {stored!r} and {system}")
    for e in errors:
        fail(THEME_WHERE, f"theme: {case}: theme-init.js threw: {e}")

def theme_verdict(fail, case, want, r):
    """What the page read, against the theme wanted: when it was set, and when it was first drawn."""
    said = theme_said
    if r["atScript"] != want and r["end"] == want:
        fail(THEME_WHERE, f"theme: {case}: data-theme is {said(r['atScript'])} when theme-init.js has run and {said(want)} only later, after the first paint; it is set as the script runs, before the stylesheet (D58)")
    elif r["atScript"] != want:
        fail(THEME_WHERE, f"theme: {case}: data-theme is {said(r['atScript'])} when theme-init.js has run, before the stylesheet; it should be {said(want)} (D58)")
    elif r["atStyle"] != want:
        fail(THEME_WHERE, f"theme: {case}: the page is first drawn with color-scheme {r['atStyle']}, not {want}")
    elif r["end"] != want:
        fail(THEME_WHERE, f"theme: {case}: data-theme ends as {said(r['end'])}, not {said(want)}")

def theme_case(browser, fail, case, stored, system, key, want):
    """One of THEME_CASES in a fresh context: load the page, read what theme-init.js left, judge it."""
    ctx = browser.new_context(color_scheme=system)
    ctx.route(THEME_ORIGIN + "**", theme_server(THEME_PAGE.format(key=f' data-key="{key}"' if key else "")))
    theme_seed(ctx, stored, key)
    page, errors = ctx.new_page(), []
    page.on("pageerror", lambda e: errors.append(e.message))
    page.goto(THEME_ORIGIN)
    r = page.evaluate(THEME_READ_JS, [key or THEME_KEY])
    theme_setup_check(fail, case, stored, system, r, errors)
    theme_verdict(fail, case, want, r)
    ctx.close()

def theme_init(browser, fail):
    """Run theme-init.js in a page per THEME_CASES; returns how many cases ran (D58)."""
    if not THEME_INIT.is_file():
        fail(THEME_WHERE, "theme: no theme-init.js; a tool loads it first in its head (D58)"); return 0
    for case, stored, system, key, want in THEME_CASES:
        theme_case(browser, fail, case, stored, system, key, want)
    return len(THEME_CASES)

def without_blocks(css, start):
    """css less every block whose head matches start (a regex ending at its "{"), braces counted
    past comments, as a browser that skips the block reads it; and how many were taken out."""
    out, n, i = [], 0, 0
    for m in start.finditer(css):
        if m.start() < i:
            continue   # inside a block already taken out
        depth, j = 1, m.end()
        while depth and j < len(css):
            if css.startswith("/*", j):
                end = css.find("*/", j + 2); j = len(css) if end < 0 else end + 2; continue
            depth += {"{": 1, "}": -1}.get(css[j], 0); j += 1
        out.append(css[i:m.start()]); i = j + (css[j:j + 1] == "\n"); n += 1
    return "".join(out) + css[i:], n

def fallback_sheets(dest, fail):
    """Copies of tokens.css and bundle.css as a browser without position-area or the font-metric
    overrides reads them (D60), in dest laid out as the repository, fonts/ beside tokens.css so its
    url()s load the same files. Returns their file URIs and what was taken out."""
    tokens = (root / "tokens.css").read_text(encoding="utf-8")
    bundle = (root / "components/bundle.css").read_text(encoding="utf-8")
    bundle, blocks = without_blocks(bundle, FALLBACK_BLOCK)
    for m in FALLBACK_ANY.finditer(bundle):
        fail("run", f"setup: fallbacks: bundle.css has '{m.group(0)}', which this pass cannot read as a browser without position-area does; only '@supports (position-area: …)' (D60)")
    tokens, overrides = FALLBACK_OVERRIDES.subn("", tokens)
    bundle, more = FALLBACK_OVERRIDES.subn("", bundle)
    if not blocks:
        fail("run", "setup: fallbacks: bundle.css has no @supports (position-area: …) block to take out; the pass would draw the anchored menu (D60)")
    if not overrides + more:
        fail("run", "setup: fallbacks: tokens.css has no ascent-, descent- or line-gap-override to take out; the pass would draw the labels as the main run does (D60)")
    (dest / "components").mkdir(parents=True)
    (dest / "tokens.css").write_text(tokens, encoding="utf-8", newline="")
    (dest / "components/bundle.css").write_text(bundle, encoding="utf-8", newline="")
    shutil.copytree(root / "fonts", dest / "fonts")
    print(f"fallbacks: took out {blocks} @supports (position-area: …) block from bundle.css and {overrides + more} font-metric overrides (ascent-, descent-, line-gap-override) from tokens.css (D60)")
    return dict(tokens=(dest / "tokens.css").as_uri(), bundle=(dest / "components/bundle.css").as_uri())

# In every page the check opens, before the page's own scripts: the helpers the *_JS functions below
# share, as window.ck, installed once per context (ctx.add_init_script; sweep-side-by-side.py's pages
# have them too). One copy of each, so no two checks read a class, a label or a colour differently.
PRELUDE = r"""window.ck = (() => {
  const cls = (e) => String(e.className.baseVal ?? e.className).split(' ')[0];   // its first class; an SVG element's too
  const id = (e) => `${e.localName}.${cls(e)}`;
  const shown = (e) => !!e && e.getClientRects().length > 0;   // it has a box
  const visible = (e) => shown(e) && getComputedStyle(e).visibility !== 'hidden';   // and draws it
  const face = (e) => e.matches('.ws-choice__input') ? e.nextElementSibling : e;   // a Choice shows its state on its face
  // A label's own words, not its controls': its text nodes, joined, the white space folded
  const words = (l) => l ? [...l.childNodes].filter((n) => n.nodeType === 3).map((n) => n.data).join(' ').replace(/\s+/g, ' ').trim() : '';
  // A control's label text, less the icons: the text nodes a probe rewrites (PROBE_JS, SPOT_JS)
  const texts = (el) => { const out = [], w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) if (n.data.trim() && !n.parentElement.closest('.ws-ic')) out.push(n);
    return out; };
  // A value as the engine computes it, read from a box of its own, taken out again (a block: an inline box has no width)
  const probe = (prop, value, read) => { const p = document.createElement('div'); p.style.position = 'absolute'; p.style[prop] = value;
    document.body.append(p); const got = read(p); p.remove(); return got; };
  const px = (prop, value) => probe(prop, value, (p) => p.getBoundingClientRect()[prop]);   // width or height
  const colour = (value) => probe('color', value, (p) => getComputedStyle(p).color);
  const token = (name) => colour(getComputedStyle(document.documentElement).getPropertyValue(name));
  const controlH = () => px('height', 'var(--control-h)');
  // Two frames: what was just scrolled or changed has been drawn
  const frames = () => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
  // A computed colour as [r, g, b, alpha], or null where it is in a form not read here (oklch() and the like)
  const rgba = (c) => { let m = c.match(/^rgba?\(([\d.]+), ([\d.]+), ([\d.]+)(?:, ([\d.]+))?\)$/);
    if (m) return [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]];
    m = c.match(/^color\(srgb ([\d.]+) ([\d.]+) ([\d.]+)(?: \/ ([\d.]+))?\)$/);
    return m ? [255 * m[1], 255 * m[2], 255 * m[3], m[4] === undefined ? 1 : +m[4]] : null; };
  return { cls, id, shown, visible, face, words, texts, px, colour, token, controlH, frames, rgba };
})();"""

# In the page: load every declared font face, then let layout catch up, before anything is read.
# fonts.ready alone can resolve before a face is even requested, and a face that has just loaded
# (font-display: swap) is drawn only after the next layout; reading earlier sees the fallback.
# Returns the faces that failed to load.
SETTLE_JS = """() => Promise.all([...document.fonts].map((f) => f.load().then(() => null, () => `${f.family} ${f.weight} ${f.style}`)))
  .then((bad) => document.fonts.ready.then(() => {
    document.body.offsetHeight;
    return ck.frames().then(() => bad.filter(Boolean));
  }))"""

# In the page, for the fallback pass: each font face and the metric overrides the engine read for it,
# "normal" where none was given (D60).
FACES_JS = """() => [...document.fonts].map((f) => ({ face: `${f.family} ${f.weight}`, over: [f.ascentOverride, f.descentOverride, f.lineGapOverride].map((v) => v ?? '(not read)') }))"""

# In the page, first, before anything focuses or scrolls: give each HTML element the hidden attribute
# in turn and say which are still drawn (D57). The browser's own [hidden]{display:none} is the
# weakest rule there is, so any class that sets display beats it. Display, not boxes: a
# display:contents element (the phone's stage, the wide View… menu) has no box of its own, yet
# its children draw. SVG has no hidden attribute. Each element's own attribute is put back as it
# was.
HIDDEN_JS = """() => {
  const out = new Set(); let n = 0;
  for (const el of document.body.querySelectorAll('*')) {
    if (!(el instanceof HTMLElement)) continue;
    n++;
    const had = el.getAttribute('hidden');
    el.setAttribute('hidden', '');
    const shown = getComputedStyle(el).display;
    if (had === null) el.removeAttribute('hidden'); else el.setAttribute('hidden', had);
    const cls = ck.cls(el);
    if (shown !== 'none') out.add(`${el.localName}${cls ? '.' + cls : ''} is still drawn with the hidden attribute (display ${shown}); hidden always hides (D57)`);
  }
  return { out: [...out], n };
}"""

# In the page: what the overflow, choice and height checks read, and the findings of the checks from
# stage to rail, under the name each is printed with (out).
LAYOUT_JS = """([sized, atLeast, wideQuery, shortQuery, fallback]) => {
  const vw = document.documentElement.clientWidth, cut = [], spill = [], menus = { anchored: 0, unanchored: 0, areas: [] };
  for (const el of document.body.querySelectorAll('*')) {
    const ox = getComputedStyle(el).overflowX, id = ck.id(el);
    if (el.scrollWidth <= el.clientWidth + 1 || !el.clientWidth || el.closest('svg')) continue;
    if ((ox === 'hidden' || ox === 'clip') && getComputedStyle(el).textOverflow !== 'ellipsis' && !el.classList.contains('ws-sr') && getComputedStyle(el).clipPath !== 'inset(50%)') cut.push(`${id} shows ${el.clientWidth} of ${el.scrollWidth}px`);   // an ellipsis, and text for assistive tech only (clipped to nothing, as .ws-sr is: a phone's short label, D39), are cut on purpose
    else if (ox === 'visible') spill.push(`${id} is ${el.clientWidth}px wide, its content ${el.scrollWidth}px`);
    else if (ox === 'auto' || ox === 'scroll') spill.push(`${id} scrolls sideways inside itself, showing ${el.clientWidth} of ${el.scrollWidth}px`);   // a popover is overflow:auto by default
  }
  const controlH = ck.controlH();
  const t = { action: ck.token('--action'), onAction: ck.token('--on-action'), raised: ck.token('--surface-raised'), tint: ck.token('--action-tint') };
  const choice = [...document.querySelectorAll('.ws-choice__input')].map((inp) => {
    const face = ck.face(inp), f = getComputedStyle(face), m = getComputedStyle(face, '::before');
    const ok = inp.checked
      ? f.backgroundColor === t.tint && f.outlineColor === t.action && f.outlineStyle === 'solid' && m.backgroundColor === t.action && m.borderTopColor === t.action
      : f.backgroundColor === t.raised && m.backgroundColor === 'rgba(0, 0, 0, 0)' && parseFloat(m.width) > 0;
    return { label: face.textContent, checked: inp.checked, ok };
  });
  for (const e of document.body.querySelectorAll('*'))
    if (getComputedStyle(e).backgroundColor === t.action && !e.classList.contains('ws-btn--primary'))
      choice.push({ label: `${ck.id(e)} '${e.textContent.trim().slice(0, 20)}' is filled with action; selection is tint and ring, the fill is the primary button's (D26)`, checked: true, ok: false, raw: true });
  const boxes = [...document.querySelectorAll('.ws-sides__btn')].map((b) => parseFloat(getComputedStyle(b, '::before').width) || 0);
  if (boxes.length && (Math.min(...boxes) === 0 || Math.max(...boxes) !== Math.min(...boxes)))
    choice.push({ label: `the Sides boxes are ${[...new Set(boxes)].join(', ')}px wide; pressed or not they are one size, so pressing never moves the layout`, checked: true, ok: false, raw: true });
  for (const b of document.querySelectorAll('.ws-sides__btn')) {   // the radio's size, at the control's own font
    const r = document.createElement('i'); r.style.cssText = 'position:absolute;width:var(--radio-size)'; b.append(r);
    const want = r.getBoundingClientRect().width, w = parseFloat(getComputedStyle(b, '::before').width) || 0; r.remove();
    if (Math.abs(w - want) > 0.01) choice.push({ label: `the Sides box in '${b.textContent.trim()}' is ${w.toFixed(2)}px, the radio ${want.toFixed(2)}px; they are one size`, checked: true, ok: false, raw: true });
  }
  // A Choice face may wrap a long label on a narrow screen, so it is control-h or more; on one line it is exact.
  const lines = (e) => { const g = document.createRange(); g.selectNodeContents(e); return new Set([...g.getClientRects()].filter((q) => q.width).map((q) => Math.round(q.top))).size; };
  const size = (sel, exact) => [...document.querySelectorAll(sel)].filter(ck.shown)
    .map((e) => ({ cls: ck.cls(e), label: ((e.localName === 'select' ? e.selectedOptions[0]?.text : e.textContent.trim()) || e.value || '').slice(0, 40),
                   exact: exact || (e.matches('.ws-choice__face') && lines(e) === 1), h: e.getBoundingClientRect().height }));
  const heights = [...size(sized, true), ...size(atLeast, false)];
  const views = document.querySelectorAll('.ws-stage__view');
  const stage = [...views].flatMap((view) => {
    const v = view.getBoundingClientRect();
    return [...view.querySelectorAll('*')].map((e) => [e, e.getBoundingClientRect()])
      .filter(([, r]) => r.width && (r.left < v.left - 0.5 || r.top < v.top - 0.5 || r.right > v.right + 0.5 || r.bottom > v.bottom + 0.5))
      .map(([e, r]) => `${e.localName} at ${Math.round(r.left)},${Math.round(r.top)} to ${Math.round(r.right)},${Math.round(r.bottom)} in a stage view at ${Math.round(v.left)},${Math.round(v.top)} to ${Math.round(v.right)},${Math.round(v.bottom)}`);
  });
  for (const view of views) {
    const was = view.getBoundingClientRect(), c = document.createElement('canvas');
    c.width = 3000; c.height = 3000; view.append(c);
    const v = view.getBoundingClientRect(), r = c.getBoundingClientRect(), px = (b) => `${Math.round(b.width)} x ${Math.round(b.height)}`;
    if (Math.abs(v.width - was.width) > 0.5 || Math.abs(v.height - was.height) > 0.5) stage.push(`a canvas resizes its stage view from ${px(was)} to ${px(v)}`);
    if ([r.left - v.left, r.top - v.top, r.right - v.right, r.bottom - v.bottom].some((d) => Math.abs(d) > 0.5)) stage.push(`a canvas is ${px(r)} in a stage view of ${px(v)}, not filling it`);
    c.remove();
  }
  // Without a pointer (D30): keys on the focused drawing, a press for each move, a name and a description.
  for (const view of views) {
    const art = view.querySelector(':scope > canvas, :scope > svg');
    if (!art) stage.push('a stage view has no drawing (its canvas, or an SVG standing in for one)');
    else {
      const said = (art.getAttribute('aria-describedby') || '').split(/\\s+/).map((id) => document.getElementById(id)).filter((d) => d && d.textContent.trim());
      if (!art.hasAttribute('tabindex') || art.tabIndex < 0) stage.push('the drawing cannot take focus, so no arrow key can turn it; give it tabindex="0"');
      if (art.getAttribute('role') !== 'img' || !(art.getAttribute('aria-label') || '').trim()) stage.push('the drawing is not an image with a name; give it role="img" and an aria-label');
      if (!said.some((d) => d.classList.contains('ws-plan__line'))) stage.push('the drawing is not described by the plan line; point its aria-describedby at it');
      art.focus({ preventScroll: true });
      const f = getComputedStyle(art);
      if (document.activeElement !== art) stage.push('the drawing did not take focus');
      else if (f.outlineStyle !== 'solid' || f.outlineColor !== t.action || parseFloat(f.outlineOffset) + parseFloat(f.outlineWidth) > 0.01)
        stage.push(`the focused drawing has no action ring inside the view (outline ${f.outlineStyle} ${f.outlineWidth}, offset ${f.outlineOffset}); the view clips a ring drawn outside`);
      art.blur();
    }
    const names = [...view.querySelectorAll('button')].map((b) => b.textContent.replace(/[\\ue000-\\uf8ff]/g, '').trim());   // less the icon
    for (const want of ['Reset view', 'Zoom in', 'Zoom out']) if (!names.includes(want)) stage.push(`no '${want}' button in the view: each move is one press, with no drag or pinch`);
    if (!view.querySelector('.ws-stage__views[role=radiogroup] input[type=radio]')) stage.push('no Front, Back and Top choice (.ws-stage__views) in the view');
    // The rows of controls lie over the drawing: between the controls, a drag must still reach it.
    for (const box of art ? view.querySelectorAll('.ws-stage__tools, .ws-stage__views') : []) {
      const r = box.getBoundingClientRect(), kids = [...box.querySelectorAll('.ws-btn, .ws-choice__face')].map((e) => e.getBoundingClientRect());
      sample: for (let y = r.top + 1; y < r.bottom; y += 4) for (let x = r.left + 1; x < r.right; x += 4) {
        if (kids.some((k) => x > k.left - 2 && x < k.right + 2 && y > k.top - 2 && y < k.bottom + 2)) continue;
        const e = document.elementFromPoint(x, y);
        if (e && e !== art && !art.contains(e)) { stage.push(`a drag at ${Math.round(x)},${Math.round(y)}, between the controls of ${box.className.split(' ').pop()}, lands on ${ck.id(e)}, not on the drawing`); break sample; }
      }
    }
    // On a phone or a short screen the view keeps Reset view and View…, a menu holding the rest; on a
    // wide screen all of them are on show and View… is not (D36).
    const wide = matchMedia(wideQuery).matches && !matchMedia(shortQuery).matches, shown = ck.shown;
    const zoom = [...view.querySelectorAll('button')].filter((b) => /Zoom (in|out)/.test(b.textContent));
    const picks = view.querySelector('.ws-stage__views');
    const more = [...view.querySelectorAll('button[popovertarget]')].find((b) => b.textContent.trim() === 'View…');
    if (wide) {
      if (zoom.some((b) => !shown(b)) || !shown(picks)) stage.push('on a wide screen Zoom in, Zoom out and the view choice are not all on show');
      if (shown(more)) stage.push('on a wide screen View… is on show; it is for a phone or a short screen');
    } else if (zoom.some(shown) || shown(picks)) stage.push('on a phone or a short screen Zoom in, Zoom out or the view choice crowd the view; they go in the View… menu');
    else if (!shown(more)) stage.push('on a phone or a short screen no View… button opens Zoom in, Zoom out and the view choice');
    else {
      const menu = document.getElementById(more.getAttribute('popovertarget'));
      if (!menu || zoom.length < 2 || !zoom.every((b) => menu.contains(b)) || !menu.contains(picks)) stage.push('the View… menu does not hold Zoom in, Zoom out and the view choice');
      else {
        more.click();
        // Open, the menu sits below the view, in the view's column, so the part stays in sight while
        // zooming (D42); half a pixel is the rounding of a box edge, as everywhere in this check. An engine
        // without position-area (Firefox before 147, ESR 140 among them) cannot anchor it, and bundle.css
        // asks for the anchoring under the same @supports: there the menu opens mid-screen, the fallback
        // README.md states (D40), and only that it opens on the screen with its items is checked. Every
        // engine Playwright 1.64 drives has position-area (D55), so only the fallback pass draws it, from
        // a stylesheet without that block (D60); there the engine's own support says nothing.
        const anchored = !fallback && CSS.supports('position-area: block-end');
        menus[anchored ? 'anchored' : 'unanchored']++;
        if (fallback) menus.areas.push(getComputedStyle(menu).positionArea ?? '(not read)');
        const m = menu.getBoundingClientRect(), v = view.getBoundingClientRect(), de = document.documentElement, at = (b) => `${Math.round(b.left)},${Math.round(b.top)} to ${Math.round(b.right)},${Math.round(b.bottom)}`;
        const ox = Math.min(m.right, v.right) - Math.max(m.left, v.left), oy = Math.min(m.bottom, v.bottom) - Math.max(m.top, v.top);
        if (!menu.matches(':popover-open')) stage.push('View… does not open its menu');
        else if (anchored && ox > 0.5 && oy > 0.5) stage.push(`the open View… menu, at ${at(m)}, covers ${Math.round(100 * ox * oy / (v.width * v.height))} % of the view at ${at(v)}; it opens below the view, so the part stays in sight (D42)`);
        else if (anchored && m.top < v.bottom - 0.5) stage.push(`the open View… menu, at ${at(m)}, is not below the view at ${at(v)} (D42)`);
        else if (anchored && (m.left < v.left - 0.5 || m.right > v.right + 0.5)) stage.push(`the open View… menu, at ${at(m)}, leaves the view's column at ${at(v)}`);
        else if (m.left < -0.5 || m.top < -0.5 || m.right > de.clientWidth + 0.5 || m.bottom > de.clientHeight + 0.5)
          stage.push(anchored ? `the View… menu, at ${at(m)}, runs off the screen` : `the View… menu, unanchored as without position-area (Firefox ESR 140), at ${at(m)}, runs off the ${de.clientWidth} x ${de.clientHeight} screen (D40, D60)`);
        else if (zoom.some((b) => !shown(b)) || !shown(picks)) stage.push('the open View… menu does not show Zoom in, Zoom out and the view choice');
        menu.hidePopover();
      }
    }
    const hit = [...view.querySelectorAll('.ws-btn, .ws-choice__face')].filter(ck.shown).map((e) => [e.textContent.trim(), e.getBoundingClientRect()]);
    for (let i = 0; i < hit.length; i++) for (let j = i + 1; j < hit.length; j++) {
      const [a, r] = hit[i], [b, q] = hit[j];
      if (r.left < q.right - 0.5 && q.left < r.right - 0.5 && r.top < q.bottom - 0.5 && q.top < r.bottom - 0.5) stage.push(`'${a}' and '${b}' lie over each other in the view`);
    }
  }
  const gone = (e) => getComputedStyle(e).display === 'none' || getComputedStyle(e).visibility === 'hidden';
  for (const m of document.querySelectorAll('.ws-stage__message:empty')) {
    if (gone(m)) stage.push('an empty stage message is hidden from the accessibility tree; collapse it instead');
    else if (m.getBoundingClientRect().height > 0.5) stage.push('an empty stage message takes room');
    m.textContent = 'Building the part…';
    if (getComputedStyle(m).backgroundColor !== ck.token('--surface-raised')) stage.push('the stage message has no surface-raised backing; on the model its text can vanish');
    m.textContent = '';
  }
  const scheme = getComputedStyle(document.documentElement).colorScheme;
  const hints = [...document.querySelectorAll('.ws-status')].map((bar) => ({
    fine: [...bar.querySelectorAll('.ws-hint-fine')].some(ck.visible),
    touch: [...bar.querySelectorAll('.ws-hint-touch')].some(ck.visible),
  }));
  const notices = [];
  let variants = 0;
  for (const [variant, token] of [['error', '--error'], ['warning', '--warning']]) {
    const want = ck.token(token), all = document.querySelectorAll(`.ws-notice--${variant}`);
    variants += all.length;
    for (const n of all) {
      const head = n.querySelector('strong');
      if (getComputedStyle(n).borderTopColor !== want) notices.push(`the ${variant} Notice's border is not ${token}`);
      if (head && getComputedStyle(head).color !== want) notices.push(`the ${variant} Notice's headline is not ${token}`);
    }
  }
  for (const n of document.querySelectorAll('.ws-notice:empty')) {
    if (gone(n)) notices.push('an empty Notice is hidden from the accessibility tree; collapse it instead');
    else if (n.getBoundingClientRect().height > 0.5) notices.push('an empty Notice takes room');
  }
  const live = (e) => !!e.closest('[aria-live], [role=status], [role=alert]');
  const liveness = [], heard = document.querySelectorAll('.ws-error, .ws-plan__line, .ws-notice:empty, .ws-stage__message:empty');
  for (const e of heard)
    if (!live(e)) liveness.push(`${ck.cls(e)} is not an aria-live region`);
  const invalid = document.querySelectorAll('[aria-invalid="true"]');
  for (const e of invalid) {
    const said = (e.getAttribute('aria-describedby') || '').split(/\\s+/).map((id) => document.getElementById(id)).filter((d) => d && d.textContent.trim());
    if (!said.length) liveness.push(`the invalid field '${e.closest('label')?.firstChild?.data?.trim() ?? e.name}' is described by nothing that says what is wrong`);
  }
  const least = ck.px('width', 'var(--plan-line-min)'), plan = [];
  let leads = 0;
  const planLines = document.querySelectorAll('.ws-plan__line');
  for (const line of planLines) {
    const bar = line.parentElement, w = line.getBoundingClientRect().width;
    const side = getComputedStyle(bar.closest('.ws-stage') || bar).display !== 'contents';
    const where = `${side ? 'beside the sidebar' : 'stacked'} on a ${innerWidth} x ${innerHeight} screen`;
    // One row on every screen, pinned on a phone (D25) and beside the sidebar (D75): the sentence, at most
    // two lines (D79), beside the primary button
    const mid = (e) => { const r = e.getBoundingClientRect(); return (r.top + r.bottom) / 2; };
    if ([...bar.children].some((c) => Math.abs(mid(c) - mid(line)) > 1)) plan.push(`the plan bar is not one row, ${where} (D25, D75)`);
    if (line.getBoundingClientRect().height > 2 * parseFloat(getComputedStyle(line).lineHeight) + 1) plan.push(`the plan sentence takes more than two lines, ${where} (D79)`);
    // On any screen the sentence keeps plan-line-min, which is why the button shows a short label (D39)
    if (ck.shown(line) && w < least - 0.5)
      plan.push(`the plan sentence is ${Math.round(w)}px wide on a ${innerWidth}px screen, under plan-line-min (${Math.round(least)}px); where the bar is one row the primary button shows its short label (D39)`);
    // The clamp cuts the sentence's end, so what must be read goes first: its first sentence shows whole,
    // its last word on the two lines and clear of the ellipsis that ends a clamped second line, which may
    // stand where its full stop was (A86)
    const t = ck.texts(line)[0], end = t ? t.data.search(/[.!?](?=\\s|$)/) : -1;
    if (ck.shown(line) && end >= 1) {
      leads++;
      const g = document.createRange(); g.setStart(t, end - 1); g.setEnd(t, end);
      const c = g.getBoundingClientRect(), b = line.getBoundingClientRect(), lh = parseFloat(getComputedStyle(line).lineHeight);
      const onLast = c.bottom > b.top + line.clientHeight - lh + 0.5, clamped = line.scrollHeight > line.clientHeight + 0.5;
      if (c.bottom > b.top + line.clientHeight + 0.5 || (clamped && onLast && c.right + c.width > b.right + 0.5))
        plan.push(`the plan sentence's first sentence, '${t.data.slice(0, end + 1)}', is cut short, ${where}; the clamp cuts the end, so what must be read goes first (A86)`);
    }
  }
  // A part of a button's label hidden from screen readers drops out of its name: the short label on a
  // phone hides the rest from view only, so the name stays whole (D39)
  const labels = [];
  let parted = 0;
  for (const b of document.querySelectorAll('button')) {
    const parts = [...b.querySelectorAll('*')].filter((e) => !e.closest('.ws-ic, svg'));
    if (!parts.length) continue;
    parted++;
    for (const e of parts) {
      const c = getComputedStyle(e), mute = e.closest('[aria-hidden=true]');
      const why = c.display === 'none' ? 'display:none' : c.visibility === 'hidden' ? 'visibility:hidden' : mute && b.contains(mute) ? 'aria-hidden' : '';
      if (why) labels.push(`part of the label of '${b.textContent.replace(/[\\ue000-\\uf8ff]/g, '').trim().slice(0, 30)}', '${e.textContent.trim().slice(0, 20)}', is ${why}, so a screen reader does not say it; hide it from view only, as .ws-sr does (D39)`);
    }
  }
  for (const h of document.querySelectorAll('.ws-header'))
    if (h.scrollWidth > h.clientWidth + 1) stage.push(`the header scrolls sideways (${h.scrollWidth} in ${h.clientWidth}px); its actions belong in More… (D28)`);
  for (const v of views) {
    const h = v.getBoundingClientRect().height;
    if (h < 0.4 * innerHeight - 0.5) stage.push(`the 3D view is ${Math.round(h)}px tall, under 40 % of a ${innerHeight}px screen`);
  }
  const primaries = [...document.querySelectorAll('.ws-btn--primary')].filter(ck.visible).length;
  const units = [...document.querySelectorAll('input.ws-input')].filter((i) => i.type !== 'radio').map((i) => {
    // A Stepper's label names its field by for= (D56), so the field's labels, not the label round it
    const text = ck.words((i.labels && i.labels[0]) || i.closest('label'));
    return { label: text, unit: /\\([^)]+\\)$/.test(text), ok: i.type === 'number' || ['decimal', 'numeric'].includes(i.inputMode) };
  }).filter((u) => u.unit);
  const typed = document.querySelectorAll('.ws-plan__line, .ws-input, .ws-status, .ws-num, code');
  const data = [...typed].filter(ck.shown)
    .filter((e) => !/"calt" 0/.test(getComputedStyle(e).fontFeatureSettings)).map((e) => `${ck.id(e)} draws ligatures; data must show as typed (D29)`);
  const steps = document.querySelectorAll('.ws-rail__btn');
  const rail = [...steps].filter((b) => !b.textContent.replace(/[\\d\\s]/g, '').trim())
    .map((b) => `step button '${b.textContent.trim()}' has a number and no name (D31)`);
  const seen = { stages: views.length, bars: hints.length, live: heard.length, invalid: invalid.length, data: typed.length, steps: steps.length,
                 variants, lines: planLines.length, leads, units: units.length, labels: parted, anchored: menus.anchored };
  const layouts = [...document.querySelectorAll('.ws-workbench .ws-stage')].map((st) => getComputedStyle(st).display !== 'contents');   // beside the sidebar
  return { scroll: document.documentElement.scrollWidth - vw, cut, spill, choice, heights, controlH, scheme, hints, primaries, units, seen, layouts,
           out: { stage, notice: notices, plan, names: labels, live: liveness, data, rail },
           unanchored: menus.unanchored, areas: menus.areas, coarse: matchMedia('(pointer: coarse)').matches };
}"""

# In the page: the header's More… menu, opened as View… is (D28); the phone stage pinned when the page
# scrolls (D25); the attributes that make each control what it says (a toggle's aria-pressed, a
# Choice's named radiogroup, a popover each opener points at); and each dialog opened as a modal, as a
# tool opens it (the preview shows it open in place): space-4 from the screen's edges, over the scrim.
MENUS_JS = """([wideQuery, shortQuery, headerQuery, landscapeQuery]) => {
  const out = { header: [], pinned: [], aria: [], dialog: [], rhythm: [] }, seen = { headers: 0, names: 0, versions: 0, aligned: 0, pins: 0, aria: 0, dialogs: 0, rhythm: 0 };
  const shown = ck.shown, de = document.documentElement;
  const at = (b) => `${Math.round(b.left)},${Math.round(b.top)} to ${Math.round(b.right)},${Math.round(b.bottom)}`;
  for (const h of document.querySelectorAll('.ws-header')) {
    seen.headers++;
    // From breakpoint-wide up the tool's name is whole (D49): its ellipsis is for a phone's row
    const name = h.querySelector('.ws-header__name');
    if (name && shown(name) && matchMedia(wideQuery).matches) {
      seen.names++;
      if (name.scrollWidth > name.clientWidth + 0.5) out.header.push(`the tool's name shows ${name.clientWidth} of its ${name.scrollWidth}px; from breakpoint-wide up it is whole (D49)`);
    }
    const more = h.querySelector('.ws-header__more'), menu = h.querySelector('.ws-header__actions'), hb = h.getBoundingClientRect();
    if (!menu && !more) continue;   // a header whose few buttons fit a phone's row keeps them there (CHANGELOG, v0.4.0)
    const items = menu ? [...menu.querySelectorAll('button')] : [];
    // The version tag: beside the name from breakpoint-header up; below it, in More…, as in the row it
    // cuts a phone's name short (D51). One version at a time, so one is read.
    const versions = [...h.querySelectorAll('.ws-header__version')], inMenu = (v) => !!menu && menu.contains(v);
    seen.versions += versions.length > 0;
    if (versions.length && matchMedia(headerQuery).matches) {
      const on = versions.filter(shown);
      if (on.length !== 1) out.header.push(`on a wide screen ${on.length} version tags are on show; exactly one, beside the tool's name (D51)`);
      else if (inMenu(on[0])) out.header.push("on a wide screen the version tag is among the actions, not beside the tool's name (D51)");
    } else for (const v of versions.filter((v) => !inMenu(v) && shown(v)))
      out.header.push(`below breakpoint-header the version tag '${v.textContent.trim()}' is in the header's row${name ? `, where the tool's name shows ${name.clientWidth} of its ${name.scrollWidth}px` : ''}; it goes in More… (D51)`);
    if (!items.length) out.header.push('More… opens no .ws-header__actions holding the actions');
    else if (matchMedia(headerQuery).matches) {
      if (shown(more)) out.header.push('on a wide screen More… is on show; it is for a phone');
      const off = items.filter((b) => { const r = b.getBoundingClientRect(); return !shown(b) || r.left < hb.left - 0.5 || r.right > hb.right + 0.5 || r.top < hb.top - 0.5 || r.bottom > hb.bottom + 0.5; });
      if (off.length) out.header.push(`on a wide screen ${off.map((b) => `'${b.textContent.trim()}'`).join(', ')} are not on show in the header row`);
    } else if (!shown(more)) out.header.push("below breakpoint-header no More… button opens the header's actions");
    else if (items.some(shown)) out.header.push("below breakpoint-header the header's actions crowd the row; they go in More…");
    else {
      more.click();
      const m = menu.getBoundingClientRect();
      if (!menu.matches(':popover-open')) out.header.push(`More… does not open the header's actions (it points at #${more.getAttribute('popovertarget')})`);
      else if (m.top < hb.bottom - 0.5) out.header.push(`the More… menu, at ${at(m)}, is not under the header at ${at(hb)}`);
      else if (m.left < -0.5 || m.right > de.clientWidth + 0.5 || m.bottom > de.clientHeight + 0.5) out.header.push(`the More… menu, at ${at(m)}, runs off the screen`);
      else if (!items.every(shown)) out.header.push('the open More… menu does not show every action');
      else if (versions.length && versions.filter(shown).length !== 1) out.header.push(`the open More… menu leaves ${versions.filter(shown).length} version tags on show; exactly one, in the menu (D51)`);
      // Its items line up, their icons in one column, as a list reads (A86): centred, they start apart
      const icons = menu.matches(':popover-open') ? items.map((b) => b.querySelector('.ws-ic')).filter(shown) : [];
      if (icons.length > 1) {
        seen.aligned++;
        const starts = icons.map((i) => i.getBoundingClientRect().left), lo = Math.min(...starts), hi = Math.max(...starts);
        if (hi - lo > 0.5) out.header.push(`the open More… menu's icons start from ${lo.toFixed(1)} to ${hi.toFixed(1)}px across; its items line up, their icons in one column (A86)`);
      }
      menu.hidePopover();
    }
  }
  // Scrolled down on a phone, the 3D view is pinned to the top and the plan bar under it. Side by side
  // nothing is pinned; stacked on a short or a landscape screen nothing is either: the view and the plan
  // bar move with the page (D25, D41). A page too short to scroll has nothing to show.
  for (const v of document.querySelectorAll('.ws-stage__view')) {
    const stage = v.closest('.ws-stage'), plan = stage && stage.querySelector('.ws-plan');
    if (!stage || getComputedStyle(stage).display !== 'contents') continue;
    const free = matchMedia(shortQuery).matches || matchMedia(landscapeQuery).matches;
    const top0 = (e) => e.getBoundingClientRect().top, v0 = top0(v), p0 = plan && top0(plan);
    scrollTo(0, de.scrollHeight);
    if (scrollY > 0) {
      seen.pins++;
      const r = v.getBoundingClientRect(), p = plan && plan.getBoundingClientRect();
      if (free) {
        if (Math.abs(r.top - (v0 - scrollY)) > 0.5) out.pinned.push(`scrolled down on a short or landscape screen, the 3D view is at ${Math.round(r.top)}px, not ${Math.round(v0 - scrollY)}px: it is pinned, and nothing is pinned there (D41)`);
        if (p && Math.abs(p.top - (p0 - scrollY)) > 0.5) out.pinned.push(`scrolled down on a short or landscape screen, the plan bar is at ${Math.round(p.top)}px, not ${Math.round(p0 - scrollY)}px: it is pinned, and nothing is pinned there (D41)`);
      } else {
        if (Math.abs(r.top) > 0.5) out.pinned.push(`scrolled down, the 3D view is at ${Math.round(r.top)}px, not pinned to the top (D25)`);
        if (p && Math.abs(p.top - r.bottom) > 0.5) out.pinned.push(`scrolled down, the plan bar is at ${Math.round(p.top)}px, not pinned under the view at ${Math.round(r.bottom)}px (D25)`);
      }
    }
    scrollTo(0, 0);
  }
  const label = (e) => `'${e.textContent.trim().slice(0, 24)}'`;
  for (const e of document.querySelectorAll('.ws-tile, .ws-piece, .ws-sides__btn')) {
    seen.aria++;
    if (!['true', 'false'].includes(e.getAttribute('aria-pressed'))) out.aria.push(`${ck.cls(e)} ${label(e)} has no aria-pressed: a toggle says whether it is on`);
  }
  for (const g of document.querySelectorAll('.ws-choice')) {
    seen.aria++;
    if (g.getAttribute('role') !== 'radiogroup' || !(g.getAttribute('aria-label') || g.getAttribute('aria-labelledby'))) out.aria.push(`the Choice ${label(g)} is not a named radiogroup`);
    if ([...g.querySelectorAll('.ws-choice__input')].some((i) => i.type !== 'radio')) out.aria.push(`the Choice ${label(g)} has an option that is not a radio`);
  }
  for (const g of document.querySelectorAll('.ws-sides')) {
    seen.aria++;
    if (g.getAttribute('role') !== 'group' || !g.getAttribute('aria-label')) out.aria.push('the Sides toggles are not a named group');
  }
  for (const r of document.querySelectorAll('.ws-rail')) {
    seen.aria++;
    if (!r.getAttribute('aria-label') || !r.querySelector('[aria-current=step]')) out.aria.push('the step rail has no name, or no step with aria-current="step"');
  }
  for (const b of document.querySelectorAll('[popovertarget]')) {
    seen.aria++;
    const t = document.getElementById(b.getAttribute('popovertarget'));
    if (!t || !t.hasAttribute('popover')) out.aria.push(`${label(b)} opens #${b.getAttribute('popovertarget')}, which is no popover`);
  }
  for (const b of document.querySelectorAll('.ws-header button'))
    if (/theme/i.test(b.textContent) && !['true', 'false'].includes(b.getAttribute('aria-pressed'))) out.aria.push(`the theme toggle ${label(b)} has no aria-pressed`);
  const px = (v) => ck.px('width', v), gap = px('var(--space-4)');
  const above = { item: px('var(--space-3)'), note: px('var(--space-1)') };
  if (!(gap > 0) || !(above.item > 0) || !(above.note > 0)) out.dialog.push('a space token measures 0px; the checks that use it would measure nothing');
  const scrim = ck.colour('var(--scrim)');
  // Rhythm, as tokens.json says: the first item under a legend sits space-3 below it (the fieldset's
  // padding, not that plus the item's own margin), and a note space-1 under the group it explains.
  const space = (a, b) => b.getBoundingClientRect().top - a.getBoundingClientRect().bottom;
  for (const f of document.querySelectorAll('fieldset.ws-fieldset')) {
    const lg = f.querySelector(':scope > legend'), first = lg && lg.nextElementSibling;
    if (!shown(first)) continue;
    seen.rhythm++;
    if (Math.abs(space(lg, first) - above.item) > 0.5) out.rhythm.push(`${ck.id(first)} sits ${space(lg, first).toFixed(1)}px under the legend '${lg.textContent.trim()}', not space-3 (${above.item}px)`);
  }
  for (const n of document.querySelectorAll('.ws-note')) {
    const g = n.previousElementSibling;
    if (!g || !shown(n) || !g.matches('.ws-choice, .ws-gallery, .ws-map, .ws-sides, .ws-label, .ws-actions, .ws-summary, .ws-stepper')) continue;
    seen.rhythm++;
    if (Math.abs(space(g, n) - above.note) > 0.5) out.rhythm.push(`the note '${n.textContent.trim().slice(0, 24)}' sits ${space(g, n).toFixed(1)}px under its ${ck.cls(g)}, not space-1 (${above.note}px)`);
  }
  for (const d of document.querySelectorAll('dialog.ws-dialog')) {
    seen.dialogs++;
    const was = d.open; d.close(); d.showModal();
    const r = d.getBoundingClientRect(), vw = de.clientWidth, back = getComputedStyle(d, '::backdrop').backgroundColor;
    if (r.left < gap - 0.5 || r.right > vw - gap + 0.5) out.dialog.push(`the open dialog, at ${at(r)}, runs to the screen's edge; it keeps space-4 (${gap}px) from each side`);
    if (back !== scrim) out.dialog.push(`the backdrop behind the open dialog is ${back}, not the scrim (${scrim})`);
    d.close(); if (was) d.show();
  }
  return { out, seen };
}"""

# In the page: swap each control's label for capital H's, one for one and keeping the spaces, so
# in a monospace face nothing moves (a shorter label would change the layout being checked).
PROBE_JS = """([sel]) => [...document.querySelectorAll(sel)].flatMap((el) => {
  const texts = ck.texts(el);
  if (!texts.length || !ck.shown(el)) return [];
  const label = el.textContent.trim();
  texts.forEach((n) => { n.data = n.data.replace(/\\S/g, 'H'); });
  el.dataset.probe = label;
  return [{ cls: ck.cls(el), label }];
})"""

# In the page: focus each control in the sidebar, as a keyboard user would, down the page with Tab and
# back up with Shift+Tab, and say which end up off the screen or under something else (the pinned
# stage); then put the page back. Going down, the browser scrolls a field up from the bottom, where
# nothing is pinned; only going back up does it land under the stage, unless scroll-padding keeps it out.
FOCUS_JS = """() => {
  const out = new Set(), all = [...document.querySelectorAll('.ws-side :is(button, input, select, textarea, a[href], summary)')]
    .filter(ck.shown);
  for (const el of [...all, ...all.slice().reverse()]) {
    el.focus();
    // Then into view, as Chromium's focus() and every engine's Tab key bring it (D40): Playwright's WebKit
    // does not scroll on focus() at all, and Firefox's leaves a control partly in sight where it is
    // (measured). Nearest, inside scroll-padding, as Chromium does; where Chromium has already scrolled,
    // nothing moves. What the stylesheet decides, scroll-padding, is still measured.
    el.scrollIntoView({ block: 'nearest', inline: 'nearest' });
    const r = el.getClientRects()[0], x = (r.left + r.right) / 2, y = (r.top + r.bottom) / 2;   // a wrapped link: its first line
    const own = el.closest('label'), name = (own || el).textContent.trim().slice(0, 30) || el.value || el.localName;
    if (y < 0 || y > innerHeight) { out.add(`'${name}' is off the screen when focused`); continue; }
    const hit = document.elementFromPoint(x, y);
    // Not ck.id: an SVG child of the drawing reads 'rect.[object' here, and its message is a control's (D44)
    if (hit && !el.contains(hit) && !(own && own.contains(hit))) out.add(`'${name}' is under ${hit.localName}.${String(hit.className).split(' ')[0]} when focused`);
  }
  document.activeElement && document.activeElement.blur(); scrollTo(0, 0);
  return { out: [...out], n: all.length };
}"""

# In the page: the lines the Workbench README gives a tool's script, run as a tool runs them; then open
# View… as a user does, pick a view not chosen, and say if the menu stays open over the plan bar (D42).
# The preview has no script of its own, so these lines are the only proof the README's advice works.
VIEW_CLOSE = re.search(r"```js\n(.*?)```", (root / "components/Workbench/README.md").read_text(encoding="utf-8"), re.S)
# Likewise the lines the Stepper README gives a tool's script, which move a value by its step (D56)
STEPPER_README = root / "components/Stepper/README.md"
STEP_LINES = re.search(r"```js\n(.*?)```", STEPPER_README.read_text(encoding="utf-8") if STEPPER_README.is_file() else "", re.S)
CLOSE_JS = """([lines]) => {
  const more = document.querySelector('.ws-stage__view .ws-stage__more');   // by class: the checks before this one rewrite labels
  if (!more || !more.getClientRects().length) return { n: 0, out: [] };   // a wide screen: the menu is laid out in place
  const menu = document.getElementById(more.getAttribute('popovertarget'));
  try { new Function(lines)(); } catch (e) { return { n: 1, out: [`the Workbench README's lines for closing View… fail: ${e.message}`] }; }
  more.click();
  const pick = menu && [...menu.querySelectorAll('.ws-stage__views .ws-choice__input')].find((i) => !i.checked);
  if (!menu || !menu.matches(':popover-open') || !pick) return { n: 1, out: ['View… does not open a menu with a view to pick'] };
  pick.click();
  const open = menu.matches(':popover-open');
  if (open) menu.hidePopover();
  return { n: 1, out: open ? [`picking '${pick.closest('label').textContent.trim()}' leaves the View… menu open; the Workbench README's lines for a tool's script close it (D42)`] : [] };
}"""
# Likewise the lines the Header README gives a tool's script, which close More… when an action in it is
# picked, so what it does shows at once (D87); then open More… and pick each action in turn
MORE_CLOSE = re.search(r"```js\n(.*?)```", (root / "components/Header/README.md").read_text(encoding="utf-8"), re.S)
PICK_JS = """([lines]) => {
  const more = document.querySelector('.ws-header__more');   // by class: the checks before this one rewrite labels
  if (!more || !more.getClientRects().length) return { n: 0, out: [] };   // a wide screen: the actions are in the header's row
  const menu = document.getElementById(more.getAttribute('popovertarget')), out = [];
  try { new Function(lines)(); } catch (e) { return { n: 1, out: [`the Header README's lines for closing More… fail: ${e.message}`] }; }
  const items = menu ? [...menu.querySelectorAll('button')] : [], name = (b) => (b.dataset.probe || b.textContent).replace(/[\\ue000-\\uf8ff]/g, '').trim();
  for (const b of items) {
    more.click();
    if (!menu.matches(':popover-open')) return { n: 1, out: ['More… does not open a menu with an action to pick'] };
    b.click();
    if (menu.matches(':popover-open')) { menu.hidePopover(); out.push(`picking '${name(b)}' leaves the More… menu open; the Header README's lines for a tool's script close it (D87)`); }
  }
  return { n: items.length, out };
}"""

# In the page, before the labels are rewritten: what each Stepper is made of, and where its buttons sit (D56).
STEPPER_JS = """() => {
  const out = [], controlH = ck.controlH();
  const rows = [...document.querySelectorAll('.ws-stepper')];
  for (const row of rows) {
    const kids = [...row.children], f = kids[0], label = f && f.labels && f.labels[0];
    const name = ck.words(label), said = `'${name || 'a Stepper'}'`;
    if (!f || !f.matches('input.ws-input') || kids.length !== 3 || !kids.slice(1).every((b) => b.matches('button.ws-btn.ws-stepper__btn[type=button]'))) {
      out.push(`${said} is not its field and two buttons after it (input.ws-input, then two button.ws-btn.ws-stepper__btn, type="button")`); continue;
    }
    const [down, up] = kids.slice(1), word = name.replace(/\\s*\\([^)]*\\)$/, '');
    if (!label) out.push('the field of a Stepper has no label; name it with a label.ws-label for its id');
    else if ([...f.labels].some((l) => l.contains(down) || l.contains(up))) out.push(`the buttons of ${said} are inside its label, so their names join the field's; the label names the field by its id (for=)`);
    if (f.inputMode !== 'decimal' && f.type !== 'number') out.push(`the field of ${said} is not inputmode="decimal"; the arrows reach what its keypad cannot`);
    if (!(Number(f.dataset.step) > 0)) out.push(`the field of ${said} has no data-step, a number above 0, for a press to move by`);
    for (const [b, text, first] of [[down, '↓', 'Smaller'], [up, '↑', 'Larger']]) {
      const r = b.getBoundingClientRect(), q = f.getBoundingClientRect(), named = b.getAttribute('aria-label') || '';
      if (b.textContent.trim() !== text) out.push(`the ${first.toLowerCase()} button of ${said} reads '${b.textContent.trim()}', not ${text}`);
      if (named.toLowerCase() !== `${first} ${word}`.toLowerCase()) out.push(`'${text}' in ${said} is named '${named}', not '${first} ${word.toLowerCase()}' (aria-label)`);
      if (r.width < controlH - 0.5) out.push(`'${text}' in ${said} is ${r.width.toFixed(1)}px wide, under control-h (${controlH}px); on a touch screen a target is control-h each way`);
      if (Math.abs(r.top - q.top) > 0.5 || Math.abs(r.bottom - q.bottom) > 0.5 || r.left < q.right - 0.5)
        out.push(`'${text}' in ${said}, at ${r.left.toFixed(1)},${r.top.toFixed(1)} to ${r.bottom.toFixed(1)}px, does not line up beside its field, at ${q.top.toFixed(1)} to ${q.bottom.toFixed(1)}px, ending at ${q.right.toFixed(1)}`);
    }
  }
  return { out, n: rows.length };
}"""

# In the page, before the labels are rewritten: an icon alone in a button, and what each help toggle is and
# where it sits (D94). An icon never stands alone but in a help toggle, the "i" beside a label that shows and
# hides its help: it repeats beside every field, where a word would repeat a dozen times.
HELP_JS = """() => {
  const out = [], controlH = ck.controlH(), onShow = (el) => ck.texts(el).filter((n) => !n.parentElement.closest('.ws-sr'));
  let buttons = 0;
  for (const b of document.querySelectorAll('button, [role=button], .ws-btn')) {
    if (!b.querySelector('.ws-ic')) continue;
    buttons++;
    if (!onShow(b).length && !b.matches('.ws-help-toggle'))
      out.push(`${ck.cls(b) || b.localName} '${b.getAttribute('aria-label') || ''}' shows its icon alone; an icon sits beside a text label, but in a help toggle (D94)`);
  }
  const toggles = [...document.querySelectorAll('.ws-help-toggle')];
  for (const t of toggles) {
    const row = t.parentElement, legend = !!row && row.matches('legend');
    const words = row && row.matches('.ws-label-row') ? row.querySelector(legend ? ':scope > span[id]' : ':scope > .ws-label') : null;
    const name = (words ? words.textContent : '').replace(/\\s+/g, ' ').trim(), said = `'${name || t.getAttribute('aria-label') || 'a help toggle'}'`;
    if (!t.matches('button.ws-btn.ws-btn--quiet[type=button]')) out.push(`the help toggle of ${said} is not a quiet Button (button.ws-btn.ws-btn--quiet, type="button")`);
    const ics = t.querySelectorAll('.ws-ic');
    if (ics.length !== 1 || ics[0].textContent !== '\\uea74' || t.textContent.trim() !== '\\uea74')
      out.push(`the help toggle of ${said} holds '${t.textContent.trim()}'; it holds one icon, Codicons' info (U+EA74), and nothing else`);
    else if (ics[0].getAttribute('aria-hidden') !== 'true') out.push(`the icon of the help toggle of ${said} is not aria-hidden; the toggle's name is its aria-label`);
    if (t.closest('label')) { out.push(`the help toggle of ${said} is inside a label, so its name joins the field's; it sits beside the label`); continue; }
    if (!words || row.children.length !== 2 || row.firstElementChild !== words) {
      out.push(`the help toggle ${said} is not in a .ws-label-row after its label, a label.ws-label or a legend's words in a span with an id, and nothing else`); continue;
    }
    const word = name.replace(/\\s*\\([^)]*\\)$/, ''), named = t.getAttribute('aria-label') || '';
    if (named.toLowerCase() !== `about ${word}`.toLowerCase()) out.push(`the help toggle of ${said} is named '${named}', not 'About ${word.toLowerCase()}' (aria-label, the label without its unit)`);
    const target = legend ? row.closest('fieldset') : words.control;
    if (legend && target && target.getAttribute('aria-labelledby') !== words.id)
      out.push(`the fieldset of ${said} is not named by its legend's words alone (aria-labelledby="${words.id}"), so its name takes the toggle's too`);
    const open = t.getAttribute('aria-expanded'), help = document.getElementById(t.getAttribute('aria-controls') || '');
    if (!['true', 'false'].includes(open)) out.push(`the help toggle of ${said} has no aria-expanded; it says whether the help shows`);
    if (!help || !help.matches('.ws-note')) out.push(`the help toggle of ${said} names no help in aria-controls (a .ws-note, by its id)`);
    else {
      if (help.hidden !== (open !== 'true')) out.push(`the help of ${said} is ${help.hidden ? 'hidden' : 'shown'} while its toggle's aria-expanded is ${open}`);
      if (!target || !(target.getAttribute('aria-describedby') || '').split(/\\s+/).includes(help.id))
        out.push(`the help of ${said} is not in its ${legend ? 'fieldset' : 'field'}'s aria-describedby; folded away, it is still read with it`);
    }
    const r = t.getBoundingClientRect(), rr = row.getBoundingClientRect(), wr = words.getBoundingClientRect();
    if (r.width < controlH - 0.5 || Math.abs(r.width - r.height) > 0.5)
      out.push(`the help toggle of ${said} is ${r.width.toFixed(1)} x ${r.height.toFixed(1)}px; it is a control-h square (${controlH}px), a touch target each way`);
    if (rr.height > wr.height + 0.5)
      out.push(`the row of ${said} is ${rr.height.toFixed(1)}px tall, its label ${wr.height.toFixed(1)}px; the help toggle is pulled into the label's line (control-pad-y), so the row grows no taller`);
  }
  return { out, n: toggles.length, buttons };
}"""
# Likewise the lines the Help README gives a tool's script, which show and hide a help when its toggle is
# pressed (D94): two presses on each toggle, from where the page left it and back
HELP_README = root / "components/Help/README.md"
HELP_LINES = re.search(r"```js\n(.*?)```", HELP_README.read_text(encoding="utf-8") if HELP_README.is_file() else "", re.S)
HELP_PRESS_JS = """([lines]) => {
  const toggles = [...document.querySelectorAll('.ws-help-toggle')], out = [];
  if (!toggles.length) return { n: 0, out };
  try { new Function(lines)(); } catch (e) { return { n: 1, out: [`the Help README's lines fail: ${e.message}`] }; }
  let n = 0;
  for (const t of toggles) {
    const help = document.getElementById(t.getAttribute('aria-controls') || ''), row = t.parentElement, said = `'${t.getAttribute('aria-label')}'`;
    if (!help) continue;   // HELP_JS says so
    const was = t.getAttribute('aria-expanded') === 'true';
    for (const want of [!was, was]) {
      t.click(); n++;
      const now = t.getAttribute('aria-expanded');
      if ((now === 'true') !== want) out.push(`a press on ${said} leaves aria-expanded ${now}; the Help README's lines flip it`);
      if (ck.shown(help) !== want) { out.push(`a press on ${said} ${want ? 'does not show' : 'does not hide'} its help`); continue; }
      const label = row.querySelector('label'), under = (label && label.control) || row;
      if (want && help.getBoundingClientRect().top < under.getBoundingClientRect().bottom - 0.5)
        out.push(`the help of ${said} shows above the bottom of its ${label ? 'field' : 'legend'}; it shows where it was, under it`);
    }
  }
  return { n, out };
}"""

# In the page: each busy ring (D95), its view marked aria-busy and back, as a tool marks it while a part is
# rebuilt. What it shows at once is read in the same task as the marking, so no time passes; then it is
# waited for, polled, never slept on. The timings are tokens.css's, in seconds.
BUSY = tuple(float(SPACE.get(k, "0s").rstrip("s")) for k in ("busy-delay", "busy-fade"))
BUSY_JS = """async ([delay, fade, reduce]) => {
  const out = [], cs = (e) => getComputedStyle(e), faded = parseFloat(cs(document.documentElement).getPropertyValue('--opacity-disabled'));
  let n = 0;
  for (const b of document.querySelectorAll('.ws-busy')) {
    const view = b.parentElement, chip = b.firstElementChild, ring = chip && chip.firstElementChild;
    if (!view || !view.matches('.ws-stage__view') || !chip || !chip.matches('.ws-busy__chip') || !ring || !ring.matches('.ws-busy__ring')) {
      out.push('a busy ring is not .ws-busy > .ws-busy__chip > .ws-busy__ring in a stage view'); continue;
    }
    n++;
    if (b.getAttribute('aria-hidden') !== 'true') out.push('the busy ring is not aria-hidden; it is for the eye, and the status line says it in words');
    const drawing = view.querySelector(':scope > :is(canvas, svg)'), message = view.querySelector(':scope > .ws-stage__message');
    const shown = () => cs(b).visibility === 'visible' && cs(b).opacity === '1', dim = () => (drawing ? parseFloat(cs(drawing).opacity) : 1);
    const rest = (when) => {
      if (cs(b).visibility !== 'hidden') out.push(`${when}, the busy ring shows; it shows only while its view is aria-busy`);
      if (cs(ring).animationName !== 'none') out.push(`${when}, the busy ring turns; on a page at rest nothing turns`);
      if (dim() !== 1) out.push(`${when}, the drawing is dimmed to ${dim()}`);
    };
    view.scrollIntoView({ block: 'center' });
    rest('at rest');
    view.setAttribute('aria-busy', 'true');
    if (cs(b).visibility !== 'hidden' || parseFloat(cs(b).opacity) > 0) out.push(`marked busy, the busy ring shows at once; it waits busy-delay (${delay}s), so a quick rebuild never flickers`);
    if (dim() !== 1) out.push(`marked busy, the drawing dims at once; it waits busy-delay (${delay}s), as the ring does`);
    const until = performance.now() + (delay + fade + 3) * 1000;
    while (!shown() && performance.now() < until) await new Promise((done) => setTimeout(done, 50));
    if (!shown()) out.push(`marked busy, the busy ring does not show within ${(delay + fade + 3).toFixed(2)}s`);
    else {
      await ck.frames();
      const r = ring.getBoundingClientRect(), c = chip.getBoundingClientRect(), v = view.getBoundingClientRect(), h = ck.controlH();
      const w = ring.offsetWidth, z = ring.offsetHeight;   // its own size: turned, its bounding box is the turned square's
      if (Math.abs(w - h) > 0.5 || Math.abs(z - h) > 0.5) out.push(`the busy ring is ${w} x ${z}px; it is control-h across (${h}px)`);
      const dx = (c.left + c.right - v.left - v.right) / 2, dy = (c.top + c.bottom - v.top - v.bottom) / 2;
      if (Math.abs(dx) > 1 || Math.abs(dy) > 1) out.push(`the busy ring sits ${dx.toFixed(1)}px across and ${dy.toFixed(1)}px down from its view's centre; it is centred over the part`);
      if (cs(chip).backgroundColor !== ck.token('--surface-raised')) out.push(`the busy ring's chip is ${cs(chip).backgroundColor}, not surface-raised`);
      const hit = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2);
      if (drawing && hit !== drawing && !drawing.contains(hit)) out.push(`a press on the busy ring lands on ${hit ? ck.id(hit) : 'nothing'}, not the drawing; a drag goes through it`);
      if (drawing && Math.abs(dim() - faded) > 0.01) out.push(`marked busy, the drawing is at opacity ${dim()}, not opacity-disabled (${faded})`);
      if (message && cs(message).visibility !== 'hidden') out.push('marked busy, the stage message shows under the ring; what it says is not true while a part is made');
      const a = cs(ring);
      if (reduce) { if (a.animationName !== 'none') out.push('with reduced motion, the busy ring turns; it shows and does not turn'); }
      else if (a.animationName === 'none') out.push('marked busy, the busy ring does not turn');
      else {
        if (!/^steps\\(12\\b/.test(a.animationTimingFunction))
          out.push(`the busy ring turns ${a.animationTimingFunction}, not in twelve steps (steps(12)); turning smoothly, a page drawn in software draws a frame every 60th of a second (D95)`);
        if (parseFloat(a.animationDelay) < delay - 0.001) out.push(`the busy ring turns ${a.animationDelay} after it is marked, before it shows; it waits busy-delay (${delay}s) too`);
      }
    }
    view.removeAttribute('aria-busy');
    rest('once its view is no longer busy');
  }
  return { out, n };
}"""

# In the page: what in the sidebar's controls reaches past their padding, the outermost of each (D98). The
# least sidebar is half of breakpoint-side-min, as side by side makes it on the narrowest screen that goes so.
SIDEBAR_W = rem_px("breakpoint-side-min") / 2
SIDEBAR_JS = """([w]) => {
  // A preview's .ws-text is the card's page, with its own padding: in a sidebar a tool puts the component itself
  const c = document.querySelector('.ws-controls');
  for (const t of c.querySelectorAll('.ws-text')) t.replaceWith(...t.childNodes);
  const b = c.getBoundingClientRect(), cs = getComputedStyle(c);
  const left = b.left + parseFloat(cs.paddingLeft), right = b.right - parseFloat(cs.paddingRight), out = [], seen = [];
  for (const e of c.querySelectorAll('*')) {
    const r = e.getBoundingClientRect();
    if (!r.width || (r.right <= right + 0.5 && r.left >= left - 0.5) || seen.some((s) => s.contains(e))) continue;
    seen.push(e);
    out.push(`${ck.id(e)} reaches ${Math.max(r.right - right, left - r.left).toFixed(1)}px past the padding of a sidebar ${w}px wide, the least side by side (D98); what a tool puts in the sidebar fits it`);
  }
  return out;
}"""

# In the page: what each select is made of, and its chevron as the stylesheet gives it (D69). The geometry
# is measured on the pixels afterwards (chevron_spots).
SELECT_JS = """([families]) => {
  const out = [], spots = [], all = [...document.querySelectorAll('select')];
  const first = (f) => f.split(',')[0].trim().replace(/^["']|["']$/g, '');
  all.forEach((s, i) => {
    if (!ck.shown(s)) return;
    const l = s.labels && s.labels[0];
    const said = `'${ck.words(l) || s.name || 'a select'}'`;
    if (!s.matches('.ws-select > select.ws-input:only-child')) { out.push(`${said} is not a select.ws-input alone in a span.ws-select, which draws its chevron (Select)`); return; }
    if (!l) out.push(`${said} has no label; wrap its label text and its span.ws-select in one label.ws-label`);
    const a = getComputedStyle(s.parentElement, '::after'), f = getComputedStyle(s);
    if (f.appearance !== 'none') out.push(`${said} keeps the browser's own arrow beside its chevron (appearance ${f.appearance}, not none)`);
    const m = a.content.match(/^"(.)"\\s*\\/\\s*""$/u);
    if (!m) out.push(`the chevron of ${said} is ${a.content}, not one glyph with empty alternative text ("\\\\eab4" / ""), which a screen reader skips`);
    if (!families.includes(first(a.fontFamily))) out.push(`the chevron of ${said} is set in ${first(a.fontFamily)}, not in the system's font`);
    if (a.color !== f.color) out.push(`the chevron of ${said} is ${a.color}, not the select's text colour, ${f.color}`);
    spots.push({ i, said, cp: m ? m[1].codePointAt(0) : null });
  });
  return { out, spots, n: all.length };
}"""
# In the page: show or hide every chevron, scroll select i into view, unfocused, and say where it is, so
# the screenshots with and without the chevrons can be compared pixel for pixel. With look false, only
# where select i is now, neither scrolled nor waited for: whether it moved since it was read.
CHEVRON_JS = """async ([i, hide, look]) => {
  let st = document.getElementById('ws-check-hide');
  if (hide && !st) { st = document.createElement('style'); st.id = 'ws-check-hide'; st.textContent = '.ws-select::after{visibility:hidden !important}'; document.head.append(st); }
  if (!hide && st) st.remove();
  const s = document.querySelectorAll('select')[i];
  if (!look) { const r = s.getBoundingClientRect(); return { at: [r.left, r.top] }; }
  if (document.activeElement === s) s.blur();
  s.scrollIntoView({ block: 'center', inline: 'center' });
  await ck.frames();
  const r = s.getBoundingClientRect(), f = getComputedStyle(s);
  return { at: [r.left, r.top], box: [r.left, r.top, r.width, r.height], text: r.right - parseFloat(f.borderRightWidth) - parseFloat(f.paddingRight) };
}"""
HIT_JS = """([x, y, i]) => { const e = document.elementFromPoint(x, y), s = document.querySelectorAll('select')[i];
  return e === s ? '' : e ? ck.id(e) : 'nothing'; }"""
INK_MIN = 4             # device px: the fewest a chevron's glyph changes when it is hidden (it changes about 60)

def chevron_spots(page, sel, forced: bool = False):
    """Check 35 on the page: SELECT_JS's parts, the font, and each chevron where it is drawn. Returns what
    is wrong and how many chevrons were measured."""
    out, n, scheme = [], 0, "in forced colours, " if forced else ""
    for spot in sel["spots"]:
        said = spot["said"]
        if spot["cp"] is not None and spot["cp"] not in FONT_CPS:
            out.append(f"{scheme}the chevron of {said} is U+{spot['cp']:04X}, which the system's font does not hold; the browser draws it from another font, or as a box")
        def attempt():   # the chevrons shown, then hidden, then shown again for the checks after
            a = page.evaluate(CHEVRON_JS, [spot["i"], False, True]); x, y, w, h = a["box"]
            clip = dict(x=x, y=y, width=w, height=h)
            shown = page.screenshot(clip=clip)
            b = page.evaluate(CHEVRON_JS, [spot["i"], True, True]); hidden = page.screenshot(clip=clip)
            c = page.evaluate(CHEVRON_JS, [spot["i"], False, False])
            return [a["at"], b["at"], c["at"]], (a, shown, hidden)
        a, shown, hidden = steady(attempt)
        x, y = a["box"][:2]
        n += 1
        d = ImageChops.difference(Image.open(io.BytesIO(shown)).convert("RGB"), Image.open(io.BytesIO(hidden)).convert("RGB"))
        mask = d.point(lambda v: 255 if v > 32 else 0).convert("L").point(lambda v: 255 if v else 0)
        ink = sum(1 for v in mask.getdata() if v)
        box = mask.getbbox()
        if ink < INK_MIN or not box:
            out.append(f"{scheme}the chevron of {said} draws nothing on the screen ({ink} pixels change when it is hidden): something is drawn over it, or it is blank")
            continue
        left, top, right, bottom = (x + box[0] / DPR, y + box[1] / DPR, x + box[2] / DPR, y + box[3] / DPR)
        if left < a["text"] - 0.5:
            out.append(f"{scheme}the chevron of {said}, drawn from {left:.1f} to {right:.1f}px, lies over the select's text, which runs to {a['text']:.1f}px; the select keeps its end free (padding-inline-end)")
        hit = page.evaluate(HIT_JS, [(left + right) / 2, (top + bottom) / 2, spot["i"]])
        if hit:
            out.append(f"{scheme}the chevron of {said} takes the press: at its centre a press lands on {hit}, not on the select (pointer-events)")
    return out, n

# In the page: the lines the Stepper README gives a tool's script, run as a tool runs them, and a way in
# for the check: one op on Stepper i (set its field as typing does, and then press a button or focus
# the field, in one trip; or only read it), then what it shows. The labels are H's by now, so the buttons are found by their class and order.
STEP_SETUP_JS = """([lines]) => {
  const rows = [...document.querySelectorAll('.ws-stepper')];
  if (!rows.length) return { rows: [] };
  try { new Function(lines)(); } catch (e) { return { error: e.message, rows: [] }; }
  return { rows: rows.map((row) => {
    const f = row.querySelector('.ws-input'), d = f.dataset;
    f.__inputs = 0; f.addEventListener('input', () => { f.__inputs++; });
    return { label: ck.words(f.labels && f.labels[0]), step: d.step ?? '', min: d.min ?? '', max: d.max ?? '', onStep: 'onStep' in d };
  }) };
}"""
STEP_JS = """([i, op, value, type, sign]) => {
  const row = document.querySelectorAll('.ws-stepper')[i], f = row.querySelector('.ws-input'), [down, up] = row.querySelectorAll('.ws-stepper__btn');
  if (f.type !== type) f.type = type;
  if (op.startsWith('set')) { f.value = value; f.dispatchEvent(new Event('input', { bubbles: true })); f.__inputs = 0; }   // set, set+click, set+focus
  if (op === 'set+click') (sign > 0 ? up : down).click();
  else if (op === 'set+focus') f.focus({ preventScroll: true });
  return { value: f.value, inputs: f.__inputs, down: down.getAttribute('aria-disabled'), up: up.getAttribute('aria-disabled'),
           focused: document.activeElement === f, appearance: getComputedStyle(f).appearance };
}"""

def step_g(v):
    return f"{v:g}"

def step_decimals(t):
    """The decimals a number written as text has."""
    return len(t.split(".")[1]) if "." in t else 0

def step_limits(s, name, out):
    """A Stepper's (step, min, max), or None when it has none to press by: not a number (said in out), or no step above 0 (check 33 says so)."""
    try:
        step = float(s["step"])
        lo = float(s["min"]) if s["min"] else -math.inf
        hi = float(s["max"]) if s["max"] else math.inf
    except ValueError:
        out.append(f"'{name}' has a data-step, data-min or data-max that is not a number"); return None
    return (step, lo, hi) if step > 0 else None

class StepRow:
    """One Stepper the check presses (D56): its limits, what a press should give, and what is wrong with
    the presses made, which goes to out."""
    def __init__(self, page, i, s, name, out, limits):
        self.page, self.i, self.s, self.name, self.out = page, i, s, name, out
        self.step, self.lo, self.hi = limits
        self.places = step_decimals(s["step"])
        self.base = self.lo if math.isfinite(self.lo) else 0.0

    def want(self, v, sign, typed):
        """What a press from v gives: nothing at its limit; else a step, onto the steps where it keeps
        to them, as many decimals as the step or the value typed has (no more: 0.1 + 0.2 is 0.3)."""
        if (sign > 0 and v >= self.hi) or (sign < 0 and v <= self.lo):
            return v
        q = (v - self.base) / self.step
        nxt = self.base + ((math.floor(q + 1e-9) + 1) if sign > 0 else (math.ceil(q - 1e-9) - 1)) * self.step if self.s["onStep"] else v + sign * self.step
        return round(min(self.hi, max(self.lo, nxt)), max(self.places, step_decimals(typed)))

    def send(self, text, sign, how, kind):
        """Type text into the field, then press: '↑'/'↓' or ArrowUp/ArrowDown. The field as it reads
        afterwards and the key's name, or None when the field takes no focus (said in out)."""
        if how == "button":
            return self.page.evaluate(STEP_JS, [self.i, "set+click", text, kind, sign]), ("'↑'" if sign > 0 else "'↓'")
        r = self.page.evaluate(STEP_JS, [self.i, "set+focus", text, kind])
        if not r["focused"]:
            self.out.append(f"the field of '{self.name}' does not take focus"); return None
        self.page.keyboard.press("ArrowUp" if sign > 0 else "ArrowDown")
        r = self.page.evaluate(STEP_JS, [self.i, "read", None, kind])
        return r, ("ArrowUp" if sign > 0 else "ArrowDown")

    def wrong_move(self, what, text, frm, exp, got, r, sign):
        """What is wrong with a press that did not give what it should."""
        g, lo, hi = step_g, self.lo, self.hi
        q = (frm - self.base) / self.step
        if exp < 0 <= frm and not got < 0:
            return f"{what} from {text} gives {r['value']}; a value below zero, down to {g(lo)}, is reached this way, as the decimal keypad has no minus sign"
        if got > hi + 1e-9 or got < lo - 1e-9:
            return f"{what} goes past its limit: {text} to {r['value']}, where it stops at {g(hi if sign > 0 else lo)}"
        if "," in text:
            return f"{what} moves '{text}', a decimal comma, to {r['value']}, not to {g(exp)}"
        if self.s["onStep"] and abs(q - round(q)) > 1e-9:
            return f"{what} moves {text} to {r['value']}, not onto its steps, {g(exp)} (data-on-step, counted from {g(self.base)})"
        return f"{what} moves {text} to {r['value']}, not to {g(exp)}, a step of {g(self.step)}"

    def check_marks(self, got, r):
        """At a limit the button says so (aria-disabled), and only there."""
        g, lo, hi, name = step_g, self.lo, self.hi, self.name
        for b, at, lim, mark in (("'↓'", got <= lo, "min", r["down"]), ("'↑'", got >= hi, "max", r["up"])):
            if at and mark != "true":
                self.out.append(f"at its {lim}, {g(got)}, {b} in '{name}' does not say so: aria-disabled is {mark}; a button at a limit says so and keeps its focus")
            elif not at and mark == "true":
                self.out.append(f"{b} in '{name}' says it is at a limit (aria-disabled) at {g(got)}, between {g(lo)} and {g(hi)}")

    def check_moved(self, what, text, frm, exp, got, r):
        """A press that gave what it should: one input event if it moved, none if not, and the marks."""
        moved = abs(exp - frm) > 1e-12
        if r["inputs"] != (1 if moved else 0):
            self.out.append(f"{what} from {text} fires {r['inputs']} input events; " + ("one per change, so the tool updates the part" if moved else "none at a limit, as nothing changed"))
        self.check_marks(got, r)

    def press(self, text, sign, how, kind: str = "text"):
        """Type text into the field, then press. Says what went wrong; the value reached, or None."""
        sent = self.send(text, sign, how, kind)
        if sent is None:
            return None
        r, key = sent
        frm = float(text.replace(",", "."))
        exp = self.want(frm, sign, text.replace(",", "."))
        try:
            got = float(r["value"].replace(",", ".")) if r["value"].strip() else math.nan
        except ValueError:
            got = math.nan
        what = f"{key} in '{self.name}'" + (" as a type=number field" if kind == "number" else "")
        if not abs(got - exp) < 1e-9:
            self.out.append(self.wrong_move(what, text, frm, exp, got, r, sign))
            return got
        self.check_moved(what, text, frm, exp, got, r)
        return got

    def press_steps(self, v0, half):
        for how in ("button", "key"):
            for sign in (1, -1):
                self.press(step_g(v0), sign, how)                          # a step either way
        for sign in (1, -1):
            self.press(half(v0 + self.step / 2), sign, "button")           # from between two steps

    def press_limits(self, half):
        g = step_g
        for lim, sign in ((self.hi, 1), (self.lo, -1)):
            if math.isfinite(lim):
                self.press(half(lim - sign * self.step / 2), sign, "button")   # half a step short: stops at the limit
                self.press(g(lim), sign, "button")                    # at the limit: nothing moves
                self.press(g(lim), sign, "key")

    def press_below_zero(self):
        """1 when a press reached below zero from 0, by the button and by the key; else 0."""
        if self.lo >= 0:
            return 0
        reached = [self.press("0", -1, how) for how in ("button", "key")]
        return int(all(v is not None and v < 0 for v in reached))

    def press_other_ways(self, v0):
        g = step_g
        if self.places:
            self.press(g(v0).replace(".", ",") if "." in g(v0) else g(v0) + ",0", 1, "button")   # "," is a decimal point (Field)
        for sign in (1, -1):
            self.press(g(v0), sign, "key", "number")                  # the browser steps a number field itself, unless stopped
        r = self.page.evaluate(STEP_JS, [self.i, "read", None, "number"])
        if r["appearance"] != "textfield":
            self.out.append(f"a type=number field in '{self.name}' keeps the browser's spin buttons beside the arrows (appearance {r['appearance']}, not textfield)")
        self.page.evaluate(STEP_JS, [self.i, "set", g(v0), "text"])

    def run(self):
        """Press every way a Stepper is pressed; 1 when it reached below zero, else 0."""
        lo, hi, step = self.lo, self.hi, self.step
        v0 = round(self.base + (math.floor((hi - lo) / step / 2) * step if math.isfinite(lo) and math.isfinite(hi) else step), self.places)
        half = lambda v: f"{round(v, self.places + 2):g}"
        self.press_steps(v0, half)
        self.press_limits(half)
        below = self.press_below_zero()
        self.press_other_ways(v0)
        return below

def stepper_presses(page, lines):
    """Run the Stepper README's lines on the page and press every Stepper's arrows and keys (D56).
    Returns what is wrong, how many Steppers were pressed, and how many reached below zero."""
    setup = page.evaluate(STEP_SETUP_JS, [lines])
    if setup.get("error"):
        return [f"the Stepper README's lines fail: {setup['error']}"], 1, 0
    out, below = [], 0
    for i, s in enumerate(setup["rows"]):
        name = s["label"] or f"Stepper {i + 1}"
        if not s["step"]:
            continue   # check 33 says so
        limits = step_limits(s, name, out)
        if limits:
            below += StepRow(page, i, s, name, out, limits).run()
    return out, len(setup["rows"]), below

# In the page, after a scroll and before a screenshot: two frames, so the scroll has been drawn (SPOT_JS
# and MARK_JS wait so); taken at once, under load, the screenshot can miss it. Two frames are not
# always enough: Firefox can move the page a pixel back by itself a few frames after scrollIntoView,
# which puts the control's border inside the scan. So scan() reads the control's place again after
# the screenshot, and scans again if it moved (AT_JS, steady()).
AT_JS = "([sel, i]) => { const r = document.querySelectorAll(sel)[i].getBoundingClientRect(); return [r.left, r.top]; }"

# In the page: scroll one probed control into view and return where to look for its H's
# (viewport px), or why it cannot be looked at: drawn over, or still outside the window.
SPOT_JS = """async ([i]) => {
  const el = document.querySelectorAll('[data-probe]')[i], cs = getComputedStyle(el);
  el.scrollIntoView({ block: 'center', inline: 'center' });
  await ck.frames();   // drawn, before the screenshot
  const r = el.getBoundingClientRect(), texts = ck.texts(el);
  const runs = texts.map((n) => { const g = document.createRange(); g.selectNodeContents(n); const b = g.getBoundingClientRect(); return [b.left, b.right]; });
  const mid = [(runs[0][0] + runs[0][1]) / 2, (r.top + r.bottom) / 2], hit = document.elementFromPoint(...mid);
  // A Choice face sits under its own (transparent) radio input, in the same label: that is not covered.
  const own = el.closest('label'), de = document.documentElement;
  const over = r.left < -0.5 || r.top < -0.5 || r.right > de.clientWidth + 0.5 || r.bottom > de.clientHeight + 0.5
    ? 'lies outside the window, even scrolled to'
    : hit && !el.contains(hit) && !(own && own.contains(hit))
    ? 'is covered by ' + hit.localName + ck.cls(hit).replace(/^(?=.)/, '.') : null;
  let bg = cs.backgroundColor;
  for (let p = el; bg === 'rgba(0, 0, 0, 0)' && p.parentElement; p = p.parentElement) bg = getComputedStyle(p.parentElement).backgroundColor;
  const ic = el.querySelector('.ws-ic'), ib = ck.shown(ic) && ic.getBoundingClientRect();   // its icon, if any (D88)
  return { runs, over, bg: ck.rgba(bg).slice(0, 3), at: [r.left, r.top], icon: ib ? [ib.left, ib.right] : null,
           top: r.top + parseFloat(cs.borderTopWidth), bottom: r.bottom - parseFloat(cs.borderBottomWidth) };
}"""

# In the page: scroll one mark's control into view; where to look (inside the control's border),
# the colours of the mark's box (::before) and of its glyph (::after, or the box's own text), and
# the box's border, which the scan skips.
MARK_JS = """async ([sel, i]) => {
  const el = document.querySelectorAll(sel)[i], cs = getComputedStyle(el), m = getComputedStyle(el, '::before'), a = getComputedStyle(el, '::after');
  el.scrollIntoView({ block: 'center', inline: 'center' });
  await ck.frames();   // drawn, before the screenshot
  const r = el.getBoundingClientRect(), rgb = (c) => ck.rgba(c).slice(0, 3), b = (k) => parseFloat(cs[k]) + 1;
  return { label: el.textContent.trim(), box: rgb(m.backgroundColor), ink: rgb((a.content === 'none' ? m : a).color), edge: parseFloat(m.borderTopWidth), at: [r.left, r.top],
           clip: { x: r.left + b('borderLeftWidth'), y: r.top + b('borderTopWidth'),
                   width: r.width - b('borderLeftWidth') - b('borderRightWidth'), height: r.height - b('borderTopWidth') - b('borderBottomWidth') } };
}"""

# In the page: the states every control shows (D26; WCAG 1.4.1, 2.4.7, 2.4.13). Focused, an action ring at
# least ringMin wide that no box clips; selected (pressed, chosen or current), tinted, ringed, with an
# action border and a bold label (not a PieceMap cell: its bold already says "own fill"); not selected,
# not tinted; disabled, faded; an invalid field outlined in error, and an error message in error.
STATES_JS = """([ringMin]) => {
  const out = [], seen = { rings: 0, selected: 0, disabled: 0 };
  const action = ck.token('--action'), tint = ck.token('--action-tint'), error = ck.token('--error');
  const face = ck.face, shown = ck.shown;
  const name = (el) => `${ck.id(el)} '${((el.localName === 'select' ? el.selectedOptions[0]?.text : face(el).textContent.trim()) || el.value || el.getAttribute('aria-label') || '').slice(0, 24)}'`;   // a select by its chosen option
  for (const el of document.querySelectorAll('button, input, select, textarea, summary, a[href], [tabindex]:not([tabindex="-1"])')) {
    if (!shown(el) || el.disabled) continue;
    seen.rings++; el.focus({ preventScroll: true }); face(el).scrollIntoView({ block: 'center', inline: 'center' });   // not merely scrolled out of a sidebar
    const t = face(el), f = getComputedStyle(t), w = parseFloat(f.outlineWidth), d = parseFloat(f.outlineOffset) + w;
    if (document.activeElement !== el) out.push(`${name(el)} does not take focus`);
    else if (f.outlineStyle !== 'solid' || f.outlineColor !== action || w < ringMin - 0.01)
      out.push(`${name(el)}, focused, has no action ring ${ringMin}px or wider (outline ${f.outlineStyle} ${f.outlineColor} ${f.outlineWidth})`);
    else {
      const r = t.getBoundingClientRect(), ring = { l: r.left - d, t: r.top - d, r: r.right + d, b: r.bottom + d };
      for (let a = t.parentElement; a && a !== document.body; a = a.parentElement) {
        const c = getComputedStyle(a);
        if ((c.overflowX === 'visible' && c.overflowY === 'visible') || c.display === 'contents') continue;   // no box, nothing clipped
        const q = a.getBoundingClientRect(), l = q.left + a.clientLeft, tp = q.top + a.clientTop;
        const cut = [c.overflowX !== 'visible' && (ring.l < l - 0.5 || ring.r > l + a.clientWidth + 0.5) && 'a side',
                     c.overflowY !== 'visible' && (ring.t < tp - 0.5 || ring.b > tp + a.clientHeight + 0.5) && 'the top or bottom'].filter(Boolean);
        if (cut.length) { out.push(`the focus ring of ${name(el)} is cut off at ${cut.join(' and ')} by ${ck.id(a)} (overflow ${c.overflowX} ${c.overflowY})`); break; }
      }
    }
    el.blur();
  }
  const selected = (el) => el.matches('[aria-pressed=true], [aria-current=step]') || (el.matches('.ws-choice__input') && el.checked);
  const marked = (el) => !['none', 'normal'].includes(getComputedStyle(el, '::before').content);   // a PieceMap cell's mark (D47)
  for (const el of document.querySelectorAll('[aria-pressed], [aria-current], .ws-rail__btn, .ws-choice__input')) {
    if (!shown(el)) continue;
    const f = getComputedStyle(face(el)), piece = el.matches('.ws-piece');
    if (selected(el)) {
      seen.selected++;
      const miss = [f.backgroundColor !== tint && 'tint', (f.outlineStyle !== 'solid' || f.outlineColor !== action) && 'ring', f.borderTopColor !== action && 'action border',
                    !piece && parseInt(f.fontWeight) < 700 && 'bold label', piece && !marked(el) && 'mark'].filter(Boolean);
      if (miss.length) out.push(`${name(el)} is selected but has no ${miss.join(', no ')}: selection is tint, ring, action border and bold, or a mark in a PieceMap cell (D26, D47)`);
    } else if (f.backgroundColor === tint) out.push(`${name(el)} is tinted but not selected`);
    else if (piece && marked(el)) out.push(`${name(el)} has a mark but is not selected`);
  }
  // A button that must keep its focus while it cannot be used says so with aria-disabled (a Stepper's at a limit, D56)
  for (const el of document.querySelectorAll('button:disabled, input:disabled, select:disabled, textarea:disabled, [aria-disabled=true]')) {
    if (!shown(el)) continue;
    seen.disabled++;
    let o = 1; for (let a = face(el); a; a = a.parentElement) o *= parseFloat(getComputedStyle(a).opacity);
    if (o > 0.99) out.push(`${name(el)} is disabled but not faded`);
  }
  for (const el of document.querySelectorAll('[aria-invalid=true]')) {
    const f = getComputedStyle(el);
    if (f.borderTopColor !== error || f.outlineStyle !== 'solid' || f.outlineColor !== error) out.push(`the invalid field ${name(el)} is not outlined in error`);
  }
  for (const el of document.querySelectorAll('.ws-error'))
    if (el.textContent.trim() && getComputedStyle(el).color !== error) out.push(`the error '${el.textContent.trim().slice(0, 24)}' is not in error`);
  return { out, seen };
}"""

# In the page: mark each control a pointer can hover, unless selected, for hover_changes. No preview
# shows a disabled Choice (DESIGN: show only what applies), so one unchosen option is disabled for it.
HOVER_MARK_JS = """() => {
  const spare = [...document.querySelectorAll('.ws-choice__input:not(:checked):not(:disabled)')].filter((e) => e.getClientRects().length).pop();
  if (spare) { spare.disabled = true; spare.dataset.spare = ''; }
  const all = [...document.querySelectorAll('.ws-btn, .ws-choice__input, .ws-sides__btn, .ws-tile, .ws-piece, .ws-rail__btn, .ws-summary, .ws-select > .ws-input')]
    .filter((e) => ck.shown(e) && !e.matches('[aria-pressed=true], [aria-current=step], :checked'));
  all.forEach((e, i) => { e.dataset.hv = i; });
  return all.length;
}"""
# A marked control's name, whether it is disabled, and its look: what a hover may change.
LOOK = """(el) => {
  const t = ck.face(el), f = getComputedStyle(t), m = getComputedStyle(t, '::before');
  return { name: `${ck.id(el)} '${((el.localName === 'select' ? el.selectedOptions[0]?.text : '') || t.textContent.trim()).slice(0, 24)}'`, disabled: el.disabled || el.getAttribute('aria-disabled') === 'true',
           look: [f.backgroundColor, f.borderTopColor, f.color, f.filter, f.outlineStyle, f.outlineColor, m.borderTopColor].join(' ') };
}"""
LOOKS_JS = f"() => [...document.querySelectorAll('[data-hv]')].map({LOOK})"   # in document order, as data-hv counts
UNMARK_JS = """() => {
  for (const e of document.querySelectorAll('[data-spare]')) { e.disabled = false; delete e.dataset.spare; }
  for (const e of document.querySelectorAll('[data-hv]')) delete e.dataset.hv;
}"""

# In the page: the contrast of every run of text against what is behind it, as drawn (WCAG 1.4.3):
# 4.5:1, or 3:1 for large text (24px, or 18.66px bold). The background is the element's own and its
# ancestors', composed, so text drawn over a picture is measured against its box, not the picture.
# Left out: text in a faded control (disabled, so inactive, which 1.4.3 exempts), text for assistive
# tech only, the drawings' own SVG text, and icons, which are decoration beside a label. Given a
# selector, only the text inside that element (a Choice input: its face).
TEXT_JS = """([root]) => {
  const rgba = ck.rgba;
  const over = (f, b) => [0, 1, 2].map((i) => f[i] * f[3] + b[i] * (1 - f[3])).concat(1);
  const lum = (c) => { const [r, g, b] = c.slice(0, 3).map((v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
  const hex = (c) => '#' + c.slice(0, 3).map((v) => Math.round(v).toString(16).padStart(2, '0')).join('');
  const top = root ? document.querySelector(root) : document.body;
  const out = new Set(); let n = 0;
  const walk = document.createTreeWalker((top && ck.face(top)) || document.body, NodeFilter.SHOW_TEXT);
  for (let t = walk.nextNode(); t; t = walk.nextNode()) {
    const el = t.parentElement, said = t.data.trim().slice(0, 24);
    if (!t.data.replace(/[\\ue000-\\uf8ff\\s]/g, '') || !ck.shown(el) || el.closest('svg, .ws-sr')) continue;
    let faded = false, unread = null; const layers = [];
    for (let a = el; a; a = a.parentElement) {
      const s = getComputedStyle(a), bg = rgba(s.backgroundColor);
      if (parseFloat(s.opacity) < 1) faded = true;
      if (!bg) { unread = s.backgroundColor; break; }
      if (bg[3] > 0) { layers.push(bg); if (bg[3] >= 1) break; }
    }
    if (faded) continue;
    const s = getComputedStyle(el), fg0 = rgba(s.color);
    if (unread || !fg0) { out.add(`the colours of '${said}' cannot be read (${unread || s.color}); use the tokens' own colours`); continue; }
    const bg = layers.reverse().reduce((b, l) => over(l, b), [255, 255, 255, 1]), fg = over(fg0, bg), r = ratio(fg, bg);
    const size = parseFloat(s.fontSize), need = size >= 24 || (size >= 18.66 && parseInt(s.fontWeight) >= 700) ? 3 : 4.5;
    n++;
    if (r < need - 0.005) out.add(`'${said}' is ${r.toFixed(2)}:1, ${hex(fg)} on ${hex(bg)}; text needs ${need}:1`);
  }
  return { out: [...out], n };
}"""
# In the page, control i hovered: its look and its text's contrast, in one trip (hover_changes).
HOVERED_JS = ("([i]) => { const sel = `[data-hv=\"${i}\"]`;\n"
              "  return { look: (" + LOOK + ")(document.querySelector(sel)).look, text: (" + TEXT_JS + ")([sel]) }; }")

# In the page, in forced colours: each state still looks like itself. Within each group, a chosen
# Choice and an unchosen one, a pressed toggle and one not pressed, and the current, a done and a later
# step are compared by what is drawn: each box's colour as composed over what is behind it, its border
# and outline where they show against it, its weight, and its mark (a radio, a Sides box and tick, a
# PieceMap cell's mark). A Choice's, a Sides toggle's or a PieceMap cell's mark must differ on its own:
# it is what says "chosen" or "on".
FORCED_JS = """() => {
  const rgba = ck.rgba, face = ck.face;
  const over = (f, b) => [0, 1, 2].map((i) => Math.round(f[i] * f[3] + b[i] * (1 - f[3]))).concat(1);
  const behind = (e) => { const l = []; for (let a = e; a; a = a.parentElement) { const c = rgba(getComputedStyle(a).backgroundColor); if (c[3] > 0) { l.push(c); if (c[3] >= 1) break; } }
    return l.reverse().reduce((b, c) => over(c, b), [255, 255, 255, 1]); };
  const edge = (s, side, bg) => { const st = s[side + 'Style'], w = parseFloat(s[side + 'Width']), c = over(rgba(s[side + 'Color']), bg);
    return st === 'none' || st === 'hidden' || !w || c.join() === bg.join() ? 'none' : `${st} ${c}`; };
  const mark = (t, bg) => { const b = getComputedStyle(t, '::before'), a = getComputedStyle(t, '::after');
    const fill = b.content === 'none' ? null : over(rgba(b.backgroundColor), bg);
    return JSON.stringify([fill && fill.join(), fill && edge(b, 'borderTop', fill), a.content === 'none' ? null : [a.content, a.color]]); };
  const look = (el) => { const t = face(el), s = getComputedStyle(t), bg = behind(t);
    return JSON.stringify([bg.join(), edge(s, 'borderTop', bg), edge(s, 'outline', bg), parseInt(s.fontWeight) >= 700, mark(t, bg)]); };
  const name = (el) => `'${face(el).textContent.trim().slice(0, 20)}'`;
  const out = []; let n = 0;
  const differ = (a, b, what, marks) => {
    n++;
    if (look(a) === look(b)) out.push(`${what} ${name(a)} and ${name(b)} look the same`);
    else if (marks && mark(face(a), behind(face(a))) === mark(face(b), behind(face(b)))) out.push(`${what} ${name(a)} and ${name(b)} have the same mark`);
  };
  for (const g of document.querySelectorAll('.ws-choice')) {
    const all = [...g.querySelectorAll('.ws-choice__input')].filter(ck.shown), on = all.find((i) => i.checked);
    for (const i of all) if (on && i !== on) differ(on, i, 'the chosen and the unchosen options', true);
  }
  for (const cls of ['.ws-sides__btn', '.ws-tile', '.ws-piece']) {
    const all = [...document.querySelectorAll(cls)], on = all.find((e) => e.getAttribute('aria-pressed') === 'true'), off = all.find((e) => e.getAttribute('aria-pressed') === 'false');
    if (on && off) differ(on, off, 'the pressed and the unpressed', cls !== '.ws-tile');
  }
  for (const r of document.querySelectorAll('.ws-rail')) {
    const b = [...r.querySelectorAll('.ws-rail__btn')], kinds = [b.find((e) => e.getAttribute('aria-current') === 'step'), b.find((e) => e.dataset.done === 'yes'), b.find((e) => !e.dataset.done && !e.hasAttribute('aria-current'))];
    const [cur, done, later] = kinds;
    if (cur && done) differ(cur, done, 'the current step and the done step', false);
    if (done && later) differ(done, later, 'the done step and the step not reached,', false);
    if (cur && later) differ(cur, later, 'the current step and the step not reached,', false);
  }
  return { out, n };
}"""

def hover_changes(page, cdp):
    """Hover each control (CDP forces :hover): an enabled one shows it, a disabled one does not, and
    its text keeps its contrast. Returns what is wrong, how many were hovered, and the text runs read.
    The controls and their looks at rest are read once, in document order, as HOVER_MARK_JS numbers
    them; then three trips each: hover on, its look and text hovered, hover off."""
    out, n, runs = [], page.evaluate(HOVER_MARK_JS), 0
    doc = cdp.send("DOM.getDocument", {"depth": 0})["root"]["nodeId"]
    nodes = cdp.send("DOM.querySelectorAll", {"nodeId": doc, "selector": "[data-hv]"})["nodeIds"]
    befores = page.evaluate(LOOKS_JS)
    if not len(nodes) == len(befores) == n:
        raise RuntimeError(f"hover: {n} controls marked, {len(nodes)} found through CDP and {len(befores)} in the page")
    for i, (node, before) in enumerate(zip(nodes, befores)):
        cdp.send("CSS.forcePseudoState", {"nodeId": node, "forcedPseudoClasses": ["hover"]})
        after = page.evaluate(HOVERED_JS, [i])
        text = after["text"]
        cdp.send("CSS.forcePseudoState", {"nodeId": node, "forcedPseudoClasses": []})
        if before["disabled"] and after["look"] != before["look"]:
            out.append(f"{before['name']} is disabled but changes on hover, as if it could be used")
        elif not before["disabled"] and after["look"] == before["look"]:
            out.append(f"{before['name']} does not change on hover")
        runs += text["n"]
        out += [f"text: hovered, {m}" for m in text["out"]]
    page.evaluate(UNMARK_JS)
    return out, n, runs

# In the page, before the font walk: mark each element that draws text of its own, then lay the page
# out. CSS.getPlatformFontsForNode reads the layout as it stands and makes none (Chromium's
# InspectorCSSAgent), and a box not laid out yet reports no font, which reads as no fallback. HIDDEN_JS,
# just before the walk, takes every box out and puts it back, and the walk raced the frame that lays
# them out again: right after HIDDEN_JS the Dialog's <code> reported no font in 97 of 100 runs (none of
# 100 laid out first), the walk saw from 7 to all 10 of the Dialog's drawn nodes, and in CI's Chromium
# from 2921 to 3356 nodes on the same files, once passing code set in monospace (run 39225004789).
TEXT_MARK_JS = """() => {
  const all = [...document.body.querySelectorAll('*')]
    .filter((e) => ck.shown(e) && e.checkVisibility() && [...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim()));
  all.forEach((e) => { e.dataset.tx = ''; });
  document.body.offsetHeight;   // laid out, for the walk
  return all.length;
}"""
TEXT_UNMARK_JS = "() => { for (const e of document.querySelectorAll('[data-tx]')) delete e.dataset.tx; }"

def font_fallbacks(page, cdp):
    """Every element and pseudo-element drawn (in part) in a family that is not the bundled one, how
    many were drawn in any font, and the elements with text of their own the engine read no font for:
    a walk that reads no layout must not pass as "no fallback" (TEXT_MARK_JS lays the page out first).
    No error is caught: Chromium answers for every node, drawn or not, so an error is a broken query,
    which must not pass as "no fallback" either."""
    marked = page.evaluate(TEXT_MARK_JS)
    root = cdp.send("DOM.getDocument", {"depth": -1, "pierce": True})["root"]
    found, drawn, read, stack = [], 0, {}, [root]   # read: each element's node, its name and whether it had a font
    while stack:
        n = stack.pop()
        if n["nodeType"] == 1:
            fonts = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": n["nodeId"]})["fonts"]
            drawn += bool(fonts)
            read[n["nodeId"]] = (n["localName"], bool(fonts))
            found += [f"<{n['localName'] or n.get('pseudoType')}> in {f['familyName']}" for f in fonts if f["familyName"] not in families]
            stack += n.get("pseudoElements", [])
        stack += n.get("children", [])
    texts = cdp.send("DOM.querySelectorAll", {"nodeId": root["nodeId"], "selector": "[data-tx]"})["nodeIds"]
    page.evaluate(TEXT_UNMARK_JS)
    if len(texts) != marked or not set(texts) <= set(read):
        raise RuntimeError(f"fonts: {marked} elements with text marked, {len(texts)} found through CDP, {len(set(texts) - set(read))} of them not walked")
    return sorted(set(found)), drawn, sorted({read[t][0] for t in texts if not read[t][1]})

def icon_names(page, cdp):
    """Every accessible name that holds an icon glyph. In Chromium, read from the engine's own tree
    through CDP (Accessibility.getFullAXTree, what Playwright's page.accessibility read; 1.64 has
    no page.accessibility), less the nodes the engine leaves out of what a screen reader gets. Elsewhere
    Playwright reads no engine's tree any more, so the names are Playwright's own reading of the
    page (aria_snapshot), from what each engine computed; it reads CSS alt text, as the engines do."""
    if cdp:
        names = [(n.get("role", {}).get("value"), n.get("name", {}).get("value") or "")
                 for n in cdp.send("Accessibility.getFullAXTree")["nodes"] if not n.get("ignored")]
    else:
        names = [(None, line.strip()) for line in page.locator("body").aria_snapshot().splitlines()]
    return sorted({(f"{role} \"{name}\"" if role else name).encode("unicode_escape").decode()
                   for role, name in names if PUA.search(name)})

def steady(attempt, tries: int = 4):
    """Screenshot until it stops moving: attempt() scrolls a control into view, reads where it is,
    screenshots it, and returns the places it read and what it made. Again, up to tries times, until
    those places agree, as Firefox 157 moves the page a pixel a few frames after a scroll (AT_JS).
    Returns what the last attempt made."""
    for _ in range(tries):
        places, made = attempt()
        if all(p == places[0] for p in places):
            break
    return made

def scan(page, js, args, sel, i, clip):
    """Run js (SPOT_JS or MARK_JS: scroll control i of sel into view, say where it is), then take a
    screenshot of clip(result), until the control stays put (steady). Returns the result and the
    screenshot, or no screenshot when the control cannot be looked at."""
    def attempt():
        s = page.evaluate(js, args)
        if s.get("over"):
            return [], (s, None)
        shot = page.screenshot(clip=clip(s))
        return [s["at"], page.evaluate(AT_JS, [sel, i])], (s, shot)
    return steady(attempt)

def clip_runs(s):
    """Where to look for a label's capitals, and its icon: across its text runs and the icon, inside its border."""
    spans = s["runs"] + ([s["icon"]] if s.get("icon") else [])
    x0, x1 = min(l for l, r in spans), max(r for l, r in spans)
    return dict(x=x0, y=s["top"], width=x1 - x0, height=s["bottom"] - s["top"])

def centring(page, i):
    """Scroll probed control i into view; the offset of its capitals' ink centre from its box centre
    (px, + is low), None when no ink is visible; the offset of its icon's ink centre from its capitals'
    (D88), None without an icon; or why it could not be measured."""
    s, shot = scan(page, SPOT_JS, [i], "[data-probe]", i, clip_runs)
    if s["over"]:
        return None, None, s["over"]
    x0 = clip_runs(s)["x"]
    im = Image.open(io.BytesIO(shot)).convert("RGB"); px = im.load()
    # The ink rows over some columns. Past a border snapped to the device grid: skip the edge rows and
    # columns of the clip, and of the icon's box, which may hold the gap to the label.
    def ink(spans):
        cols = [x for l, r in spans for x in range(max(0, int((l - x0) * DPR) + 1), min(im.width, int((r - x0) * DPR)))]
        rows = [y for y in range(2, im.height - 1) if any(sum(abs(a - b) for a, b in zip(px[x, y], s["bg"])) > 120 for x in cols)]
        return rows and (rows[0] + rows[-1] + 1) / 2 / DPR
    caps, icon = ink(s["runs"]), s.get("icon") and ink([s["icon"]])
    return (caps - im.height / 2 / DPR if caps else None), (icon - caps if icon and caps else None), None

def flood_patch(seed, left):
    """The points of left joined to seed, up, down, left or right; taken out of left."""
    todo, patch = [seed], []
    while todo:
        x, y = todo.pop(); patch.append((x, y))
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if q in left: left.remove(q); todo.append(q)
    return patch

def largest_patch(left):
    """The largest patch of the points in left (emptied), [] for none."""
    box = []
    while left:
        box = max(box, flood_patch(left.pop(), left), key=len)
    return box

def mark_offset(page, i):
    """Scroll mark i into view; its label, and the offset of its glyph's ink centre from its box's
    centre (px, + is right and low), or None when no box or no glyph is drawn."""
    s, shot = scan(page, MARK_JS, [MARKS, i], MARKS, i, lambda s: s["clip"])
    im = Image.open(io.BytesIO(shot)).convert("RGB"); px = im.load()
    d = lambda p, c: sum(abs(a - b) for a, b in zip(p, c))
    # The box is the largest patch of its colour: the control's own rounded border, the same colour,
    # reaches into the corners of the clip.
    box = largest_patch({(x, y) for y in range(im.height) for x in range(im.width) if d(px[x, y], s["box"]) < 30})
    if not box:
        return s["label"], None
    xs, ys, e = [x for x, _ in box], [y for _, y in box], round(s["edge"] * DPR)   # inside the border, the box is filled
    ink = [(x, y) for y in range(min(ys) + e, max(ys) + 1 - e) for x in range(min(xs) + e, max(xs) + 1 - e)
           if d(px[x, y], s["ink"]) < d(px[x, y], s["box"])]
    if not ink:
        return s["label"], None
    mid = lambda v: (min(v) + max(v) + 1) / 2 / DPR
    return s["label"], (mid([x for x, _ in ink]) - mid(xs), mid([y for _, y in ink]) - mid(ys))

# In the page: scroll help toggle i into view; its name, where to look (inside its border), its icon's box in
# that clip, and the colour behind it, which a quiet button's own is (D94). The box reaches control-pad-y past
# its row, over what is above and below it, so only the icon's box is looked in.
HELP_SPOT_JS = """async ([i]) => {
  const el = document.querySelectorAll('.ws-help-toggle')[i], cs = getComputedStyle(el);
  el.scrollIntoView({ block: 'center', inline: 'center' });
  await ck.frames();   // drawn, before the screenshot
  const r = el.getBoundingClientRect(), b = (k) => parseFloat(cs[k]), ic = el.querySelector('.ws-ic'), q = ic ? ic.getBoundingClientRect() : r;
  let bg = cs.backgroundColor;
  for (let p = el; bg === 'rgba(0, 0, 0, 0)' && p.parentElement; p = p.parentElement) bg = getComputedStyle(p.parentElement).backgroundColor;
  const x = r.left + b('borderLeftWidth'), y = r.top + b('borderTopWidth');
  return { label: el.getAttribute('aria-label') || '', bg: ck.rgba(bg).slice(0, 3), at: [r.left, r.top],
           icon: [q.left - x, q.top - y, q.right - x, q.bottom - y],
           clip: { x, y,
                   width: r.width - b('borderLeftWidth') - b('borderRightWidth'), height: r.height - b('borderTopWidth') - b('borderBottomWidth') } };
}"""

def help_offset(page, i):
    """Scroll help toggle i into view; its name, and the offset of its icon's ink centre from its box's centre
    (px, + is right and low), or None when no ink is drawn (D94). An icon alone has no capitals to sit on:
    --icon-rise puts it on the line's centre, where a label's capitals are, so on the box's."""
    s, shot = scan(page, HELP_SPOT_JS, [i], ".ws-help-toggle", i, lambda s: s["clip"])
    im = Image.open(io.BytesIO(shot)).convert("RGB"); px = im.load()
    l, t, r, b = (round(v * DPR) for v in s["icon"])   # the icon's box, a device pixel round it for the glyph's edge
    ink = [(x, y) for y in range(max(1, t - 1), min(im.height - 1, b + 1)) for x in range(max(1, l - 1), min(im.width - 1, r + 1))
           if sum(abs(a - c) for a, c in zip(px[x, y], s["bg"])) > 120]
    if not ink:
        return s["label"], None
    mid = lambda v: (min(v) + max(v) + 1) / 2 / DPR
    return s["label"], (mid([x for x, _ in ink]) - im.width / 2 / DPR, mid([y for _, y in ink]) - im.height / 2 / DPR)

def record(page, path, grow):
    """Screenshot the page with the emulation intact. A phone keeps its own height, so the record
    shows what the phone shows (D25). Otherwise grow the window until the page fits: a page in vh
    units grows with the window, so stop when a round no longer brings it closer (a page of 100vh
    and a border never fits, and then loses that border's pixels)."""
    if not grow:
        page.screenshot(path=path); return
    w, gap = page.viewport_size["width"], None
    for _ in range(10):
        h, have = page.evaluate("document.documentElement.scrollHeight"), page.viewport_size["height"]
        if h <= have or (gap is not None and h - have >= gap): break
        gap = h - have
        page.set_viewport_size({"width": w, "height": h})
    page.screenshot(path=path)

def check_files(fail):
    """Every component folder has its preview and its README."""
    for d in sorted(p for p in (root / "components").iterdir() if p.is_dir()):
        for need in ("preview.html", "README.md"):
            if not (d / need).is_file(): fail(d.name, f"markup: no {need}")

def check_readme_lines(fail):
    """The READMEs give a tool's script the lines the check runs."""
    if not VIEW_CLOSE: fail("Workbench", "close: its README gives no lines (a ```js block) for a tool's script that close View… when a view is picked (D42)")
    if not STEP_LINES: fail("Stepper", "step: its README gives no lines (a ```js block) for a tool's script that move a value by its step (D56)")
    if not MORE_CLOSE: fail("Header", "close: its README gives no lines (a ```js block) for a tool's script that close More… when an action is picked (D87)")
    if not HELP_LINES: fail("Help", "help: its README gives no lines (a ```js block) for a tool's script that show and hide a help (D94)")

def preview_classes(every):
    """Every class the previews use."""
    return {c for p in every for a in re.findall(r'class="([^"]*)"', p.read_text(encoding="utf-8")) for c in a.split()}

def check_selectors(used, fail):
    # Read, not rendered, so it holds on any run: every class this script looks for is one a preview
    # uses. A misspelt selector matches nothing, and a check that looks at nothing passes everything.
    script = pathlib.Path(__file__).read_text(encoding="utf-8")
    for cls in sorted(set(re.findall(r"\.(ws-[\w-]*[\w])\b", script)) - used):
        fail("run", f"the check looks for .{cls}, which no preview uses; a misspelt selector checks nothing")

def named_classes(docs):
    """Each class the docs name, and the first doc that names it."""
    named = {}
    for d in docs:
        text = d.read_text(encoding="utf-8")   # a class: after a dot, alone in backticks, or in class="…"; not an id
        for cls in set(re.findall(r"\.(ws-[a-z0-9_-]*[a-z0-9])", text)) | set(re.findall(r"`(ws-[a-z0-9_-]*[a-z0-9])`", text)) \
                | {c for a in re.findall(r'class="([^"]*)"', text) for c in a.split() if c.startswith("ws-")}:
            named.setdefault(cls, d.relative_to(root).as_posix())
    return named

def check_coverage(used, docs, fail, counts):
    # Coverage, read from the files: every class the stylesheet styles is shown by a preview and named
    # in a doc, and every class a doc names is one the system has. So a deleted component, a dropped
    # variant or a README left naming a removed class fails, which no total would show.
    styled = set(re.findall(r"\.(ws-[\w-]*[\w])\b", re.sub(r"/\*.*?\*/", "", (root / "components/bundle.css").read_text(encoding="utf-8"), flags=re.S)))
    generated = set(re.findall(r"\.(ws-type-[\w-]+)", (root / "tokens.css").read_text(encoding="utf-8")))
    named = named_classes(docs)
    for cls in sorted(styled - used - {"ws-page"}):   # the check's own page puts ws-page on <body>
        fail("run", f"coverage: bundle.css styles .{cls}, which no preview shows; show it, or remove it")
    for cls in sorted(styled - set(named)):
        fail("run", f"coverage: bundle.css styles .{cls}, which no doc names; say where it goes")
    for cls, doc in sorted(named.items()):
        if cls not in styled | generated:
            fail("run", f"coverage: {doc} names .{cls}, which the system does not have")
    counts["coverage"] = len(styled)

def check_inline_styles(name, src, fail):
    for style in re.findall(r'\sstyle="([^"]*)"', src):
        extra = sorted({d.split(":")[0].strip() for d in style.split(";") if d.strip()} - STYLE_OK)
        if extra: fail(name, f"markup: an inline style sets {', '.join(extra)}; use the stylesheet ({style})")

def check_markup(every, fail, counts):
    for p in every:
        name, src = p.parent.name, p.read_text(encoding="utf-8")
        counts["markup"] += 1
        if name not in FIXED_SIZE:
            check_inline_styles(name, src, fail)
        if name not in STYLE_BLOCK_OK and "<style" in src: fail(name, "markup: a <style> block; use the stylesheet")
        for m in ELLIPSIS.finditer(src): fail(name, f"markup: '{m.group(0).strip()}' ends in three full stops; an ellipsis is the one character … (D89)")

def check_doc_ellipsis(docs, fail):
    # And in what the docs tell a tool to write, outside the code blocks of lines for its script (a spread)
    for d in docs:
        for m in ELLIPSIS.finditer(re.sub(r"```.*?```", "", d.read_text(encoding="utf-8"), flags=re.S)):
            fail("run", f"markup: {d.relative_to(root).as_posix()} writes '{m.group(0).strip()}' with three full stops; an ellipsis is the one character … (D89)")

def static_checks(every, fail, counts):
    """What is read from the files, so it holds on any run: the folders, the README lines, the classes, the markup."""
    docs = [root / "README.md", root / "DESIGN.md", *sorted((root / "components").glob("*/README.md"))]
    check_files(fail)
    check_readme_lines(fail)
    used = preview_classes(every)
    check_selectors(used, fail)
    check_coverage(used, docs, fail, counts)
    check_markup(every, fail, counts)
    check_doc_ellipsis(docs, fail)

def parse_args():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--browser", choices=ENGINES, default="chromium", help="the engine to render in, Playwright's build of it (default chromium)")
    ap.add_argument("--fallbacks", action="store_true", help="draw the previews as a browser without position-area or the font-metric overrides does (D60)")
    ap.add_argument("--out", help="where the screenshots go (default build/previews, build/previews-fallbacks with --fallbacks)")
    names = lambda s: set(s.split(","))
    ap.add_argument("--only", type=names, help="render only these previews (folder names, comma-separated); for the controls in tests/")
    ap.add_argument("--device", type=names, help="render only on these devices: " + ", ".join(d for d, *_ in DEVICES + LAYOUT_DEVICES) + ", sidebar (the least sidebar), forced (forced colours), theme (theme-init.js)")
    ap.add_argument("--theme", type=names, help="render only in these themes: " + ", ".join(themes))
    return ap.parse_args()

class Tally:
    """What a run found and counted: its failures, the pages it drew, what it looked at, what it skipped."""
    def __init__(self, run):
        self.run = run   # " fallbacks" on the fallbacks pass: it names itself in every failure
        self.bad, self.pages, self.unanchored, self.faces = 0, 0, 0, 0
        self.skipped = {}
        self.worst = {"labels": (0.0, "none measured"), "icons": (0.0, "none measured"), "marks": (0.0, "none measured"), "help icons": (0.0, "none measured")}   # the largest offsets, for the record
        self.counts = dict(coverage=0, forced=0, fonts=0, text=0, rings=0, hovers=0, selected=0, disabled=0, headers=0, names=0, aligned=0, pins=0, aria=0, dialogs=0, rhythm=0, controls=0, choices=0, sized=0, primary=0, units=0, labels=0, icons=0, versions=0, anchored=0, stages=0, bars=0, variants=0, lines=0, leads=0, live=0, invalid=0, data=0, steps=0, focus=0, markup=0, marks=0, closes=0, picks=0, layouts=0, hidden=0, theme=0, steppers=0, presses=0, below=0, selects=0, chevrons=0, helps=0, iconed=0, alone=0, folds=0, busy=0, sidebar=0)

    def fail(self, where, msg):
        self.bad += 1; print(f"FAIL {where}: {msg}")

def print_counts(t, args, previews, filtered, version):
    shape = "a part of the run" if filtered else f"{len(previews)} previews x {len(DEVICES)} devices x {len(themes)} themes, and the workbench and header on {len(LAYOUT_DEVICES)} more"
    print(f"\n{t.pages} pages ({shape}) in {version}{', the fallbacks (D60)' if args.fallbacks else ''}; "
          f"{t.counts['controls']} labels measured for centring, {t.counts['choices']} choice options, {t.counts['sized']} control heights checked")
    print("looked at: " + ", ".join(f"{k} {v}" for k, v in t.counts.items()))
    for k, (off, what) in t.worst.items():
        print(f"the largest offset of the {k}: {off:.2f}px ({what}); the tolerance is {ICON_TOL if k == 'icons' else CENTRE_TOL}px")

def note_anchoring(t, args, filtered):
    """Whether the View… menu opened anchored, which the engine and the pass decide."""
    if args.fallbacks:
        t.skipped["anchored"] = f"the fallback pass takes position-area out: the View… menu opens unanchored, as in Firefox ESR 140 (D60); on {t.unanchored} screens it opened on the screen with its items"
        if not filtered and not t.unanchored: t.fail("run", "fallbacks: no View… menu opened unanchored; the pass drew nothing of the menu's fallback (D60)")
        if t.pages and not t.faces: t.fail("run", "fallbacks: no font face was read; the pass cannot say the overrides are out (D60)")
    elif t.unanchored and not t.counts["anchored"]:
        t.skipped["anchored"] = f"no position-area: the View… menu opens mid-screen, the fallback (D40); on {t.unanchored} screens it opened on the screen with its items"

def say_skips(t, filtered, engine):
    """What was not checked, and a count of zero where something should have been."""
    for k, why in t.skipped.items():
        print(f"not checked in {engine}: {k} ({why})")
    if filtered:
        print("a part of the run (--only, --device, --theme): a count of zero is not a failure")
    else:
        for k, v in t.counts.items():
            if not v and k not in t.skipped: t.fail("run", f"{k}: nothing to check; a selector or a preview has gone missing")

def finish(t, args, previews, filtered, version, engine, out):
    """The run's account of itself; 1 when anything failed, else 0."""
    print_counts(t, args, previews, filtered, version)
    note_anchoring(t, args, filtered)
    say_skips(t, filtered, engine)
    print(f"screenshots in {out}")
    print("%d failing" % t.bad)
    return 1 if t.bad else 0

def forced_pass(browser, previews, sheets, tmp, args, st, engine):
    """Forced colours, once per preview, in the light theme on a desktop."""
    skipped, counts, fail, run = st.skipped, st.counts, st.fail, st.run
    # Forced colours (Windows High Contrast and the like): the browser keeps only system colours, so
    # every state must still look like itself in them. Once per preview, in the light theme on a
    # desktop, as the user's palette replaces both themes alike. Only where the engine draws them:
    # Playwright's WebKit matches (forced-colors: active) but keeps the author's colours (measured),
    # so there the check would compare the normal look and pass; a probe tells, and the run says it
    # skipped.
    ctx = browser.new_context(device_scale_factor=DPR, forced_colors="active", **next(o for d, o, _ in DEVICES if d == "desktop"))
    ctx.add_init_script(PRELUDE)
    first = ctx.new_page(); first.set_content('<p style="color:rgb(255, 0, 0)">x</p>')
    if first.evaluate("getComputedStyle(document.querySelector('p')).color") == "rgb(255, 0, 0)":
        skipped["forced"] = f"{engine} emulates the media query but keeps the author's colours"
    first.close()
    for p in previews if "forced" not in skipped else ():
        name, where = p.parent.name, f"{p.parent.name} forced-colors desktop{run}"
        html = pathlib.Path(tmp) / f"{name}-forced.html"
        html.write_text(PAGE.format(theme=themes[0], fragment=p.read_text(encoding="utf-8"), **sheets), encoding="utf-8")
        page = ctx.new_page(); page.goto(html.as_uri()); page.evaluate(SETTLE_JS)
        if not page.evaluate("matchMedia('(forced-colors: active)').matches"): fail(where, "setup: forced colours are not on")
        fc = page.evaluate(FORCED_JS); counts["forced"] += fc["n"]
        for n in fc["out"]: fail(where, f"forced: {n}")
        chev, measured = chevron_spots(page, page.evaluate(SELECT_JS, [sorted(families)]), forced=True); counts["forced"] += measured
        for n in chev: fail(where, f"select: {n}")
        page.close()
    ctx.close()

def sidebar_pass(browser, previews, sheets, tmp, st):
    """The least sidebar (D98), every component a tool puts in it."""
    counts, fail, run = st.counts, st.fail, st.run
    # The least sidebar (D98): every component a tool puts in the sidebar, in one as wide as side by side
    # makes it on the narrowest screen that goes so, on a touch screen, where controls are tallest
    ctx = browser.new_context(device_scale_factor=1, viewport={"width": 960, "height": 800}, has_touch=True, is_mobile=True)
    ctx.add_init_script(PRELUDE)
    for p in (p for p in previews if p.parent.name not in SIDEBAR_OUT):
        name = p.parent.name
        body = f'<aside class="ws-side" style="width:{SIDEBAR_W}px"><div class="ws-controls">{p.read_text(encoding="utf-8")}</div></aside>'
        html = pathlib.Path(tmp) / f"{name}-sidebar.html"
        html.write_text(PAGE.format(theme=themes[0], fragment=body, **sheets), encoding="utf-8")
        page = ctx.new_page(); page.goto(html.as_uri()); page.evaluate(SETTLE_JS)
        counts["sidebar"] += 1
        for n in page.evaluate(SIDEBAR_JS, [SIDEBAR_W]): fail(f"{name} sidebar {SIDEBAR_W:g}px{run}", f"sidebar: {n}")
        page.close()
    ctx.close()

class Drive:
    """One browser's run over the devices and themes: the previews it draws, a page at a time."""
    def __init__(self, browser, tmp, sheets, previews, args, st, out, engine):
        self.browser, self.tmp, self.sheets, self.previews = browser, tmp, sheets, previews
        self.args, self.st, self.out, self.engine = args, st, out, engine

    def all_devices(self):
        args = self.args
        for device, opts, beside in DEVICES + LAYOUT_DEVICES:
            for theme in themes:
                if (args.device and device not in args.device) or (args.theme and theme not in args.theme):
                    continue
                self.device_theme(device, opts, beside, theme)

    def device_theme(self, device, opts, beside, theme):
        layout_only = {d for d, *_ in LAYOUT_DEVICES}   # the workbench and header only
        ctx = self.browser.new_context(device_scale_factor=DPR, **opts); ctx.add_init_script(PRELUDE)
        touch = opts.get("has_touch", False)
        narrow = opts["viewport"]["width"] < BP_PX
        for p in self.previews:
            if device in layout_only and not re.search(r"ws-(workbench|header)\b", p.read_text(encoding="utf-8")):
                continue
            PageCheck(self, ctx, p, (device, opts, beside, theme), touch, narrow).run()
        ctx.close()

class PageCheck:
    """One preview on one device in one theme: the checks that run on its page, in the order they ran in main."""
    def __init__(self, drive, ctx, p, screen, touch, narrow):
        self.args, self.st, self.out, self.engine = drive.args, drive.st, drive.out, drive.engine
        self.ctx, self.touch, self.narrow = ctx, touch, narrow
        self.device, self.opts, self.beside, self.theme = screen
        self.name, self.where = p.parent.name, f"{p.parent.name} {self.theme} {self.device}{self.st.run}"
        html = pathlib.Path(drive.tmp) / f"{self.name}-{self.theme}-{self.device}.html"
        html.write_text(PAGE.format(theme=self.theme, fragment=p.read_text(encoding="utf-8"), **drive.sheets), encoding="utf-8")
        self.html = html
        self.page = ctx.new_page(); self.cdp = ctx.new_cdp_session(self.page) if self.engine == "chromium" else None
        self.lay = {}

    def open(self):
        page, cdp, where, fail, st = self.page, self.cdp, self.where, self.st.fail, self.st
        for d in ("DOM", "CSS") if cdp else (): cdp.send(f"{d}.enable")
        page.goto(self.html.as_uri())
        for f in page.evaluate(SETTLE_JS): fail(where, f"fonts: {f} did not load")
        st.pages += 1

    def run(self):
        self.open()
        self.faces()
        self.hidden_fonts()
        self.layout_basics()
        self.layout_overflow()
        self.layout_hints()
        self.layout_sides()
        self.components()
        self.menus_focus()
        self.states_hover_text()
        self.choices_heights()
        self.mark_offsets()
        self.help_offsets()
        self.centring_probes()
        self.motion()
        self.presses()
        self.shot()

    def faces(self):
        """The fallbacks pass reads the font faces, and checks the overrides are out."""
        page = self.page
        where = self.where
        args = self.args
        fail = self.st.fail
        st = self.st
        for f in page.evaluate(FACES_JS) if args.fallbacks else ():   # the overrides are out, as the engine read the copy (D60)
            st.faces += 1
            if f["over"] != ["normal"] * 3:
                fail(where, f"setup: fallbacks: {f['face']} is loaded with ascent, descent and line-gap overrides {', '.join(f['over'])}; the pass draws it with none, as released Safari does (D60)")

    def hidden_fonts(self):
        """What is hidden, the fonts that fall back, and the icon glyphs."""
        page = self.page
        cdp = self.cdp
        where = self.where
        fail = self.st.fail
        counts = self.st.counts
        hid = page.evaluate(HIDDEN_JS); counts["hidden"] += hid["n"]   # first: it leaves the page as it was
        for n in hid["out"]: fail(where, f"hidden: {n}")
        if cdp:
            fallbacks, drawn, unread = font_fallbacks(page, cdp); counts["fonts"] += drawn
            for f in fallbacks: fail(where, f"fonts: {f}")
            for u in unread: fail(where, f"setup: the font walk read no font for <{u}>, which draws text: it read a layout not yet made, where any fallback passes")
        for n in icon_names(page, cdp): fail(where, f"names: icon glyph in {n}")

    def layout_basics(self):
        """The layout read in the page: the menu's anchoring, and touch emulation."""
        page = self.page
        where = self.where
        touch = self.touch
        args = self.args
        fail = self.st.fail
        lay = page.evaluate(LAYOUT_JS, [SIZED, AT_LEAST, WIDE, SHORT, args.fallbacks])
        for a in lay["areas"]:
            if a != "none": fail(where, f"setup: fallbacks: the open View… menu is anchored (position-area {a}); the pass draws it as a browser without position-area does (D60)")
        if lay["coarse"] != touch: fail(where, f"setup: touch emulation is {'on' if lay['coarse'] else 'off'}, expected {'on' if touch else 'off'}")
        self.lay = lay

    def layout_overflow(self):
        """Overflow, the parts' own messages, and the colour scheme."""
        where = self.where
        name = self.name
        theme = self.theme
        narrow = self.narrow
        fail = self.st.fail
        lay = self.lay
        if narrow and name not in FIXED_SIZE:
            if lay["scroll"] > 0: fail(where, f"overflow: page scrolls sideways by {lay['scroll']}px")
            for c in lay["cut"]: fail(where, f"overflow: {c}")
        if not narrow or name not in FIXED_SIZE:
            for c in lay["spill"]: fail(where, f"overflow: {c}")
        for kind, msgs in lay["out"].items():   # stage, notice, plan, names, live, data, rail
            for n in msgs: fail(where, f"{kind}: {n}")
        if lay["scheme"] != theme: fail(where, f"scheme: color-scheme is '{lay['scheme']}', the theme is {theme}")

    def layout_hints(self):
        """The hints, the primary buttons and the units' keyboards."""
        where = self.where
        touch = self.touch
        fail = self.st.fail
        counts = self.st.counts
        lay = self.lay
        for h in lay["hints"]:
            if not (h["touch"] if touch else h["fine"]) or (h["fine"] if touch else h["touch"]):
                fail(where, f"hints: the status bar shows the mouse hint {'yes' if h['fine'] else 'no'}, the touch hint {'yes' if h['touch'] else 'no'}")
        counts["primary"] += lay["primaries"]
        if lay["primaries"] > 1: fail(where, f"primary: {lay['primaries']} primary buttons in view; at most one (Button)")
        for u in lay["units"]:
            if not u["ok"]: fail(where, f"units: '{u['label']}' gets a text keyboard; give it inputmode=\"decimal\" (Field)")

    def layout_sides(self):
        """Where the sidebar is, what the page saw, and the touch height."""
        where = self.where
        touch = self.touch
        beside = self.beside
        opts = self.opts
        fail = self.st.fail
        counts = self.st.counts
        lay = self.lay
        st = self.st
        for side in lay["layouts"]:
            counts["layouts"] += 1
            if side != beside:
                vp, place = opts["viewport"], lambda s: "beside the stage" if s else "under the stage"
                fail(where, f"layout: the sidebar is {place(side)} on a {vp['width']} x {vp['height']} screen, where it goes {place(not side)} (D25, D41, D75)")
        for k, v in lay["seen"].items(): counts[k] += v
        st.unanchored += lay["unanchored"]
        if touch and lay["controlH"] < TAP_MIN - 0.01: fail(where, f"height: control-h is {lay['controlH']:.2f}px on a touch screen; at least {TAP_MIN}px (WCAG 2.5.5)")

    def components(self):
        """The Steppers, the helps and the selects."""
        page = self.page
        where = self.where
        fail = self.st.fail
        counts = self.st.counts
        stp = page.evaluate(STEPPER_JS); counts["steppers"] += stp["n"]   # before the labels are rewritten
        for n in stp["out"]: fail(where, f"stepper: {n}")
        hlp = page.evaluate(HELP_JS); counts["helps"] += hlp["n"]; counts["iconed"] += hlp["buttons"]   # before the labels are rewritten
        for n in hlp["out"]: fail(where, f"help: {n}")
        sel = page.evaluate(SELECT_JS, [sorted(families)]); counts["selects"] += sel["n"]
        for n in sel["out"]: fail(where, f"select: {n}")
        chev, measured = chevron_spots(page, sel); counts["chevrons"] += measured
        for n in chev: fail(where, f"select: {n}")

    def menus_focus(self):
        """The menus and the focus."""
        page = self.page
        where = self.where
        fail = self.st.fail
        counts = self.st.counts
        ui = page.evaluate(MENUS_JS, [WIDE, SHORT, HEADER, LANDSCAPE])
        for k, v in ui["seen"].items(): counts[k] += v
        for kind, msgs in ui["out"].items():
            for n in msgs: fail(where, f"{kind}: {n}")
        foc = page.evaluate(FOCUS_JS); counts["focus"] += foc["n"]
        for n in foc["out"]: fail(where, f"view: {n}")

    def states_hover_text(self):
        """The states, the hovers and the text."""
        page = self.page
        cdp = self.cdp
        where = self.where
        fail = self.st.fail
        counts = self.st.counts
        states = page.evaluate(STATES_JS, [RING_MIN])
        for k, v in states["seen"].items(): counts[k] += v
        for n in states["out"]: fail(where, f"states: {n}")
        if cdp:
            hov, hovered, runs = hover_changes(page, cdp); counts["hovers"] += hovered; counts["text"] += runs
            for n in hov: fail(where, n if n.startswith("text: ") else f"states: {n}")
        txt = page.evaluate(TEXT_JS, [None]); counts["text"] += txt["n"]
        for n in txt["out"]: fail(where, f"text: {n}")

    def choices_heights(self):
        """The choice options and the control heights."""
        where = self.where
        fail = self.st.fail
        counts = self.st.counts
        lay = self.lay
        for c in lay["choice"]:
            counts["choices"] += not c.get("raw")
            if not c["ok"]: fail(where, f"choice: {c['label']}" if c.get("raw") else f"choice: '{c['label']}' ({'chosen' if c['checked'] else 'not chosen'}) is drawn wrong")
        for h in lay["heights"]:
            counts["sized"] += 1
            if (abs(h["h"] - lay["controlH"]) if h["exact"] else lay["controlH"] - h["h"]) > 0.5:
                fail(where, f"height: {h['cls']} '{h['label']}' is {h['h']:.2f}px, control-h is {lay['controlH']:.2f}px; "
                            + ("a control of one line is exactly control-h tall (D68)" if h["exact"] else "it is at least control-h tall"))

    def mark_offsets(self):
        """Each mark's glyph on its box's centre."""
        page = self.page
        where = self.where
        fail = self.st.fail
        counts = self.st.counts
        worst = self.st.worst
        for i in range(page.evaluate("(sel) => document.querySelectorAll(sel).length", MARKS)):
            counts["marks"] += 1
            label, off = mark_offset(page, i)
            if off is None: fail(where, f"marks: no box with a glyph in it found in '{label}'"); continue
            worst["marks"] = max(worst["marks"], (max(map(abs, off)), f"'{label}', {where}"))
            if max(map(abs, off)) > CENTRE_TOL: fail(where, f"marks: the tick in '{label}' is {off[0]:+.2f}px across and {off[1]:+.2f}px down from its box's centre")

    def help_offsets(self):
        """Each help toggle's icon on its box's centre."""
        page = self.page
        where = self.where
        fail = self.st.fail
        counts = self.st.counts
        worst = self.st.worst
        for i in range(page.evaluate("(sel) => document.querySelectorAll(sel).length", ".ws-help-toggle")):
            counts["alone"] += 1
            label, off = help_offset(page, i)
            if off is None: fail(where, f"help: no icon drawn in the help toggle '{label}'"); continue
            worst["help icons"] = max(worst["help icons"], (max(map(abs, off)), f"'{label}', {where}"))
            if max(map(abs, off)) > CENTRE_TOL:
                fail(where, f"help: the icon of the help toggle '{label}' is {off[0]:+.2f}px across and {off[1]:+.2f}px down from its box's centre; "
                            "an icon alone sits on the box's centre, raised by --icon-rise as beside a label (D94)")

    def centring_probes(self):
        """Each control's label, and its icon, on the capitals' centre."""
        page = self.page
        where = self.where
        fail = self.st.fail
        counts = self.st.counts
        worst = self.st.worst
        skipped = self.st.skipped
        for i, it in enumerate(page.evaluate(PROBE_JS, [CONTROLS]) if "controls" not in skipped else ()):
            counts["controls"] += 1
            off, icon, over = centring(page, i)
            if over: fail(where, f"centring: {it['cls']} '{it['label']}' {over}")
            elif off is None: fail(where, f"centring: no label ink found in {it['cls']} '{it['label']}'")
            else:
                worst["labels"] = max(worst["labels"], (abs(off), f"{it['cls']} '{it['label']}', {where}"))
                if abs(off) > CENTRE_TOL: fail(where, f"centring: {it['cls']} '{it['label']}' is {off:+.2f}px off centre")
            if icon is not None:   # on its label's capitals (D88)
                counts["icons"] += 1
                label = PUA.sub("", it["label"]).strip()
                worst["icons"] = max(worst["icons"], (abs(icon), f"{it['cls']} '{label}', {where}"))
                if abs(icon) > ICON_TOL:
                    fail(where, f"icons: the icon of {it['cls']} '{label}' sits {icon:+.2f}px from its label's capitals (+ is low); "
                                f"within {ICON_TOL}px, raised by --icon-rise (D88)")

    def motion(self):
        """The busy ring, with and without reduced motion."""
        page = self.page
        where = self.where
        device = self.device
        touch = self.touch
        fail = self.st.fail
        counts = self.st.counts
        layout_only = {d for d, *_ in LAYOUT_DEVICES}   # the workbench and header only
        for reduce in (False, True) if device not in layout_only else ():   # a phone and a desktop: the ring is no layout
            page.emulate_media(reduced_motion="reduce" if reduce else "no-preference")
            bz = page.evaluate(BUSY_JS, [*BUSY, reduce]); counts["busy"] += bz["n"]
            for n in bz["out"]: fail(where, f"busy: {n}" + (" (reduced motion)" if reduce else ""))
        page.emulate_media(reduced_motion="no-preference")
        if page.evaluate("matchMedia('(pointer: coarse)').matches") != touch: fail(where, "setup: touch emulation changed during the checks")

    def presses(self):
        """The tool's lines run on the page: close, pick, step, help."""
        page = self.page
        where = self.where
        fail = self.st.fail
        counts = self.st.counts
        cl = page.evaluate(CLOSE_JS, [VIEW_CLOSE.group(1) if VIEW_CLOSE else ""]); counts["closes"] += cl["n"]   # last: it leaves the tool's lines in the page
        for n in cl["out"]: fail(where, f"close: {n}")
        pk = page.evaluate(PICK_JS, [MORE_CLOSE.group(1) if MORE_CLOSE else ""]); counts["picks"] += pk["n"]   # it too leaves the tool's lines in the page
        for n in pk["out"]: fail(where, f"close: {n}")
        sp, pressed, below = stepper_presses(page, STEP_LINES.group(1) if STEP_LINES else "")   # it too leaves the tool's lines in the page
        counts["presses"] += pressed; counts["below"] += below
        for n in sp: fail(where, f"step: {n}")
        hp = page.evaluate(HELP_PRESS_JS, [HELP_LINES.group(1) if HELP_LINES else ""]); counts["folds"] += hp["n"]   # it too leaves the tool's lines in the page
        for n in hp["out"]: fail(where, f"help: {n}")

    def shot(self):
        """The real labels back, and the screenshot for the record."""
        page = self.page
        where = self.where
        name = self.name
        theme = self.theme
        device = self.device
        touch = self.touch
        narrow = self.narrow
        fail = self.st.fail
        out = self.out
        page.reload(); page.evaluate(SETTLE_JS)   # the real labels back, for the record
        page.evaluate("scrollTo(0, 0)")            # a reload keeps the scroll the checks left
        record(page, str(out / f"{name}-{theme}-{device}.png"), grow=not narrow)
        if page.evaluate("matchMedia('(pointer: coarse)').matches") != touch: fail(where, "setup: the screenshot was drawn with touch emulation changed")
        page.close()


def main():
    sys.stdout.reconfigure(encoding="utf-8")   # a message may quote a label with an icon or "…" in it
    args = parse_args()
    out = pathlib.Path(args.out or root / "build" / ("previews-fallbacks" if args.fallbacks else "previews")); out.mkdir(parents=True, exist_ok=True)
    every = sorted(p for p in (root / "components").glob("*/preview.html"))
    if not every:
        print("FAIL no components/*/preview.html found"); return 1
    previews = [p for p in every if not args.only or p.parent.name in args.only]
    filtered = bool(args.only or args.device or args.theme)
    run = " fallbacks" if args.fallbacks else ""   # the pass names itself in every failure
    st = Tally(run)
    fail, counts = st.fail, st.counts
    static_checks(every, fail, counts)
    engine, skipped = args.browser, st.skipped
    if engine != "chromium": skipped.update(ENGINE_GAPS)
    if args.fallbacks and engine != FALLBACK_LABELS:
        skipped["controls"] = f"labels without the font-metric overrides are Safari's fallback, measured in {FALLBACK_LABELS} (FALLBACK_LABELS, D60)"
        skipped["icons"] = "measured with the labels, beside their capitals (D88)"
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        browser = getattr(pw, engine).launch()
        version = f"{engine} {browser.version}"
        print(f"engine: {version}")
        first = browser.new_page(); ua = first.evaluate("navigator.userAgent"); first.close()
        if not re.search(ENGINES[engine], ua): fail("run", f"setup: asked for {engine}, but the page runs in {ua}")
        sheets = fallback_sheets(pathlib.Path(tmp) / "fallbacks", fail) if args.fallbacks else \
            dict(tokens=(root / "tokens.css").as_uri(), bundle=(root / "components/bundle.css").as_uri())
        Drive(browser, tmp, sheets, previews, args, st, out, engine).all_devices()
        if not args.device or "forced" in args.device:
            forced_pass(browser, previews, sheets, tmp, args, st, engine)
        if not args.device or "sidebar" in args.device:
            sidebar_pass(browser, previews, sheets, tmp, st)
        if not args.device or "theme" in args.device:
            counts["theme"] += theme_init(browser, fail)
        browser.close()
    return finish(st, args, previews, filtered, version, engine, out)

if __name__ == "__main__":
    sys.exit(main())
