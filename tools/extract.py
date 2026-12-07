"""Pull the content of each zoe-kessler.com project page into data/projects.js.

Usage:  python3 tools/extract.py <folder of downloaded project .html files>

Each page's Squarespace layout (rows -> columns -> blocks) is kept, so the
dark project template can reproduce side-by-side images etc. Only text,
images, galleries, video embeds and rules are kept; styling is dropped.
"""
import html
import json
import os
import re
import sys
from html.parser import HTMLParser

ORDER = [
    ('volkswagen-drivers-wanted', 'Volkswagen Drivers Wanted'),
    ('yesgood', 'Emerald Nuts: Yes Good'),
    ('uber-get-your-ride-right', 'Uber: Get your ride right'),
    ('grapes', "Welch's Grape Juice"),
    ('uberteen', 'Uber Teen Accounts'),
    ('uber-reserve-the-getaway', 'Uber Reserve, The Getaway'),
    ('pagevw', 'VW Atlas'),
    ('vw-tiguan', 'VW Tiguan'),
    ('kraft-singles', 'Kraft Singles'),
    ('lottery-lotto', 'NY Lottery: Lotto'),
    ('velveeta', 'Velveeta'),
    ('coverage-coalition', 'Coverage Coalition'),
    ('hbo', 'HBO'),
    ('supercell', 'Supercell'),
    ('hinge', 'Hinge'),
    ('dentyne', 'Dentyne Ice: Flaunt Your Breath'),
]

TEXT_TAGS = {'p', 'h1', 'h2', 'h3', 'h4', 'strong', 'em', 'b', 'i', 'br',
             'ul', 'ol', 'li', 'blockquote', 'a'}
VOID = {'br', 'img', 'input', 'meta', 'link', 'hr', 'source', 'wbr'}


