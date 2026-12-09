"""Build the static site from games.json and assets/games/<slug>/.

Run from anywhere:  python scripts/build.py
Writes index.html, <slug>/index.html for every game, <alias>/index.html redirects and 404.html.
To change the featured game, edit "featured" in games.json and run this again.
"""
import html
import json
import os
import re
import urllib.parse

import segno
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://figaslab.github.io'
CONTACT = 'figas.dev@gmail.com'

cfg = json.load(open(os.path.join(ROOT, 'games.json'), encoding='utf-8'))
GAMES = cfg['games']
CATS = cfg['categories']
BY_SLUG = {g['slug']: g for g in GAMES}
FEATURED = BY_SLUG[cfg['featured']]
for g in GAMES:
    p = os.path.join(ROOT, 'assets', 'games', g['slug'], 'meta.json')
    g['meta'] = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}

esc = html.escape

# Cache-busting: the query changes whenever site.css or site.js changes.
import hashlib
ASSET_V = hashlib.sha1(b''.join(open(os.path.join(ROOT, 'assets', f), 'rb').read()
                                for f in ('site.css', 'site.js'))).hexdigest()[:8]


def t(en, pt, tag='span'):
    """Both languages in the markup; CSS shows the one picked."""
    if en == pt:
        return esc(en)
    return f'<{tag} class="en">{esc(en)}</{tag}><{tag} class="pt">{esc(pt)}</{tag}>'


def name(g, lg):
    return g.get('name_pt', g['name']) if lg == 'pt' else g['name']


def tname(g):
    return t(g['name'], name(g, 'pt'))


def play_url(g, content, medium='web'):
    ref = urllib.parse.quote(f'utm_source=figaslab_site&utm_medium={medium}&utm_content={content}', safe='')
    return f"https://play.google.com/store/apps/details?id={g['package']}&referrer={ref}"


def asset(g, f):
    return f"/assets/games/{g['slug']}/{f}"


def video(g):
    for lg in ('en', 'pt'):
        v = (g['meta'].get(lg) or {}).get('video')
        if v:
            m = re.search(r'(?:v=|youtu\.be/|embed/|shorts/)([\w-]{11})', v)
            if m:
                return m.group(1)
    return None


def related(g, n):
    """Same category first, then the featured game, then catalogue order."""
    same = [x for x in GAMES if x is not g and x['category'] == g['category']]
    rest = [x for x in GAMES if x is not g and x not in same]
    if FEATURED in rest:
        rest.remove(FEATURED)
        rest.insert(0, FEATURED)
    return (same + rest)[:n]


HEAD_SCRIPT = """<script>
(function(){var d=document.documentElement,ua=navigator.userAgent,l;
try{l=localStorage.getItem('lang')}catch(e){}
d.setAttribute('data-lang',l||(/^pt/i.test(navigator.language||'')?'pt':'en'));
var bot=/bot|crawl|spider|slurp|facebookexternalhit|lighthouse|headless/i.test(ua);
var ios=/iPhone|iPad|iPod/.test(ua)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1);
d.classList.add(!bot&&/Android/i.test(ua)?'android':ios?'ios':'desktop');})();
</script>"""

# Android visitors go straight to Play, once per tab. location.href (not replace) keeps this page in
# history, so Back from Play lands here, and the second visit shows the other games instead of
# bouncing to Play again. ?ficar (or ?stay) turns the redirect off.
# The Play referrer names where the visitor came from, so Play Console splits installs by origin:
# ?src=<name> in the link wins (e.g. the Instagram bio link uses ?src=instagram); otherwise the
# in-app browsers of Instagram and Facebook are told apart by their user agent; anything else
# stays figaslab_site.
REDIRECT_SCRIPT = """<script>
(function(){var d=document.documentElement;if(!d.classList.contains('android'))return;
if(/[?&](ficar|stay)\\b/.test(location.search)){d.classList.add('stay');return;}
var k='figaslab:went:%(slug)s',went=null;try{went=sessionStorage.getItem(k)}catch(e){}
function back(){d.classList.remove('going');d.classList.add('back');}
if(went){back();return;}
try{sessionStorage.setItem(k,'1')}catch(e){}
d.classList.add('going');
addEventListener('pageshow',function(e){if(e.persisted)back();});
document.addEventListener('visibilitychange',function(){if(!document.hidden)back();});
setTimeout(back,4000);
var u=%(url)s,m=/[?&]src=([a-z0-9_-]{1,30})/i.exec(location.search),a=navigator.userAgent,s=m?m[1].toLowerCase():/Instagram/.test(a)?'instagram':/FBAN|FBAV|FB_IAB/.test(a)?'facebook':'';
if(s)u=u.replace('utm_source%%3Dfigaslab_site','utm_source%%3D'+s);
location.href=u;})();
</script>"""


