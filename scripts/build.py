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
location.href=%(url)s;})();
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
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap">
<link rel="stylesheet" href="/assets/site.css">
</head>
<body>
{body}
<script src="/assets/site.js" defer></script>
</body>
</html>
"""


def header(back=False):
    left = (f'<a class="back-link" href="/">{t("Games", "Jogos")}</a>' if back else
            f'<nav class="links"><a href="/#games">{t("Games", "Jogos")}</a><a href="/#about">{t("About", "Sobre")}</a>'
            f'<a href="#contact">{t("Contact", "Contato")}</a></nav>')
    return f"""<header class="top"><div class="wrap top-in">
<a class="brand" href="/"><span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i><i></i></span>figaslab</a>
{left}
<div class="lang" role="group" aria-label="Language"><button type="button" data-set-lang="pt">PT</button><button type="button" data-set-lang="en">EN</button></div>
</div></header>"""


FOOTER = f"""<footer class="foot" id="contact"><div class="wrap foot-in">
<a href="/privacy.html">{t("Privacy Policy", "Política de Privacidade")}</a>
<a href="/terms.html">{t("Terms of Service", "Termos de Serviço")}</a>
<span><svg class="yt" viewBox="0 0 28 20" width="22" height="16" aria-hidden="true"><rect width="28" height="20" rx="5" fill="#FF0000"/><path d="M11 5.5v9l8-4.5z" fill="#fff"/></svg> {t("Trailers published with YouTube API Services", "Trailers publicados com YouTube API Services")}</span>
<span class="push">{t("Contact", "Contato")}: <a href="mailto:{CONTACT}">{CONTACT}</a></span>
</div></footer>"""


def badge(g, content, cls=''):
    return (f'<a class="badge {cls}" href="{esc(play_url(g, content))}" rel="noopener">'
            f'<img class="en" src="/assets/badges/play-en.png" alt="Get it on Google Play" width="180" height="54">'
            f'<img class="pt" src="/assets/badges/play-pt.png" alt="Disponível no Google Play" width="180" height="54"></a>')


def media(g, eager=False):
    """Feature graphic per language; with a trailer, a click swaps it for the YouTube player."""
    load = '' if eager else ' loading="lazy"'
    imgs = ''.join(
        f'<img class="{lg}" src="{asset(g, f"feature-{lg}.webp")}" alt="" width="1024" height="500"{load}>'
        for lg in ('en', 'pt') if (g['meta'].get(lg) or {}).get('feature'))
    vid = video(g)
    if not vid:
        return f'<div class="media">{imgs}</div>'
    label = esc(f"Play the {g['name']} trailer")
    return (f'<button type="button" class="media has-video" data-yt="{vid}" aria-label="{label}">{imgs}'
            f'<span class="play" aria-hidden="true"><svg viewBox="0 0 24 24" width="18" height="18"><path d="M8 5v14l11-7z" fill="currentColor"/></svg>Trailer</span></button>')


def game_card(g, href, cls='card', content='home'):
    cat = CATS[g['category']]
    play = esc(play_url(g, content, 'android_card'))
    return (f'<a class="{cls}" href="{esc(href)}" data-cat="{g["category"]}" data-play="{play}">'
            f'<img src="{asset(g, "icon.png")}" alt="" width="72" height="72" loading="lazy">'
            f'<span class="card-txt"><strong>{tname(g)}</strong>'
            f'<span class="tag">{t(g["tagline"]["en"], g["tagline"]["pt"])}</span>'
            f'<span class="cat">{t(cat["en"], cat["pt"])}</span></span></a>')


def build_home():
    f = FEATURED
    chips = [f'<button type="button" class="chip on" data-filter="all">{t("All", "Todos")}</button>'] + [
        f'<button type="button" class="chip" data-filter="{k}">{t(v["en"], v["pt"])}</button>'
        for k, v in CATS.items() if any(g['category'] == k for g in GAMES)]
    cards = '\n'.join(game_card(g, f'/{g["slug"]}') for g in sorted(GAMES, key=lambda g: g['name'].lower()))
    fcat = CATS[f['category']]
    n = len(GAMES)
    body = f"""{header()}