def classes(attrs):
    return (dict(attrs).get('class') or '').split()


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.layouts = []        # list of root item lists
        self.stack = []          # (kind, node) per open <div>
        self.text = None         # html-block being captured
        self.text_depth = 0
        self.centered = False
        self.block = None        # current non-text block
        self.in_figcaption = False

    # ---- helpers -------------------------------------------------------
    def container(self):
        for kind, node in reversed(self.stack):
            if kind == 'col':
                return node['items']
            if kind == 'layout':
                return node
        return None

    def add(self, item):
        c = self.container()
        if c is not None:
            c.append(item)

    # ---- parser callbacks ---------------------------------------------
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = classes(attrs)

        if self.text is not None:
            if tag == 'div':
                self.text_depth += 1
            if tag in TEXT_TAGS:
                if tag == 'a' and a.get('href'):
                    href = a['href']
                    # Files under /s/ (e.g. the resume PDF) are copied into this repo, so keep
                    # them relative; other site-relative links go to the Squarespace site.
                    if href.startswith('/') and not href.startswith('//') and not href.startswith('/s/'):
                        href = 'https://zoe-kessler.com' + href
                    href = html.escape(href, quote=True)
                    self.text.append(f'<a href="{href}" target="_blank" rel="noopener">')
                else:
                    self.text.append(f'<{tag}>')
            if 'text-align:center' in (a.get('style') or '').replace(' ', ''):
                self.centered = True
            return

        if tag == 'figcaption' and self.block:
            self.in_figcaption = True
            self.block.setdefault('caption', '')
        if self.block and tag == 'img' and self.block['type'] in ('image', 'gallery'):
            src = a.get('data-src') or a.get('src')
            if src and src.startswith('http') and src not in self.block['_seen']:
                self.block['_seen'].add(src)
                self.block['images'].append({'src': src, 'alt': a.get('alt', '')})
        if self.block and tag == 'a' and self.block['type'] == 'image' and a.get('href'):
            self.block['href'] = a['href']
        if self.block and tag == 'video' and a.get('src'):
            self.block['src'] = a['src']

        if tag != 'div':
            return

        kind, node = 'other', None
        if 'sqs-layout' in cls:
            kind, node = 'layout', []
            self.layouts.append(node)
        elif 'sqs-row' in cls:
            kind, node = 'row', {'type': 'row', 'cols': []}
            self.add(node)
        elif 'sqs-col-12' not in cls and any(c.startswith('span-') for c in cls) and 'col' in cls:
            span = int(next(c for c in cls if c.startswith('span-'))[5:])
            kind, node = 'col', {'span': span, 'items': []}
            for k, n in reversed(self.stack):
                if k == 'row':
                    n['cols'].append(node)
                    break
        elif 'sqs-col-12' in cls:
            kind, node = 'col', {'span': 12, 'items': []}
            for k, n in reversed(self.stack):
                if k == 'row':
                    n['cols'].append(node)
                    break
        elif 'sqs-block' in cls:
            kind = 'block'
            if 'html-block' in cls:
                self.text, self.text_depth, self.centered = [], 0, False
                node = 'text'
            elif 'video-block' in cls:
                self.block = {'type': 'video', 'ratio': None}
            elif 'image-block' in cls:
                self.block = {'type': 'image', 'images': [], '_seen': set()}
            elif 'gallery-block' in cls:
                self.block = {'type': 'gallery', 'images': [], '_seen': set()}
            elif 'horizontalrule-block' in cls:
                self.add({'type': 'hr'})
            elif 'embed-block' in cls or 'code-block' in cls:
                self.block = {'type': 'embed'}
        if self.block and self.block['type'] == 'video':
            if a.get('data-html'):
                m = re.search(r'src="([^"]+)"', html.unescape(a['data-html']))
                if m:
                    self.block['src'] = m.group(1)
                else:
                    m = re.search(r'cite="([^"]+)"', html.unescape(a['data-html']))
                    if m:
                        self.block['link'] = m.group(1)
            m = re.search(r'padding-bottom:\s*([\d.]+)%', a.get('style') or '')
            if m and not self.block['ratio']:
                self.block['ratio'] = round(100 / float(m.group(1)), 4)
            # Squarespace-hosted video: only an HLS stream is served
            if a.get('data-config-video'):
                try:
                    cfg = json.loads(html.unescape(a['data-config-video']))
                    if cfg.get('alexandriaUrl'):
                        self.block['src'] = cfg['alexandriaUrl'].replace('{variant}', 'playlist.m3u8')
                        self.block['hls'] = True
                        if cfg.get('aspectRatio'):
                            self.block['ratio'] = round(cfg['aspectRatio'], 4)
                except ValueError:
                    pass
        self.stack.append((kind, node))

    def handle_endtag(self, tag):
        if self.text is not None:
            if tag in TEXT_TAGS and tag not in VOID:
                self.text.append(f'</{tag}>')
            if tag == 'div':
                if self.text_depth == 0:
                    body = ''.join(self.text)
                    body = re.sub(r'<p>\s*</p>', '', body).strip()
                    if body and 'squarespace.com' not in body:
                        self.add({'type': 'text', 'html': body, 'center': self.centered})
                    self.text = None
                    self.stack.pop()
                else:
                    self.text_depth -= 1
            return
        if tag == 'figcaption':
            self.in_figcaption = False
        if tag != 'div' or not self.stack:
            return
        kind, node = self.stack.pop()
        if kind == 'block' and self.block:
            b = self.block
            self.block = None
            b.pop('_seen', None)
            if b['type'] in ('image', 'gallery') and b['images']:
                if b.get('caption'):
                    b['caption'] = b['caption'].strip()
                self.add(b)
            elif b['type'] == 'video' and (b.get('src') or b.get('link')):
                self.add(b)

    def handle_data(self, data):
        if self.text is not None:
            self.text.append(html.escape(data, quote=False))
        elif self.in_figcaption and self.block:
            self.block['caption'] += data


def clean(items):
    """Drop empty rows/cols and unwrap single full-width columns."""
    out = []
    for it in items:
        if it['type'] == 'row':
            cols = [{'span': c['span'], 'items': clean(c['items'])} for c in it['cols']]
            cols = [c for c in cols if c['items']]
            if not cols:
                continue
            if len(cols) == 1:
                out.extend(cols[0]['items'])
            else:
                out.append({'type': 'row', 'cols': cols})
        else:
            out.append(it)
    return out