def page(title, desc, body, *, canonical, image=None, extra_head=''):
    og_img = f'<meta property="og:image" content="{SITE}{image}">' if image else ''
    return f"""<!doctype html>
<html lang="en" data-lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE}{canonical}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{SITE}{canonical}">
{og_img}
<link rel="icon" href="/assets/games/{FEATURED['slug']}/icon.png">
{HEAD_SCRIPT}
{extra_head}
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Google+Sans+Flex:opsz,wght@6..144,400..700&display=swap">
<link rel="stylesheet" href="/assets/site.css?v={ASSET_V}">
</head>
<body>
{body}
<script src="/assets/site.js?v={ASSET_V}" defer></script>
</body>
</html>
"""


def icon(path, cls='ic', size=24):
    """Inline Material-style icon, decorative (the text next to it carries the meaning)."""
    return (f'<svg class="{cls}" viewBox="0 0 24 24" width="{size}" height="{size}" fill="currentColor" '
            f'aria-hidden="true" focusable="false"><path d="{path}"/></svg>')


I_BACK = 'M20 11H7.83l5.59-5.59L12 4l-8 8 8 8 1.41-1.41L7.83 13H20v-2z'
I_PREV = 'M15.41 7.41 14 6l-6 6 6 6 1.41-1.41L10.83 12z'
I_NEXT = 'M8.59 16.59 10 18l6-6-6-6-1.41 1.41L13.17 12z'
I_CHECK = 'M9 16.17 4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z'
I_PEOPLE = ('M16 11c1.66 0 2.99-1.34 2.99-3S17.66 5 16 5s-3 1.34-3 3 1.34 3 3 3zm-8 0c1.66 0 2.99-1.34 2.99-3S9.66 5 8 5 '
            '5 6.34 5 8s1.34 3 3 3zm0 2c-2.33 0-7 1.17-7 3.5V19h14v-2.5C15 14.17 10.33 13 8 13zm8 0c-.29 0-.62.02-.97.05 '
            '1.16.84 1.97 1.97 1.97 3.45V19h6v-2.5c0-2.33-4.67-3.5-7-3.5z')
I_OFFLINE = ('M19.35 10.04C18.67 6.59 15.64 4 12 4c-1.48 0-2.85.43-4.01 1.17l1.46 1.46C10.21 6.23 11.08 6 12 6c3.04 0 '
             '5.5 2.46 5.5 5.5v.5H19c1.66 0 3 1.34 3 3 0 1.13-.64 2.11-1.56 2.62l1.45 1.45C23.16 18.16 24 16.68 24 15c0-2.64'
             '-2.05-4.78-4.65-4.96zM3 5.27l2.75 2.74C2.56 8.15 0 10.77 0 14c0 3.31 2.69 6 6 6h11.73l2 2L21 20.73 4.27 4 3 '
             '5.27zM7.73 10l8 8H6c-2.21 0-4-1.79-4-4s1.79-4 4-4h1.73z')