<main>
<section class="wrap featured" aria-labelledby="feat-name">
<div class="feat-card">
{media(f, eager=True)}
<div class="feat-txt">
<span class="pill">{t("Featured", "Em destaque")}</span>
<div class="feat-id"><img src="{asset(f, 'icon.png')}" alt="" width="80" height="80"><div><h1 id="feat-name">{tname(f)}</h1><span class="muted">{t(fcat['en'], fcat['pt'])} · {t("Free", "Grátis")}</span></div></div>
<p class="feat-tag">{t(f['tagline']['en'], f['tagline']['pt'])}</p>
<div class="actions">{badge(f, 'home_featured', 'not-ios')}<a class="btn ghost" href="/{f['slug']}?ficar">{t("See the game", "Ver o jogo")}</a></div>
</div>
</div>
</section>

<section class="wrap games" id="games" aria-labelledby="games-h">
<div class="sec-head"><h2 id="games-h">{t("All games", "Todos os jogos")}</h2><span class="muted">{t(f"{n} free games for Android", f"{n} jogos grátis para Android")}</span></div>
<div class="chips" role="group" aria-label="Filter">{''.join(chips)}</div>
<div class="grid">
{cards}
</div>
</section>

<section class="wrap" id="about"><div class="about">
<div><h2>{t("About figaslab", "Sobre o figaslab")}</h2>
<p>{t("figaslab is an independent studio making free board, table and puzzle games for Android.",
      "O figaslab é um estúdio independente que faz jogos grátis de tabuleiro, mesa e puzzle para Android.")}</p></div>
<div><h3>{t("Two players, no internet", "Dois jogadores, sem internet")}</h3>
<p>{t("Play a friend next to you over Bluetooth or Wi-Fi, or practise against the CPU.",
      "Jogue com quem está do lado por Bluetooth ou Wi-Fi, ou treine contra a CPU.")}</p></div>
