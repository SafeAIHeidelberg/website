# Safe AI Heidelberg website – notes for Claude

Full guide for humans and agents (setup, DNS, workflow, open to-dos):
**Google Drive → Safe AI Heidelberg → 4 Outreach & Brand → Website → "Website – Setup & How-to"**
https://docs.google.com/document/d/1O596Eg6RPVGE7HuGhhIhwiU9wHv70CnPsY-G7497JbE/edit
Keep that doc and this file in sync when the setup changes.

## Setup
- Live: https://safeaiheidelberg.de, served by GitHub Pages from branch `main`, repo root. A push to `main` is live in 1–2 min.
- Domain + DNS at INWX: 4 A + 4 AAAA records to GitHub Pages, `www` CNAME → safeaiheidelberg.github.io, TXT `_github-pages-challenge-safeaiheidelberg` (GitHub domain verification), TXT on the domain itself `google-site-verification=…` (Google Search Console, group's Google account). Keep both. Don't touch DNS without explicit permission.
- Plain static HTML/CSS, no build step. Each page = folder with `index.html` (`/`, `/past-events/`, `/get-involved/`).
- The live pages use the old Squarespace design (made from `drafts/squarespace/`): Squarespace CSS, fonts and images in `assets/css/`, `assets/fonts/`, `assets/img/`; our own additions (top nav bar etc.) in `assets/site.css`. Events are accordion items (`<li class="accordion-item">` – copy an existing one, give it the next number in its `button-…`/`dropdown-…` ids). The event lists sit in one auto-height grid row, so adding/removing items needs no layout changes.
- `assets/style.css`, `assets/heidelberg.jpg`, `assets/safe-ai-heidelberg-wordmark.png` belong to the minimal design (`drafts/minimal/`, `drafts/index.html`) – keep them.
- Never remove `CNAME` (custom domain) or `.nojekyll`.
- Search engines / link previews: each live page's `<head>` has its own title, meta description, canonical URL and Open Graph/Twitter tags (preview image `assets/img/og-image.png`, green SAIHei logo). Favicons: `/favicon.ico`, `assets/img/favicon-192.png`, `apple-touch-icon.png` (the Squarespace favicons in `assets/img/favicon-*.webp` are EA Heidelberg's – don't use them). New public pages: copy these head tags and add the URL to `sitemap.xml`.

## Versions / drafts
- `main` root = public site. Experiments and redesigns go to `drafts/<name>/` and get a line in `drafts/index.html`.
- Every draft page carries `<meta name="robots" content="noindex, nofollow">`; `robots.txt` disallows `/drafts/`. Drafts are public by link – nothing confidential.
- `drafts/minimal/` is the plain version that was live 27–28 Nov 2026 (uses root `assets/style.css`).
- `drafts/redesign-1/` (Dec 2026) is a complete redesign modelled on safeaigermany.org, for the organizers to discuss: pages home, events, get-involved, about; self-contained (own `assets/site.css`, self-hosted Newsreader + IBM Plex Sans in `assets/fonts/`, images in `assets/img/`); events are `<details class="cal-item">` with a date tile. Event content is a snapshot as of 10 Dec 2026 (the daily event sync only updates the live pages). Work on it on branch `redesign-1`.
- `drafts/squarespace/` is a frozen reference snapshot of the old Squarespace page (Nov 2026). Don't edit its content. Scripts that made it: `tools/squarespace-snapshot/`.

## Content conventions
- Site language English. Contact email: safeaiheidelberg@proton.me.
- Events come from Luma. Public Luma calendar: https://luma.com/safeaiheidelberg (the group's own calendar, made public in Dec 2026; new events land there by default). Its page lists upcoming events in the `__NEXT_DATA__` JSON (`props.pageProps.initialData.data.featured_items` and `.upcoming.entries`), without descriptions. Individual event pages (luma.com/xxxx) can be fetched with curl; the description is in `props.pageProps.initialData.data.description_mirror` (ProseMirror JSON), the room in `data.event.geo_address_info.description`. A daily Claude scheduled task ("SAIHei Website Event Sync", 05:23 Berlin) adds new events and moves past ones. Upcoming events on the home page (accordion title `D.M. Title`; body like the old Squarespace entries: first line `18:30 in Room …, Building (Address)`, extras like "(Pizza dinner included!)", `Register here: <luma link>`, blank line, then the description). Use the group's own event description as written (Squarespace text or Luma invitation) – don't paraphrase it; only shorten very long Luma invitations and adapt outdated bits (TBDs, deadlines). After the date, move events to `past-events/` (newest first, drop the register line).
- Style: no "·" dots as separators; write like the group does (" - ", "in", line breaks). One teal everywhere: the Squarespace accent `hsl(var(--accent-hsl))` = #0388a0.
- Standing home-page entries: weekly SAIHei meetups (Thursdays 18:30, usually KIP, Im Neuenheimer Feld 227) and the AGI Strategy Fellowship status.
- No tracking or external scripts; host images/fonts in the repo (web-sized, ideally <300 KB per photo).

## Working rules
- Never delete files, branches or the repo, and don't change GitHub Pages settings, without the user's explicit permission.
- Commit as "Safe AI Heidelberg <safeaiheidelberg@proton.me>", clear commit messages, push to `main`.
- After pushing, verify the live page (fetch safeaiheidelberg.de). If the user sees an old version: browser cache, hard reload (Ctrl/Cmd+Shift+R).
- Google Drive rules (from the Drive README): never delete/trash anything without explicit permission; new files go into the right folder, never the top level.