I_TAG = ('M21.41 11.58l-9-9C12.05 2.22 11.55 2 11 2H4c-1.1 0-2 .9-2 2v7c0 .55.22 1.05.59 1.42l9 9c.36.36.86.58 1.41.58'
         '.55 0 1.05-.22 1.41-.59l7-7c.37-.36.59-.86.59-1.41 0-.55-.23-1.06-.59-1.42zM5.5 7C4.67 7 4 6.33 4 5.5S4.67 4 5.5 4'
         ' 7 4.67 7 5.5 6.33 7 5.5 7z')
I_CAT = 'M12 2l-5.5 9h11L12 2zm5.5 11c-2.49 0-4.5 2.01-4.5 4.5s2.01 4.5 4.5 4.5 4.5-2.01 4.5-4.5-2.01-4.5-4.5-4.5zM3 21.5h8v-8H3v8z'
I_PHONE = 'M17 1.01 7 1c-1.1 0-2 .9-2 2v18c0 1.1.9 2 2 2h10c1.1 0 2-.9 2-2V3c0-1.1-.9-1.99-2-1.99zM17 19H7V5h10v14z'
I_PLAYC = ('M10 16.5l6-4.5-6-4.5v9zM12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59'
           '-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8z')
I_SPARK = 'M19 9l1.25-2.75L23 5l-2.75-1.25L19 1l-1.25 2.75L15 5l2.75 1.25L19 9zm-7.5.5L9 4 6.5 9.5 1 12l5.5 2.5L9 20l2.5-5.5L17 12l-5.5-2.5zM19 15l-1.25 2.75L15 19l2.75 1.25L19 23l1.25-2.75L23 19l-2.75-1.25L19 15z'
I_SHARE = ('M18 16.08c-.76 0-1.44.3-1.96.77L8.91 12.7c.05-.23.09-.46.09-.7s-.04-.47-.09-.7l7.05-4.11c.54.5 1.25.81 2.04.81 '
           '1.66 0 3-1.34 3-3s-1.34-3-3-3-3 1.34-3 3c0 .24.04.47.09.7L8.04 9.81C7.5 9.31 6.79 9 6 9c-1.66 0-3 1.34-3 3s1.34 3 '
           '3 3c.79 0 1.5-.31 2.04-.81l7.12 4.16c-.05.21-.08.43-.08.65 0 1.61 1.31 2.92 2.92 2.92s2.92-1.31 2.92-2.92-1.31-2.92'
           '-2.92-2.92z')
I_PLAY = 'M8 5v14l11-7z'


def header(back=False):
    left = (f'<a class="back-link" href="/">{icon(I_BACK, size=20)}<span class="bl-txt">{t("All games", "Todos os jogos")}</span></a>' if back else
            f'<nav class="links" aria-label="{esc("Sections")}"><a href="/#games">{t("Games", "Jogos")}</a><a href="/#about">{t("About", "Sobre")}</a>'
            f'<a href="#contact">{t("Contact", "Contato")}</a></nav>')
    return f"""<header class="top"><div class="wrap top-in">
<a class="brand" href="/"><span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i><i></i></span>figaslab</a>
{left}
<div class="lang" role="group" aria-label="Language"><button type="button" data-set-lang="pt" lang="pt">PT</button><button type="button" data-set-lang="en" lang="en">EN</button></div>
</div></header>"""


FOOTER = f"""<footer class="foot" id="contact"><div class="wrap">
<div class="foot-top">
<a class="brand" href="/"><span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i><i></i></span>figaslab</a>
<p>{t("Free board, table and puzzle games for Android.", "Jogos grátis de tabuleiro, mesa e puzzle para Android.")}</p>
</div>
<div class="foot-in">
<a href="/privacy.html">{t("Privacy Policy", "Política de Privacidade")}</a>
<a href="/terms.html">{t("Terms of Service", "Termos de Serviço")}</a>
<a href="mailto:{CONTACT}">{CONTACT}</a>
<span class="yt-note"><svg class="yt" viewBox="0 0 28 20" width="22" height="16" aria-hidden="true"><rect width="28" height="20" rx="5" fill="#FF0000"/><path d="M11 5.5v9l8-4.5z" fill="#fff"/></svg> {t("Trailers published with YouTube API Services", "Trailers publicados com YouTube API Services")}</span>
</div>
<p class="disclaimer">{t("Google Play and the Google Play logo are trademarks of Google LLC. figaslab is an independent studio.",
                         "Google Play e o logotipo do Google Play são marcas da Google LLC. O figaslab é um estúdio independente.")}</p>
</div></footer>"""


