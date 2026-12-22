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
  A 4th item lists the project's types for the filters at bottom left (`film social ooh nontrad`,
  space-separated: Film & TV, Social, Out of home, Non-traditional; labels in `CATS` further down).
  `CAT_ORDER` (same place) gives a type its own running order; Social and Out of home have one.
  The same list also builds the "All projects" grid (button bottom right; the
  chosen view is remembered for the visit via sessionStorage).
- Header on every page: name centred in caps, links stacked under it. Clicking the name
  always goes back to the reel (cover flow, All work); the "Work" link returns to the last project.
- `project.html?p=<slug>` — one template for every project page, filled by
  `js/page.js` from `data/projects.js` (`window.PROJECT_PAGES`, order = prev/next).
- `about.html` — hand-written layout (styles in `css/about.css`): photo booth
  strip pinned left on desktop, close-up leads on phones; sections for current
  role + contact, recognition, career timeline, loves/hates, press. Edit text
  there directly. `data/about.js` and the old `zk-headshots*.jpg` are unused.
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

## Hiding a project
Comment out its row in `index.html`, add `"hidden": true` to its page in `data/projects.js`, and comment
out its shots in `tools/reel.txt` (then rebuild the reel). Undo all three to bring it back.
Hidden now: Discover (`discover-turtle`), since Dec 2026.

## Publishing (live site)
- GitHub repo `kevintosi/zoe_kessler_coverflow`, branch `main`, is served by
  GitHub Pages at **zoe-kessler.com** (DNS points there; `CNAME` file). Pushing
  `main` updates the real live site in ~1 minute — only push when the owner
  asks to publish.
- Owner signs in as GitHub user `zoekessler-ecd` (has push access). GitHub CLI
  is at `~/.local/bin/gh` (not on PATH); git uses it for credentials.
- Commits use the noreply email set in this repo's git config, never a real email.
- After pushing: `~/.local/bin/gh run list -R kevintosi/zoe_kessler_coverflow -L 1`
  until the Pages run succeeds, then check zoe-kessler.com.

## Notes
- `tools/extract.py` regenerates `data/` from Squarespace and would overwrite
  hand edits — don't run it now that content is edited here.
- `netlify.toml` is left over from an earlier Netlify draft; GitHub Pages
  ignores it (its noindex header does not apply to the live site).

## Images & speed
- Keep project images web-sized: max ~1800px wide, JPEG quality ~80 (`sips -s format jpeg
  -s formatOptions 80 --resampleWidth 1800 in --out out.jpg`). Screenshots too (PNG→JPG).
- Non-Work Work: the flow shows `media/art/sm/<file>` (1100px); clicking opens the
  full-size `media/art/<file>` (2000px). A new painting needs both.
- No GIFs on project pages: convert with `swift tools/gif2mp4.swift in.gif out.mp4`, plus a
  `.jpg` poster of the same name; an `.mp4` in an image block plays as a silent loop.
- Link preview card `media/share.jpg` and the icons (`favicon.svg`, `favicon-32.png`,
  `apple-touch-icon.png`) come from `swift tools/make_share_images.swift`.
- Every `css/`, `js/` and `data/` link in the pages carries `?v=YYYYMMDD`. Bump it (all
  pages, same value) whenever those files change before publishing, so visitors' browsers
  fetch the new version instead of an old saved copy.

## Homepage reel
- The first cover is a quick-cut reel (`media/covers/reel.mp4` + `reel.jpg` poster) with the
  name laid over it; clicking it plays the reel full screen. It's not in the grid.
- Edit the cut list `tools/reel.txt` (one shot per line), then rebuild with
  `swift tools/make_reel.swift tools/reel.txt media/covers/reel.mp4`.
- Owner's rule for the reel: video only; the Hinge out-of-home stills are the one exception.
  No title or number shows under it (`bare: true`), and projects count 01–16 without it.
- `footage/` (not published, in .gitignore) holds full-quality films the owner downloaded
  from Vimeo for cutting the reel. Rebuilding the reel needs those files on this Mac.

## Visitor stats
- GoatCounter (no cookies) counts visits: dashboard at zoekessler.goatcounter.com (owner's
  account). Every page has its script line just before `</body>`; add it to any new page.
  Visits from localhost/the preview aren't counted.
