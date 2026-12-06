# Zoe Kessler — cover flow portfolio

A dark redesign prototype of zoe-kessler.com.

- `index.html` — homepage: looping 3D cover flow of the projects (drag, scroll, arrow keys, slider)
- `project.html?p=<slug>` — project pages
- `about.html`, `art.html` — About and Non-Work Work pages
- `css/page.css`, `js/page.js` — shared style and renderer for the inner pages
- `data/*.js` — page content extracted from the live Squarespace site
- `tools/extract.py` — rebuilds `data/` from downloaded copies of the live pages

Run locally with any static server, e.g. `python3 -m http.server`.
