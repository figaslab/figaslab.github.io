"""Pull each game's store media and texts from Google Play into assets/games/<slug>/.

Run from the repo root:  python scripts/sync_play.py [slug ...]
Needs the Play deploy service account at ~/.android/release/play-store-service-account.json.

Writes, per game: icon.png (256 px), feature-<en|pt>.webp, shot-<en|pt>-<n>.webp and
meta.json (title, short/full description and YouTube trailer per language). build.py reads
only these files, so the site builds without Play access.
"""
import io
import json
import os
import sys
import time
import urllib.request

from PIL import Image
from google.oauth2 import service_account
from googleapiclient.discovery import build

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SA = os.path.expanduser('~/.android/release/play-store-service-account.json')
LANGS = {'en': ('en-US', 'en-GB', 'en-IN'), 'pt': ('pt-BR', 'pt-PT')}
MAX_SHOTS = 6


def fetch(url):
    return Image.open(io.BytesIO(urllib.request.urlopen(url).read()))


def sync_one(svc, game):
    pkg, slug = game['package'], game['slug']
    out = os.path.join(ROOT, 'assets', 'games', slug)
    os.makedirs(out, exist_ok=True)
    edit = svc.edits().insert(packageName=pkg, body={}).execute()['id']
    try:
        listings = {l['language']: l for l in
                    svc.edits().listings().list(packageName=pkg, editId=edit).execute().get('listings', [])}
        meta = {}
        for lg, prefs in LANGS.items():
            l = next((listings[k] for k in prefs if k in listings), None)
            if not l:
                continue
            imgs = lambda kind: svc.edits().images().list(
                packageName=pkg, editId=edit, language=l['language'], imageType=kind).execute().get('images', [])
            shots = imgs('phoneScreenshots')[:MAX_SHOTS]
            for i, im in enumerate(shots, 1):
                img = fetch(im['url'] + '=w1080').convert('RGB')
                img.resize((480, round(img.height * 480 / img.width)), Image.LANCZOS) \
                   .save(os.path.join(out, f'shot-{lg}-{i}.webp'), quality=80)
            feature = imgs('featureGraphic')
            if feature:
                fetch(feature[0]['url'] + '=w1024').convert('RGB') \
                    .save(os.path.join(out, f'feature-{lg}.webp'), quality=82)
            icon = imgs('icon')
            if icon and (lg == 'en' or not os.path.exists(os.path.join(out, 'icon.png'))):
                fetch(icon[0]['url'] + '=s512').convert('RGBA').resize((256, 256), Image.LANCZOS) \
                    .save(os.path.join(out, 'icon.png'), optimize=True)
            meta[lg] = {'title': l.get('title'), 'short': l.get('shortDescription'),
                        'full': l.get('fullDescription'), 'video': l.get('video') or None,
                        'shots': len(shots), 'feature': bool(feature)}
        with open(os.path.join(out, 'meta.json'), 'w', encoding='utf-8') as f:
            f.write(json.dumps(meta, ensure_ascii=False, indent=1))
        return meta
    finally:
        svc.edits().delete(packageName=pkg, editId=edit).execute()


def main():
    games = json.load(open(os.path.join(ROOT, 'games.json'), encoding='utf-8'))['games']
    only = set(sys.argv[1:])
    creds = service_account.Credentials.from_service_account_file(
        SA, scopes=['https://www.googleapis.com/auth/androidpublisher'])
    svc = build('androidpublisher', 'v3', credentials=creds, cache_discovery=False)
    for g in games:
        if only and g['slug'] not in only:
            continue
        for attempt in range(4):
            try:
                meta = sync_one(svc, g)
                print(g['slug'], {k: v['shots'] for k, v in meta.items()}, flush=True)
                break
            except Exception as ex:  # Play answers 503 now and then
                print('retry', g['slug'], str(ex)[:120], flush=True)
                time.sleep(5)
        else:
            sys.exit(f"failed: {g['slug']}")


if __name__ == '__main__':
    main()
