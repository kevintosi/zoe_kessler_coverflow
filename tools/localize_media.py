"""Copy every Squarespace-hosted image, GIF and video into media/ and point the
data files at the local copies, so the site no longer depends on Squarespace.

Usage:  python3 tools/localize_media.py

- Images are saved at up to 2000px wide (Squarespace's ?format=2000w); GIFs are
  saved as-is so they keep animating.
- Squarespace-hosted videos (HLS streams) are converted to MP4 with ffmpeg.
- Vimeo / YouTube embeds are left alone - they aren't hosted by Squarespace.
- Safe to re-run: files already in media/ are not downloaded again.
"""
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEDIA = os.path.join(ROOT, 'media')
UA = {'User-Agent': 'Mozilla/5.0'}

# Homepage covers: slug -> Squarespace image (same list as index.html)
COVERS_BASE = 'https://images.squarespace-cdn.com/content/v1/5418ab50e4b06e634ce0a908/'
COVERS = {
    'volkswagen-drivers-wanted': '1771424575228-26PLUJJST32N5DNACD7M/chrome-capture-2026-2-18+%281%29.gif',
    'yesgood': '1513966257740-DKRJUFHFOVGEMJ5O1D6G/2017-12-22+13_09_52.gif',
    'uber-get-your-ride-right': '1667849088470-QYABMYHG0A1Q8ID7CGNU/clip_AdobeExpress.gif',
    'grapes': '1542743259669-IUHQHQFX5V2KLAJCA7DR/welchsgifwebsite.gif',
    'uberteen': '1700059473189-JSW8Q87KGOJM27Q43U5W/gif+%281%29.gif',
    'uber-reserve-the-getaway': '1668789453288-L0CC169OYE3VN84K8U4G/sarah_new_AdobeExpress.gif',
    'pagevw': '1772472649995-F3WXGWKWJ1YXE3HA6S3E/chrome-capture-2026-3-2+%281%29.gif',
    'vw-tiguan': '951ab766-74f9-4e60-a1b9-ef12b83971dc/chrome-capture-2025-6-18.gif',
    'kraft-singles': '1713542447483-98NIXQCVW3TNUHMFKT78/chrome-capture-2024-3-19.gif',
    'lottery-lotto': '1527187943344-EJXVYZFXF55G9L8B8LEK/bathgif.gif',
    'velveeta': '1675447706657-243OTYOT13O55TKXR9KW/vel_AdobeExpress.gif',
    'coverage-coalition': '1513965944640-ZEVB6DUEUMX6WFPBOXNQ/2017-12-22+13_05_34.gif',
    'hbo': '75d766c6-442d-4f4c-b8ff-d8ae2e0c0480/chrome-capture-2025-11-10+%2835%29.gif',
    'supercell': '1514997369483-PG2W7M3PWRQUKAVZYV8C/boombeach.gif',
    'hinge': '1558633284923-7DHQ61KYBWI81XDV3ATN/1_Page_01.jpg',
    'dentyne': '1455813411813-5PS43PC1M7V8Q2NDPVJZ/Screen+Shot+2016-02-18+at+11.32.38+AM.png',
}

done = {}   # url -> local path (shared across pages so duplicates download once)


def safe_name(url):
    """'.../1508636901380-6GIEX.../aca animation+bandaid.gif' -> 'aca-animation-bandaid.gif'"""
    name = urllib.parse.unquote_plus(url.rstrip('/').split('/')[-1])
    base, ext = os.path.splitext(name)
    base = re.sub(r'[^A-Za-z0-9]+', '-', base).strip('-').lower() or 'image'
    return base[:60], (ext.lower() if ext else '.jpg')


def fetch(url, dest):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r, open(dest + '.part', 'wb') as f:
        while chunk := r.read(1 << 16):
            f.write(chunk)
    os.replace(dest + '.part', dest)


def localize_image(url, folder, width=2000):
    if not url.startswith('http'):
        return url
    if url in done:
        return done[url]
    os.makedirs(os.path.join(MEDIA, folder), exist_ok=True)
    base, ext = safe_name(url)
    rel = f'media/{folder}/{base}{ext}'
    n = 2
    while rel in done.values():   # two different images with the same file name
        rel = f'media/{folder}/{base}-{n}{ext}'
        n += 1
    dest = os.path.join(ROOT, rel)
    if not os.path.exists(dest):
        src = url if ext == '.gif' else f'{url}?format={width}w'
        fetch(src, dest)
    done[url] = rel
    return rel


