# ChurchOS document generator — letterhead mail-merge prototype

A real, runnable Flask app that merges a church's letterhead, roster, and
event data into signed bilingual invitation letters, matching #10
envelopes, and editable Word documents — one recipient at a time or all at
once.

**Run it:**
- Mac/Linux: `cd app && ./run.sh`
- Windows: `cd app && run.bat`
- Then open **http://127.0.0.1:5000**

## What's here

```
app/
  app.py                            Flask routes
  merge/
    render.py                       the merge logic — the one place that decides what a
                                     letter/envelope actually says. Not a Jinja template
                                     concern; this is plain Python, unit-testable on its own.
    dates.py                        EN/FR date formatting without relying on OS locale data
    docx_export.py                  builds a real, editable .docx via python-docx
    pdf_export.py                   optional PDF export via a local LibreOffice install
  templates/                        Jinja2 — editor UI, letter page, envelope page
  static/                           CSS, JS, and the four generated placeholder image assets
  data/state.json                  church + roster + event + recipients (the "database" —
                                     a JSON file today; swap for a real one when this is wired
                                     into ChurchOS proper, see "Where this plugs into ChurchOS" below)
```

All sample data (`data/state.json`), roster names, and the four image
assets (`static/img/crest.png`, `admin-mark.png`, `sig-1.png`, `sig-2.png`)
are **synthetic placeholders** — a fictional "Grace Harbor Community
Church," invented names, and procedurally generated placeholder graphics.
None of it is real church or personal data. Treat every value in
`state.json` as an example to replace with your own church's real data when
you actually use this.

## How this was built

The original design pass for this template started from a real church
letterhead (a two-column letter: crest + name/address up top, a roster
sidebar down the left, merge fields on the right) to get the layout,
color roles, font choices (a serif letterhead face, a condensed sans body
face), and bold-run placement right — then everything specific to that
source (names, contact info, the crest artwork, both signatures) was
replaced with the fictional data and generated placeholder graphics
described above before this was shared further.

Two structural details worth knowing if you adapt this for a real church:
- **English and French body copy are two separate hand-written paragraph
  builders** (`merge/render.py`, `body_en()` / `body_fr()`), not one
  template with swapped strings — a faithful translation of an invitation
  letter often isn't phrase-for-phrase symmetric (which clause is
  emphasized, which details get restated), so treat a second language as
  its own authored template, not a find-and-replace pass on the first.
- **Page geometry is literally 1pt = 1px** (US Letter, 612×792) in
  `letter.css`/`envelope.css`, so if you're matching a real source
  document, extracting its exact coordinates (e.g. with a PDF library like
  PyMuPDF — `page.get_text("dict")` for font/color/position,
  `get_image_info()`/`extract_image()` for embedded artwork) and mapping
  them straight into CSS avoids a separate unit-conversion step.

## Features

- **Letters** — `/letters/preview/<i>`, `/letters/print-all`, one page per
  recipient, EN/FR body copy
- **Envelopes** — `/envelopes/preview/<i>`, `/envelopes/print-all`, standard
  #10 size (9.5"×4.125"), return address + crest, recipient's mailing
  address (add it per-recipient in the rail; blank shows "(mailing address
  not set)" rather than guessing)
- **Editable Word export** — `/letters/docx/<i>`, a genuine `.docx` (not a
  pixel clone of the HTML — Word's layout model can't reproduce a CSS grid
  exactly — but the same content, roster, colors, and images), for a church
  office that already works in Word/Publisher and wants to keep editing by
  hand
- **PDF export via LibreOffice** (optional) — `/letters/pdf/<i>` — see below
- **Bulk-add recipients** — paste a list of names or filenames (one per
  line) into the rail's "Bulk add" box; it strips paths/extensions and
  common prefixes like "invitation letter for 15 anniversary - " and
  guesses a language/salutation. It's a best-effort parser, not magic —
  check the results, especially anything with an odd filename pattern.