def badge(g, content, cls='', medium='web'):
    """The official Google Play badge: every link to the store uses it, so people know where it goes."""
    return (f'<a class="badge {cls}" href="{esc(play_url(g, content, medium))}" rel="noopener">'
            f'<img class="en" src="/assets/badges/play-en.png" alt="Get it on Google Play" width="180" height="54">'
            f'<img class="pt" src="/assets/badges/play-pt.png" alt="Disponível no Google Play" width="180" height="54"></a>')


def install_btn(g, content, medium='web', cls=''):
    return badge(g, content, cls, medium)


def feature_imgs(g, eager=False):
    load = '' if eager else ' loading="lazy"'
    return ''.join(
        f'<img class="{lg}" src="{asset(g, f"feature-{lg}.webp")}" alt="" width="1024" height="500"{load}>'
        for lg in ('en', 'pt') if (g['meta'].get(lg) or {}).get('feature'))


def media(g, eager=False):
    """Feature graphic per language; with a trailer, a click swaps it for the YouTube player."""
    imgs = feature_imgs(g, eager)
    vid = video(g)
    if not vid:
        return f'<div class="media">{imgs}</div>'
    label = esc(f"Play the {g['name']} trailer")
    return (f'<button type="button" class="media has-video" data-yt="{vid}" aria-label="{label}">{imgs}'
            f'<span class="play" aria-hidden="true">{icon(I_PLAY, size=20)}Trailer</span></button>')


def cat_t(g):
    c = CATS[g['category']]
    return t(c['en'], c['pt'])


def game_card(g, href, cls='card', content='home'):
    """List card: icon, name, category, tagline. a.card + data-play drive the Android tap in site.js."""
    play = esc(play_url(g, content, 'android_card'))
    return (f'<a class="{cls}" href="{esc(href)}" data-cat="{g["category"]}" data-play="{play}">'
            f'<img class="app-icon" src="{asset(g, "icon.png")}" alt="" width="72" height="72" loading="lazy">'
            f'<span class="card-txt"><strong>{tname(g)}</strong>'
            f'<span class="cat">{cat_t(g)}</span>'
            f'<span class="tag">{t(g["tagline"]["en"], g["tagline"]["pt"])}</span></span></a>')


def feature_card(g, content):
    """Big Play-style card for the horizontal rows: feature graphic over icon, name and category."""
    play = esc(play_url(g, content, 'android_card'))
    return (f'<a class="card fcard" href="/{g["slug"]}" data-cat="{g["category"]}" data-play="{play}">'
            f'<span class="fimg">{feature_imgs(g)}</span>'
            f'<span class="frow"><img class="app-icon" src="{asset(g, "icon.png")}" alt="" width="56" height="56" loading="lazy">'
            f'<span class="card-txt"><strong>{tname(g)}</strong><span class="cat">{cat_t(g)}</span></span></span></a>')


def row_nav():
    return (f'<div class="row-nav">'
            f'<button type="button" class="round-btn" data-step="-1"><span class="sr">{t("Scroll back", "Voltar")}</span>{icon(I_PREV)}</button>'
            f'<button type="button" class="round-btn" data-step="1"><span class="sr">{t("Scroll forward", "Avançar")}</span>{icon(I_NEXT)}</button></div>')


def solo_online(g):
    """Cannon Ball has no local multiplayer: solo levels or an online duel."""
    return g.get('modes') == 'solo_online'


def mode_tags(g):
    if solo_online(g):
        return f'<li>{t("Single player", "Um jogador")}</li><li>Online</li>'
    return (f'<li>{t("2 players", "2 jogadores")}</li><li>Bluetooth</li><li>Wi-Fi</li>'
            f'<li>{t("Play vs CPU", "Contra a CPU")}</li><li>Offline</li>')


