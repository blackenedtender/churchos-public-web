# ChurchOS document generator — FSBFMC Invitation Studio

A Flask app for French Speaking Bethany Free Methodist Church (FSBFMC) that
merges church letterhead/roster/event data into signed bilingual invitation
letters, matching #10 envelopes, and editable Word documents — with
sign-in, multiple saved drafts, and two occasion types (anniversary
invitation, and Harvest/Moisson).

**Run it locally:**
- Mac/Linux: `cd app && ./run.sh`
- Windows: `cd app && run.bat`
- First run: create an admin account (see "Accounts" below), then open
  **http://127.0.0.1:5000** and sign in.

**Live preview:** every push to this branch deploys a Vercel preview — see
"Deployment status" below for the current one and why it isn't usable yet
as-is.

## What's here

```
app/
  app.py                 Flask routes — every route except /login requires sign-in
  models.py              User + Document tables (SQLAlchemy)
  api/index.py           Vercel serverless entrypoint
  vercel.json            routes all paths through api/index.py
  scripts/seed_admin.py  creates/resets a staff login (run locally, pointed at the real DB)
  merge/
    render.py            the merge logic for both occasion types — the one place that
                          decides what a letter/envelope actually says
    dates.py             EN/FR date formatting without relying on OS locale data
    docx_export.py       builds a real, editable .docx via python-docx
    pdf_export.py        optional PDF export via a local LibreOffice install
  templates/              Jinja2 — editor UI, login, letter page, envelope page
  static/                 CSS, JS, and four image assets (official FSBFMC logo for the
                          crest; the admin mark and both signature placeholders are
                          still generic/synthetic — see "Brand assets" below)
  data/state.json        the blank seed template for a brand-new draft (not the data
                          store anymore — see "Persistence")
```

## Accounts

There's no public sign-up route, on purpose — accounts are created from
the database side, not the web:

```
DATABASE_URL=postgres://...  python scripts/seed_admin.py you@fsbfmc.org "Your Name"
```

Prompts for a password interactively (never passed as an argument, never
logged). Safe to re-run — updates the password if the email already
exists. With no `DATABASE_URL` set, it creates the account in the local
SQLite fallback (`data/local.db`) instead, which is fine for testing the
login flow on your own machine but **does not work against the live Vercel
deployment** — see "Persistence."

## Persistence

Two environment variables make this durable; without them it still runs,
but silently loses data:

- **`DATABASE_URL`** (or `POSTGRES_URL` / `POSTGRES_PRISMA_URL`) — a real
  Postgres connection string. Without one, the app falls back to SQLite at
  `/tmp/local.db` on Vercel, and **`/tmp` on Vercel is wiped on every cold
  start** — every account and every saved draft vanishes without warning.
  `db_is_durable()` in `app.py` detects this and the editor UI should show
  a warning (check `templates/editor.html` renders it) rather than pretend
  everything's fine.
- **`SECRET_KEY`** — signs session cookies. Without one, a random key is
  generated per process, which on serverless means **everyone gets signed
  out every time a new function instance spins up** (Vercel doesn't keep
  one instance alive). Needs to be one fixed value, set once.

### Current blocker: I can't set these myself

I tried to finish this end-to-end — provision a database and wire both
variables into the live Vercel project — and hit three real walls, in this
order:

1. **Vercel env vars are permission-locked for this session.** Both
   listing and creating a project environment variable on
   `churchos-public-web` returned `403 forbidden` / `resource: projectEnvVars`.
   This needs a human with the right Vercel role: Project Settings →
   Environment Variables.
2. **Provisioning a fresh Supabase Postgres project timed out twice**
   (no project was created either time — confirmed via `list_projects`).
3. **Reviving the account's one existing unused Supabase project failed**
   with `PaymentRequiredException` — the organization (`The Creative
   Origin, LLC`) has unpaid invoices blocking both restore and create.

So: **settle the Supabase billing hold first** (that unblocks either
restoring the existing dormant project or creating a fresh one), get a
`DATABASE_URL` out of it, then paste that plus a `SECRET_KEY` (any random
64-char hex string, e.g. `python3 -c "import secrets; print(secrets.token_hex(32))"`)
into the Vercel project's env vars. After that, run `seed_admin.py`
pointed at the same `DATABASE_URL` to create the first real login. That's
the whole remaining setup — no code changes needed, the app already
expects exactly these two variables.

## Deployment status

Every push to `claude/churchos-document-generator-vj7evr` produces a
Vercel **preview** deployment of this Flask app (not production — that
still serves whatever's on `main`). Two things worth knowing before
pointing anyone at a preview URL:

- **Preview URLs require Vercel SSO.** `ssoProtection` is enabled on this
  project for everything except custom domains, so a preview link returns
  a plain `403 Forbidden` to anyone not logged into the Vercel team —
  confirmed by curling the latest preview directly. Fine for internal
  review; not something to hand to the 64 invitees or non-technical staff
  without a custom domain.
- **Merging this to `main` would replace the public marketing site, not
  add to it.** `main` currently serves the static ChurchOS landing/support/
  privacy pages at the project's production domain
  (`churchos-public-web.vercel.app`). This app's `vercel.json` is a
  catch-all rewrite (`"/(.*)" → "/api/index"`) — if merged as-is to `main`,
  every path on that domain, including the marketing pages, would start
  routing through this login-gated Flask app instead. That's a real
  behavior change to a live public site, not a no-op merge, so it's not
  something to do without an explicit decision that this is what should
  happen to that domain (a subdomain or separate Vercel project avoids the
  collision entirely, if the marketing site should keep living there).

## Brand assets

`static/img/crest.png` is FSBFMC's real public logo (sourced from the
church's own branded materials — a logo mark, not member or private data).
`admin-mark.png` and both `sig-*.png` files are still generic placeholders
from early prototyping — replace the signatures with the real signers' actual
signature images when this goes into real use (see `docx_export.py` /
`templates/_letter_page.html` for where they're referenced).

## Features

- **Letters** — `/letters/preview/<i>`, `/letters/print-all`, one page per
  recipient, EN/FR body copy, two occasion types (`merge/render.py:OCCASIONS`)
- **Envelopes** — `/envelopes/preview/<i>`, `/envelopes/print-all`, standard
  #10 size (9.5"×4.125"), return address + crest, recipient's mailing
  address
- **Multiple saved drafts** — `/documents`, `/documents/new`; the active
  one is remembered per browser session via `?doc=<id>`
- **Editable Word export** — `/letters/docx/<i>`
- **PDF export via LibreOffice** (optional, local install) — `/letters/pdf/<i>`
- **Sign-in required on every route** except `/login` (Flask-Login +
  hashed passwords via werkzeug; no public sign-up)
- Print buttons use the browser's native Print / Save-as-PDF — zero
  install, works on Mac and Windows today, independent of the LibreOffice
  path above.

## Adding a new document type

1. Add an entry to `OCCASIONS` in `merge/render.py` with its own paragraph
   builders (English and French are separate hand-written templates, not
   one template with swapped strings — see the comment at the top of that
   file for why).
2. Add a template in `templates/` if its layout differs from the existing
   letter/envelope partials.
3. Add routes in `app.py` following the `/letters/*` / `/envelopes/*` pattern.

No plugin system, no registry — for a handful of document types that's
premature. Revisit if a fifth or sixth type shows the pattern needs more
structure.