def localize_video(item, folder):
    url = item['src']
    os.makedirs(os.path.join(MEDIA, folder), exist_ok=True)
    vid = url.rstrip('/').split('/')[-2][:8]
    rel = f'media/{folder}/video-{vid}.mp4'
    dest = os.path.join(ROOT, rel)
    if not os.path.exists(dest):
        # Squarespace's HLS needs a browser user agent and has extension-less segment
        # names; keep the highest-resolution video variant (listed last) plus the audio.
        hls_in = ['-user_agent', 'Mozilla/5.0', '-extension_picky', '0',
                  '-allowed_extensions', 'ALL', '-i', url]
        probe = subprocess.run(['ffprobe', '-v', 'error', *hls_in[:-2], '-i', url,
                                '-select_streams', 'v', '-show_entries', 'stream=index',
                                '-of', 'csv=p=0'], capture_output=True, text=True)
        # each stream is listed once per HLS program, so count unique stream indexes
        n_video = max(1, len(set(probe.stdout.split())))
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *hls_in,
                        '-map', f'0:v:{n_video - 1}', '-map', '0:a:0?',
                        '-c', 'copy', '-bsf:a', 'aac_adtstoasc', '-movflags', '+faststart', dest],
                       check=True)
    item['src'] = rel
    item.pop('hls', None)


def walk(items, folder):
    for it in items:
        t = it['type']
        if t in ('image', 'gallery'):
            for im in it['images']:
                im['src'] = localize_image(im['src'], folder)
        elif t == 'video' and it.get('hls'):
            localize_video(it, folder)
        elif t == 'row':
            for c in it['cols']:
                walk(c['items'], folder)


def load(name):
    text = open(os.path.join(ROOT, 'data', name), encoding='utf-8').read()
    head, _, body = text.partition('= ')
    return head, json.loads(body.rstrip().rstrip(';'))


def save(name, head, data):
    with open(os.path.join(ROOT, 'data', name), 'w', encoding='utf-8') as f:
        f.write(head + '= ')
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write(';\n')


def main():
    head, projects = load('projects.js')
    for p in projects:
        walk(p['content'], p['slug'])
        print(f'{p["slug"]:28} ok')
    save('projects.js', head, projects)

    for name, folder in (('about.js', 'about'), ('art.js', 'art')):
        if os.path.exists(os.path.join(ROOT, 'data', name)):
            head, page = load(name)
            walk(page['content'], folder)
            save(name, head, page)
            print(f'{folder:28} ok')

    # Homepage covers. Animated GIFs become small looping MP4s (+ a still poster
    # frame): the 16 GIFs were ~74 MB, the MP4s are a few MB, and the homepage loads all of them.
    covers = os.path.join(MEDIA, 'covers')
    os.makedirs(covers, exist_ok=True)
    for slug, path in COVERS.items():
        ext = os.path.splitext(path)[1].lower()
        if ext != '.gif':
            dest = os.path.join(covers, slug + ext)
            if not os.path.exists(dest):
                fetch(COVERS_BASE + path + '?format=1000w', dest)
            continue
        mp4, jpg = os.path.join(covers, slug + '.mp4'), os.path.join(covers, slug + '.jpg')
        if not os.path.exists(mp4):
            gif = os.path.join(covers, slug + '.gif')
            if not os.path.exists(gif):
                fetch(COVERS_BASE + path, gif)
            gif_to_mp4(gif, mp4)
            os.remove(gif)
        if not os.path.exists(jpg):
            subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', mp4,
                            '-frames:v', '1', '-q:v', '4', jpg], check=True)
    print('covers                       ok')


def gif_to_mp4(gif, mp4):
    """Silent, looping-friendly H.264 at most 960px wide (even dimensions for H.264)."""
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', gif,
                    '-movflags', '+faststart', '-an', '-c:v', 'libx264', '-preset', 'slow',
                    '-crf', '24', '-pix_fmt', 'yuv420p',
                    '-vf', "scale='trunc(min(960,iw)/2)*2':-2:flags=lanczos", mp4], check=True)


if __name__ == '__main__':
    sys.exit(main())