<div><h3>{t("Trailers on YouTube", "Trailers no YouTube")}</h3>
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
    cat = CATS[g['category']]
    others = [x for x in GAMES if x is not g]
    near = related(g, 3)
    more = related(g, 4)
    rest = [x for x in sorted(others, key=lambda x: x['name'].lower()) if x not in near]
    url = f'{SITE}/{s}'
    qr = segno.make(url, error='m').svg_inline(scale=4, border=0, dark='#0f172a', light=None)
    shots = ''
    for lg in ('en', 'pt'):
        k = (g['meta'].get(lg) or {}).get('shots', 0)
        for i in range(1, k + 1):
            f = f'shot-{lg}-{i}.webp'
            w, h = Image.open(os.path.join(ROOT, 'assets', 'games', s, f)).size
            shots += f'<img class="{lg}" src="{asset(g, f)}" alt="" width="{w}" height="{h}" loading="lazy">'
    full_en = description_html((g['meta'].get('en') or {}).get('full'))
    full_pt = description_html((g['meta'].get('pt') or {}).get('full'))
    about = ''
    if full_en or full_pt:
        about = (f'<section class="wrap desc"><h2>{t("About the game", "Sobre o jogo")}</h2>'
                 f'<div class="clamp" id="desc"><div class="en">{full_en}</div><div class="pt">{full_pt or full_en}</div></div>'
                 f'<button type="button" class="link-btn" data-expand="desc">{t("Read more", "Ler mais")}</button></section>')
    near_rows = '\n'.join(
        f'<div class="row-game"><img src="{asset(x, "icon.png")}" alt="" width="56" height="56" loading="lazy">'
        f'<span class="card-txt"><strong>{tname(x)}</strong><span class="tag">{t(x["tagline"]["en"], x["tagline"]["pt"])}</span></span>'
        f'<a class="btn small" href="{esc(play_url(x, f"back_{s}", "android_back"))}" rel="noopener">{t("Get", "Instalar")}</a></div>'
        for x in near)
    rest_icons = '\n'.join(
        f'<a class="icon-tile" href="{esc(play_url(x, f"back_{s}", "android_back"))}" rel="noopener">'
        f'<img src="{asset(x, "icon.png")}" alt="" width="72" height="72" loading="lazy"><span>{tname(x)}</span></a>'
        for x in rest)
    more_cards = '\n'.join(game_card(x, f'/{x["slug"]}', 'card compact', f'more_{s}') for x in more)
    title = f"{g['name']} · figaslab"
    body = f"""<div class="state-a" aria-live="polite">
<img src="{asset(g, 'icon.png')}" alt="" width="112" height="112">
<h1>{tname(g)}</h1>
<p class="muted"><span class="spin" aria-hidden="true"></span>{t("Opening Google Play…", "Abrindo o Google Play…")}</p>
<a class="btn" href="{esc(play_url(g, s, 'android'))}">{t("Open in Google Play", "Abrir no Google Play")}</a>
</div>

<div class="state-b">
{header()}
<main class="wrap narrow">
<div class="origin"><img src="{asset(g, 'icon.png')}" alt="" width="52" height="52"><span class="card-txt"><strong>{tname(g)}</strong><span class="tag">{t("Not installed yet?", "Ainda não instalou?")}</span></span>
<a class="btn ghost small" href="{esc(play_url(g, s, 'android_back'))}">{t("Get", "Instalar")}</a></div>
<h1 class="back-h">{t(f"{len(others)} more free games from figaslab", f"Mais {len(others)} jogos grátis do figaslab")}</h1>
<p class="muted">{t("Same studio: board, table and puzzle games, all for two players with no internet needed.",
                     "Do mesmo estúdio: tabuleiro, mesa e puzzle, todos para dois jogadores sem internet.")}</p>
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
<section class="wrap hero">
<div class="hero-txt">
<img class="hero-icon" src="{asset(g, 'icon.png')}" alt="" width="120" height="120">
<h1>{tname(g)}</h1>
<span class="muted">{t(cat['en'], cat['pt'])} · {t("Free", "Grátis")} · Android</span>
<p class="feat-tag">{t(g['tagline']['en'], g['tagline']['pt'])}</p>
<div class="get desktop-only">
<div class="qr" role="img" aria-label="QR code for {esc(url)}">{qr}</div>
<div><strong>{t("Point your Android camera here", "Aponte a câmera do seu Android")}</strong>
<span class="muted small">{t("The code opens this page; on Android it goes straight to Google Play.", "O código abre esta página; no Android ela leva direto ao Google Play.")}</span>
{badge(g, s)}</div>
</div>
<div class="get ios-only">
<div><strong>{t("This game is for Android", "Este jogo é para Android")}</strong>
<span class="muted small">{t("There is no iPhone version yet. Send the link to an Android device.", "Ainda não há versão para iPhone. Mande o link para um aparelho Android.")}</span>
<div class="actions"><button type="button" class="btn" data-share="{esc(url)}" data-title="{esc(g['name'])}">{t("Share link", "Compartilhar link")}</button>
<a class="btn ghost" href="{esc(play_url(g, s, 'ios'))}" rel="noopener">{t("View on Google Play", "Ver na Google Play")}</a></div></div>
</div>
<div class="android-only">{badge(g, s)}</div>
</div>
{media(g, eager=True)}
</section>
<section class="wrap shots-sec">
<div class="shots-head"><h2>{t("Screenshots", "Telas")}</h2>
<div class="shots-nav" hidden>
<button type="button" class="shots-btn" data-dir="-1"><span class="sr en">Previous screenshots</span><span class="sr pt">Telas anteriores</span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg></button>
<button type="button" class="shots-btn" data-dir="1"><span class="sr en">Next screenshots</span><span class="sr pt">Próximas telas</span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></button>
</div></div>
<div class="shots" tabindex="0" role="region" aria-label="Screenshots">{shots}</div>
<div class="shots-rail" aria-hidden="true" hidden><i></i></div>
</section>
{about}
<section class="wrap more"><h2>{t("More games from figaslab", "Mais jogos do figaslab")}</h2><div class="grid">{more_cards}</div></section>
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