def sanitize(fragment):
    """Run a bare HTML fragment through the text-block sanitizer."""
    p = PageParser()
    p.layouts.append([])
    p.stack.append(('layout', p.layouts[0]))
    p.feed('<div class="sqs-block html-block"><div>' + fragment + '</div></div>')
    return p.layouts[0][0] if p.layouts[0] else None


def from_gallery_json(path):
    """Older pages are Squarespace gallery collections: read them from ?format=json."""
    d = json.load(open(path, encoding='utf-8'))
    content = []
    desc = d['collection'].get('description')
    if desc:
        t = sanitize(desc)
        if t:
            content.append(t)
    images = []

    def flush():
        if images:
            content.append({'type': 'gallery' if len(images) > 1 else 'image', 'images': images[:]})
            images.clear()

    for it in d.get('items', []):
        if it.get('recordTypeLabel') == 'video':
            o = (it.get('structuredContent') or {}).get('oembed') or {}
            m = re.search(r'src="([^"]+)"', o.get('html', ''))
            if not m:
                continue
            flush()
            ratio = round(o['width'] / o['height'], 4) if o.get('width') and o.get('height') else None
            v = {'type': 'video', 'src': html.unescape(m.group(1)), 'ratio': ratio}
            if it.get('title'):
                v['caption'] = it['title']
            content.append(v)
        elif it.get('assetUrl'):
            images.append({'src': it['assetUrl'], 'alt': it.get('title') or ''})
    flush()
    return content


def main(folder):
    projects = []
    for slug, title in ORDER:
        js = os.path.join(folder, slug + '.json')
        if os.path.exists(js) and json.load(open(js)).get('collection', {}).get('typeName') == 'gallery':
            content = from_gallery_json(js)
        else:
            p = PageParser()
            p.feed(open(os.path.join(folder, slug + '.html'), encoding='utf-8').read())
            content = []
            for layout in p.layouts:
                content.extend(clean(layout))
        projects.append({'slug': slug, 'title': title, 'content': content})
        print(f'{slug:28} {len(content):3} blocks')
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(os.path.join(here, 'data'), exist_ok=True)
    with open(os.path.join(here, 'data', 'projects.js'), 'w', encoding='utf-8') as f:
        f.write('// Generated by tools/extract.py from the live zoe-kessler.com project pages.\n')
        f.write('window.PROJECT_PAGES = ')
        json.dump(projects, f, ensure_ascii=False, indent=1)
        f.write(';\n')

    # Art page (Non-Work Work) — a Squarespace gallery collection
    art_json = os.path.join(folder, 'nonworkwork.json')
    if os.path.exists(art_json):
        content = from_gallery_json(art_json)
        print(f'{"nonworkwork":28} {len(content):3} blocks')
        with open(os.path.join(here, 'data', 'art.js'), 'w', encoding='utf-8') as f:
            f.write('// Generated by tools/extract.py from zoe-kessler.com/nonworkwork.\n')
            f.write('window.ART_PAGE = ')
            json.dump({'slug': 'nonworkwork', 'title': 'Non-Work Work', 'content': content}, f, ensure_ascii=False, indent=1)
            f.write(';\n')

    # About page
    about_html = os.path.join(folder, 'about.html')
    if os.path.exists(about_html):
        p = PageParser()
        p.feed(open(about_html, encoding='utf-8').read())
        content = []
        for layout in p.layouts:
            content.extend(clean(layout))
        print(f'{"about":28} {len(content):3} blocks')
        with open(os.path.join(here, 'data', 'about.js'), 'w', encoding='utf-8') as f:
            f.write('// Generated by tools/extract.py from zoe-kessler.com/about.\n')
            f.write('window.ABOUT_PAGE = ')
            json.dump({'slug': 'about', 'title': 'About', 'content': content}, f, ensure_ascii=False, indent=1)
            f.write(';\n')


if __name__ == '__main__':
    main(sys.argv[1])
