Scripts used to create `/drafts/squarespace/` (Nov 2026):

1. `snapshot.py OUTDIR` – renders the old Squarespace pages in headless Chrome, saves the final DOM, resources and reference screenshots.
2. `clean.py OUTDIR drafts/squarespace /drafts/squarespace` – removes all Squarespace scripts, tracking and the cart; stores CSS, fonts and images locally; adds two tiny replacement scripts (event accordions, wave dividers).
3. `compare.py OUTDIR CMPDIR http://localhost:8765/drafts/squarespace/` – screenshots the copy offline and diffs it against the original.

Needs Python with playwright, beautifulsoup4 and Pillow, plus Google Chrome.
