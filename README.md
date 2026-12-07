# Zoe Kessler — cover flow portfolio

A dark redesign prototype of zoe-kessler.com.

- `index.html` — homepage: looping 3D cover flow of the projects (drag, scroll, arrow keys, slider)
- `project.html?p=<slug>` — project pages
- `about.html`, `art.html` — About and Non-Work Work pages
- `css/page.css`, `js/page.js` — shared style and renderer for the inner pages
- `data/*.js` — page content extracted from the original Squarespace site
- `media/` — all images, GIFs and self-hosted video (no Squarespace dependency);
  `media/covers/` holds the homepage covers as small looping MP4s + poster frames
- `s/` — downloadable files (resume PDF)
- `tools/extract.py` — rebuilds `data/` from downloaded copies of the Squarespace pages
- `tools/localize_media.py` — downloads any remaining Squarespace media into `media/`
  and rewrites `data/` to point at it (needs `ffmpeg`)

Vimeo / YouTube videos are embedded from Vimeo / YouTube.

Run locally with any static server, e.g. `python3 -m http.server`.
