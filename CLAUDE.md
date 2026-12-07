# Zoe Kessler portfolio — notes for working on this site

Static site, no build step. Plain HTML/CSS/JS; open over any static server
(`python3 -m http.server 8000`, or the "site" preview in `.claude/launch.json`).
The owner is a creative director, not a developer: explain changes in plain
language and show them in the preview before calling something done.

## Where things live
- `js/coverflow.js` + `css/coverflow.css` — the shared 3D cover flow used by
  both the homepage and Non-Work Work. Change the look/feel here and both follow.
- `art.html` — Non-Work Work as a cover flow of the pieces in `data/art.js`
  (`fit: true`: each piece keeps its own shape; click the centre one to enlarge).
- `index.html` — homepage cover flow.
  The `projects` array (~line 35) sets which projects appear and in what order:
  `[title, '/slug', 'original-filename.ext']`. Only the third item's extension is
  used: `.gif` → the cover is `media/covers/<slug>.mp4` + `<slug>.jpg` poster;
  anything else → `media/covers/<slug><ext>`.
- `project.html?p=<slug>` — one template for every project page, filled by
  `js/page.js` from `data/projects.js` (`window.PROJECT_PAGES`, order = prev/next).
- `about.html` → `data/about.js`, same renderer.
- `css/page.css` — shared style for project and About pages (colors are CSS vars
  at the top). Keep it in step with `css/coverflow.css` (header, colors, font).
- No Instagram link anywhere: the owner doesn't want it published.
- Preview: the "site" config in `.claude/launch.json` serves the folder with the
  Mac's built-in Ruby (Python needs Apple's developer tools installed).
- `media/<slug>/` — a project's images; `media/covers/` — homepage covers.
- `s/` — downloads (resume PDF).

## Content blocks (data/*.js)
Each page is `{ slug, title, content: [...] }`; blocks:
- `{type:"text", html:"<p>…</p>", center:true|false}`
- `{type:"video", ratio:1.775, src:"https://player.vimeo.com/video/ID"}` (YouTube embed URLs work too)
- `{type:"image", images:[{src, alt}], caption:""}`
- `{type:"gallery", images:[…]}`, `{type:"row", …}` (side-by-side), `{type:"hr"}`

## Adding a new project
1. Put images in `media/<slug>/`, and a cover in `media/covers/` (a short looping
   `.mp4` + `.jpg` poster, or a single `.jpg`/`.png`).
2. Add a page object to `data/projects.js` with that slug.
3. Add a row to the `projects` array in `index.html` where it should sit in the flow.
4. Check it in the preview: homepage cover, project page, prev/next links.

## Notes
- `tools/extract.py` regenerates `data/` from Squarespace and would overwrite
  hand edits — don't run it now that content is edited here.
- `netlify.toml` sets noindex on every page (it's a draft of zoe-kessler.com);
  remove that header when this becomes the real site.
- `CNAME` points at zoe-kessler.com (GitHub Pages style).