def facts(g):
    """Neutral facts only (no ratings or download counts: we don't have them)."""
    cat = CATS[g['category']]
    items = [
        (I_TAG, t('Free', 'Grátis'), t('Price', 'Preço')),
    ] + ([
        (I_PEOPLE, t('Solo or online', 'Solo ou online'), t('Single player or online duel', 'Um jogador ou duelo online')),
    ] if solo_online(g) else [
        (I_PEOPLE, t('2 players', '2 jogadores'), 'Bluetooth · Wi-Fi'),
        (I_OFFLINE, 'Offline', t('No internet needed', 'Sem internet')),
    ]) + [
        (I_CAT, t(cat['en'], cat['pt']), t('Category', 'Categoria')),
    ]
    return '<ul class="facts">' + ''.join(
        f'<li><span class="fact-v">{icon(p, size=18)}{v}</span><span class="fact-l">{l}</span></li>' for p, v, l in items) + '</ul>'


def build_home():
    f = FEATURED
    counts = {k: sum(g['category'] == k for g in GAMES) for k in CATS}
    chk = icon(I_CHECK, 'ic chk', 18)
    chips = [f'<button type="button" class="chip on" data-filter="all" aria-pressed="true">{chk}{t("All", "Todos")}<span class="n">{len(GAMES)}</span></button>'] + [
        f'<button type="button" class="chip" data-filter="{k}" aria-pressed="false">{chk}{t(v["en"], v["pt"])}<span class="n">{counts[k]}</span></button>'
        for k, v in CATS.items() if counts[k]]
    cards = '\n'.join(game_card(g, f'/{g["slug"]}', 'card item') for g in sorted(GAMES, key=lambda g: g['name'].lower()))
    row = '\n'.join(feature_card(g, 'home_row') for g in GAMES if g is not f)
    n = len(GAMES)
    body = f"""{header()}
<main>
<section class="hero home-hero" aria-labelledby="feat-name">
<div class="hero-media">{media(f, eager=True)}</div>
<div class="wrap hero-in"><div class="hero-txt">
<span class="eyebrow">{icon(I_SPARK, size=16)}{t("Featured", "Em destaque")}</span>
<div class="hero-id"><img class="app-icon hero-icon" src="{asset(f, 'icon.png')}" alt="" width="96" height="96">
<div class="hero-name"><h1 id="feat-name">{tname(f)}</h1><span class="hero-sub">{cat_t(f)} · {t("Free", "Grátis")} · Android</span></div></div>
<p class="lede">{t(f['tagline']['en'], f['tagline']['pt'])}</p>
<div class="actions">{install_btn(f, 'home_featured', cls='not-ios')}<a class="btn tonal" href="/{f['slug']}?ficar">{t("See the game", "Ver o jogo")}</a></div>
</div></div>
</section>

<section class="wrap hrow" aria-labelledby="row-h" data-scroller>
<div class="sec-head"><div><h2 id="row-h">{t("Discover more games", "Descubra mais jogos")}</h2>
<p class="sec-sub">{t("Free for Android: play solo, against the CPU or with a friend", "Grátis para Android: jogue solo, contra a CPU ou com um amigo")}</p></div>{row_nav()}</div>
<div class="hscroll fcards">{row}</div>
</section>

<section class="wrap games" id="games" aria-labelledby="games-h">
<div class="sec-head"><div><h2 id="games-h">{t("All games", "Todos os jogos")}</h2>
<p class="sec-sub">{t(f"{n} free games for Android", f"{n} jogos grátis para Android")}</p></div></div>
<div class="chips" role="group" aria-label="{esc('Filter by category')}">{''.join(chips)}</div>
<div class="grid">
{cards}
</div>
</section>

<section class="wrap about-sec" id="about" aria-labelledby="about-h">
<div class="sec-head"><div><h2 id="about-h">{t("About figaslab", "Sobre o figaslab")}</h2>
<p class="sec-sub">{t("figaslab is an independent studio making free board, table and puzzle games for Android.",
      "O figaslab é um estúdio independente que faz jogos grátis de tabuleiro, mesa e puzzle para Android.")}</p></div></div>
<div class="about">
<div class="tile"><span class="tile-ic">{icon(I_PEOPLE)}</span><h3>{t("Play a friend, no internet", "Jogue com um amigo, sem internet")}</h3>
<p>{t("Most of our games connect two phones over Bluetooth or Wi-Fi, or let you practise against the CPU.",
      "A maioria dos nossos jogos liga dois celulares por Bluetooth ou Wi-Fi, ou deixa você treinar contra a CPU.")}</p></div>
<div class="tile"><span class="tile-ic">{icon(I_TAG)}</span><h3>{t("Free to play", "Grátis para jogar")}</h3>
<p>{t("Every game is free to download on Google Play for Android phones and tablets.",
      "Todos os jogos são grátis na Google Play, para celulares e tablets Android.")}</p></div>
<div class="tile"><span class="tile-ic">{icon(I_PLAYC)}</span><h3>{t("Trailers on YouTube", "Trailers no YouTube")}</h3>
<p>{t("We publish a gameplay trailer of each game on YouTube, linked from its Google Play page. Our upload tool uses YouTube API Services; see our ",
      "Publicamos um trailer de cada jogo no YouTube, linkado na página dele na Google Play. Nossa ferramenta de envio usa YouTube API Services; veja a ")}<a href="/privacy.html#youtube">{t("Privacy Policy", "Política de Privacidade")}</a>.</p></div>
</div></section>
</main>
{FOOTER}"""
    desc = 'figaslab makes free board, table and puzzle games for Android. Play a friend next to you over Bluetooth or Wi-Fi, no internet needed.'
    return page('figaslab · free board and puzzle games for Android', desc, body, canonical='/',
                image=asset(f, 'feature-en.webp'))