- **Print buttons use the browser's native Print / Save-as-PDF** — zero
  install, works today on Mac and Windows, and is what you'll want for
  actually printing.

## LibreOffice — can it be a plugin in live ChurchOS?

Short answer: **not as a plugin in the traditional sense** (it's a separate
application, not something embeddable), but yes, its headless CLI mode
(`soffice --headless --convert-to pdf`) is a well-established, free,
cross-platform way to get server-side document conversion — `pdf_export.py`
shells out to it if it finds a `soffice`/`libreoffice` binary (checking PATH
plus the common macOS/Windows install locations, since it's rarely on PATH
by default even when installed).

**Two important caveats, found by actually testing this, not assuming it:**

1. **LibreOffice's HTML/CSS support is weak for this layout.** Its HTML
   import doesn't handle CSS Grid or flexbox well, and the letter/envelope
   templates use CSS Grid for the two-column layout — converting the HTML
   directly would likely collapse it. That's why `pdf_export.py` converts
   the **`.docx`** (docx→PDF is genuinely one of LibreOffice's strengths),
   not the HTML.
2. **I could not get a working conversion in the dev sandbox this was built
   in** — even a *minimal* one-paragraph `.docx` with no images or styling
   failed with `Error: source file could not be loaded`, which points to a
   broken/incomplete LibreOffice install inside that particular container
   rather than a bug in the conversion code (the same subprocess approach
   is standard and well-documented). **This needs to be verified on an
   actual Mac or Windows machine with a normal LibreOffice install** before
   relying on it. If it's not installed, or the conversion fails,
   `/letters/pdf/<i>` returns a clear error explaining that — it doesn't
   crash, and the browser-based Print button works either way as the
   zero-install fallback.

**Recommendation:** don't make LibreOffice a hard dependency. Ship the
browser print path as the default (already done, works everywhere); offer
LibreOffice-based PDF export as an optional convenience once it's confirmed
working in your actual deployment environment.

## Run it

**Mac/Linux:**
```
cd app
./run.sh
```
**Windows:**
```
cd app
run.bat
```
Both scripts create a virtualenv on first run, install `requirements.txt`
(just Flask + python-docx — no compiled dependencies, so nothing that can
fail to build on Mac vs. Windows), and start the dev server at
**http://127.0.0.1:5000**.

## Where this plugs into ChurchOS proper

This is a standalone prototype. To fold it into the real ChurchOS app:

- Swap `data/state.json` for the real database — `app.py`'s `load_state()`/
  `save_state()` are the only two functions that touch it, so this is a
  small, contained change.
- Swap the recipient list for the real member/clergy directory instead of
  typing names in by hand (or bulk-pasting them).
- Store signature images per person/role and look them up, instead of the
  two placeholder PNGs in `docx_export.py`/`_letter_page.html` — right now
  "Signer 1"/"Signer 2" always render the same two placeholder marks
  regardless of what the name field says.
- Replace `static/img/crest.png` with the real church's actual crest/logo
  asset.

### Adding a new document type (the pattern this sets up)

"Anniversary Invitation" is one document type built on a shared
letterhead/roster foundation — the architecture is meant to grow past it,
not stay a one-off:
1. Write a context-builder function in `merge/render.py` (see
   `build_letter_context` / `build_envelope_context` — church+roster+event
   data in, a dict the template can render, out).
2. Add a template in `templates/` (a `_..._page.html` partial for the reusable
   piece, wrapped by a standalone page template for preview/print, same
   pattern as `_letter_page.html`/`letter.html`).
3. Add two routes in `app.py`: `/<type>/preview/<i>` and `/<type>/print-all`.
4. Add a tab to the doctype switcher in `templates/editor.html` /
   `static/js/editor.js` (`docType` variable) if it should live in the same
   editor.

No plugin system, no registry — for two document types that's premature.
This is the seam to widen if a third or fourth type shows the pattern needs
more structure.