def description_html(text):
    paras = [p.strip() for p in re.split(r'\n\s*\n', text or '') if p.strip()]
    return ''.join(f'<p>{esc(p).replace(chr(10), "<br>")}</p>' for p in paras)


def build_game(g):
    s = g['slug']
    others = [x for x in GAMES if x is not g]
    near = related(g, 3)
    more = related(g, 6)
    rest = [x for x in sorted(others, key=lambda x: x['name'].lower()) if x not in near]
    url = f'{SITE}/{s}'
    qr = segno.make(url, error='m').svg_inline(scale=4, border=0, dark='#1f1f1f', light=None)
    shots = ''
    for lg in ('en', 'pt'):
        k = (g['meta'].get(lg) or {}).get('shots', 0)
        for i in range(1, k + 1):
            f = f'shot-{lg}-{i}.webp'
            w, h = Image.open(os.path.join(ROOT, 'assets', 'games', s, f)).size
            shape = ' land' if w > h else ''
            shots += f'<img class="{lg}{shape}" src="{asset(g, f)}" alt="" width="{w}" height="{h}" loading="lazy">'
    full_en = description_html((g['meta'].get('en') or {}).get('full'))
    full_pt = description_html((g['meta'].get('pt') or {}).get('full'))
    about = ''
    if full_en or full_pt:
        about = (f'<section class="desc" aria-labelledby="desc-h"><h2 id="desc-h">{t("About this game", "Sobre este jogo")}</h2>'
                 f'<p class="desc-lede">{t(g["tagline"]["en"], g["tagline"]["pt"])}</p>'
                 f'<div class="clamp" id="desc"><div class="en">{full_en}</div><div class="pt">{full_pt or full_en}</div></div>'
                 f'<button type="button" class="link-btn" data-expand="desc">{t("Read more", "Ler mais")}{icon(I_NEXT, size=20)}</button>'
                 f'<ul class="tags"><li>{cat_t(g)}</li>{mode_tags(g)}</ul></section>')
    near_rows = '\n'.join(
        f'<div class="row-game"><img class="app-icon" src="{asset(x, "icon.png")}" alt="" width="56" height="56" loading="lazy">'
        f'<span class="card-txt"><strong>{tname(x)}</strong><span class="cat">{cat_t(x)}</span><span class="tag">{t(x["tagline"]["en"], x["tagline"]["pt"])}</span></span>'
        f'{badge(x, f"back_{s}", "small", "android_back")}</div>'
        for x in near)
    rest_icons = '\n'.join(
        f'<a class="icon-tile" href="{esc(play_url(x, f"back_{s}", "android_back"))}" rel="noopener">'
        f'<img class="app-icon" src="{asset(x, "icon.png")}" alt="" width="72" height="72" loading="lazy"><span>{tname(x)}</span></a>'
        for x in rest)
    more_cards = '\n'.join(game_card(x, f'/{x["slug"]}', 'card compact', f'more_{s}') for x in more)
    title = f"{g['name']} · figaslab"
    body = f"""<div class="state-a" aria-live="polite">
<img class="app-icon" src="{asset(g, 'icon.png')}" alt="" width="112" height="112">
<h1>{tname(g)}</h1>
<p class="muted"><span class="spin" aria-hidden="true"></span>{t("Opening Google Play…", "Abrindo o Google Play…")}</p>
<a class="btn install" href="{esc(play_url(g, s, 'android'))}">{t("Open in Google Play", "Abrir no Google Play")}</a>
</div>

<div class="state-b">
{header()}
<main class="wrap narrow">
<div class="origin"><img class="app-icon" src="{asset(g, 'icon.png')}" alt="" width="56" height="56"><span class="card-txt"><strong>{tname(g)}</strong><span class="tag">{t("Not installed yet?", "Ainda não instalou?")}</span></span>
{badge(g, s, 'small', 'android_back')}</div>
<h1 class="back-h">{t(f"{len(others)} more free games from figaslab", f"Mais {len(others)} jogos grátis do figaslab")}</h1>
<p class="muted">{t("Same studio: free board, table and puzzle games to play solo or with a friend.",
                     "Do mesmo estúdio: jogos grátis de tabuleiro, mesa e puzzle, para jogar solo ou com um amigo.")}</p>
<h2 class="kicker">{t(f"If you like {g['name']}", f"Se você gosta de {name(g, 'pt')}")}</h2>
<div class="rows">{near_rows}</div>
<h2 class="kicker">{t("All games", "Todos os jogos")}</h2>
<div class="icon-grid">{rest_icons}</div>
</main>
{FOOTER}
</div>

<div class="full">
{header(back=True)}
<main>
<section class="hero game-hero" aria-labelledby="game-h">
<div class="hero-media">{media(g, eager=True)}</div>
<div class="wrap hero-in"><div class="hero-txt">
<div class="hero-id"><img class="app-icon hero-icon" src="{asset(g, 'icon.png')}" alt="" width="96" height="96">
<div class="hero-name"><h1 id="game-h">{tname(g)}</h1><a class="studio" href="/">figaslab</a><span class="hero-sub">{t("Android phones and tablets", "Celulares e tablets Android")}</span></div></div>
{facts(g)}
<div class="cta desktop-only">{install_btn(g, s)}<span class="cta-note">{icon(I_PHONE, size=18)}{t("Free for Android phones and tablets", "Grátis para celulares e tablets Android")}</span></div>
<div class="cta android-only">{install_btn(g, s, cls='wide')}</div>
<div class="get ios-only">
<div><strong>{t("This game is for Android", "Este jogo é para Android")}</strong>
<span class="small">{t("There is no iPhone version yet. Send the link to an Android device.", "Ainda não há versão para iPhone. Mande o link para um aparelho Android.")}</span>
<div class="actions"><button type="button" class="btn install" data-share="{esc(url)}" data-title="{esc(g['name'])}">{icon(I_SHARE, size=18)}{t("Share link", "Compartilhar link")}</button>
<a class="btn tonal" href="{esc(play_url(g, s, 'ios'))}" rel="noopener">{t("View on Google Play", "Ver na Google Play")}</a></div></div>
</div>
</div></div>
</section>

<div class="wrap detail">
<div class="main-col">
<section class="shots-sec" aria-labelledby="shots-h">
<h2 id="shots-h">{t("Screenshots", "Telas")}</h2>
<div class="shots-frame">
<div class="shots" tabindex="0" role="region" aria-label="Screenshots">{shots}</div>
<div class="shots-nav" hidden>
<button type="button" class="shots-btn round-btn prev" data-dir="-1"><span class="sr en">Previous screenshots</span><span class="sr pt">Telas anteriores</span>{icon(I_PREV)}</button>
<button type="button" class="shots-btn round-btn next" data-dir="1"><span class="sr en">Next screenshots</span><span class="sr pt">Próximas telas</span>{icon(I_NEXT)}</button>
</div>
</div>
<div class="shots-rail" aria-hidden="true" hidden><i></i></div>
</section>
{about}
</div>
<aside class="side-col">
<div class="get desktop-only qr-card">
<div class="qr" role="img" aria-label="QR code for {esc(url)}">{qr}</div>
<div><strong>{t("Install on your phone", "Instale no seu celular")}</strong>
<span class="small">{t("Point your Android camera at the code. It opens this page, which goes straight to Google Play.", "Aponte a câmera do Android para o código. Ele abre esta página, que leva direto ao Google Play.")}</span>
{badge(g, s)}</div>
</div>
<section class="more hrow" aria-labelledby="more-h" data-scroller>
<div class="sec-head"><h2 id="more-h">{t("More games from figaslab", "Mais jogos do figaslab")}</h2>{row_nav()}</div>
<div class="hscroll more-list">{more_cards}</div>
</section>
</aside>
</div>
</main>
{FOOTER}
</div>"""
    desc = f"{g['name']}: {g['tagline']['en']} Free for Android."
    redirect = REDIRECT_SCRIPT % {'slug': s, 'url': json.dumps(play_url(g, s, 'android'))}
    return page(title, desc, body, canonical=f'/{s}', image=asset(g, 'feature-en.webp'), extra_head=redirect)


def build_alias(slug):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>figaslab</title>
<link rel="canonical" href="{SITE}/{slug}">
<meta http-equiv="refresh" content="0; url=/{slug}">
<script>location.replace('/{slug}'+location.search);</script>
</head><body><a href="/{slug}">{SITE}/{slug}</a></body></html>
"""


def build_404():
    known = sorted({g['slug'] for g in GAMES} | {a for g in GAMES for a in g.get('aliases', [])})
    body = f"""{header()}
<main class="wrap notfound">
<h1>{t("Page not found", "Página não encontrada")}</h1>
<p class="muted">{t("This address does not exist.", "Este endereço não existe.")} <a href="/">{t("See all games", "Ver todos os jogos")}</a></p>
</main>
{FOOTER}
<script>(function(){{var k={json.dumps(known)},p=location.pathname.replace(/^\\/+|\\/+$/g,'').toLowerCase();
if(k.indexOf(p)>=0)location.replace('/'+p+location.search);}})();</script>"""
    return page('figaslab · page not found', 'Page not found', body, canonical='/')


def write(rel, text):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)


def main():
    missing = [g['slug'] for g in GAMES if not g['meta']]
    if missing:
        raise SystemExit(f'run scripts/sync_play.py first, no meta.json for: {missing}')
    out = {'index.html': build_home(), '404.html': build_404()}
    for g in GAMES:
        out[f"{g['slug']}/index.html"] = build_game(g)
        for a in g.get('aliases', []):
            out[f'{a}/index.html'] = build_alias(g['slug'])
    for rel, text in out.items():
        write(rel, text)
    print(f'{len(out)} pages, featured: {FEATURED["slug"]}')


if __name__ == '__main__':
    main()
