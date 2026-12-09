# figaslab.github.io

Static site served by GitHub Pages: the game catalogue at `/` and one page per game at `/<slug>`
(e.g. `/sinuca`). On Android a game page goes straight to Google Play (once per tab; Back from Play
shows the other games); on iPhone, Windows and Mac it stays as a normal page.

## Change the featured game

Edit `"featured"` in `games.json`, then run `python scripts/build.py` and commit the result.

## Add a game or refresh the store media

1. Add the game to `games.json` (`slug`, `package`, `name`, `category`, `tagline` in en/pt).
2. `python scripts/sync_play.py <slug>` pulls icon, feature graphic, screenshots, description and
   trailer from the Play listing into `assets/games/<slug>/` (needs the Play deploy service account).
3. `python scripts/build.py` regenerates every page.

## Preview locally

`python -m http.server 8080` in the repo root, then open http://localhost:8080. On a phone over USB:
`adb reverse tcp:8080 tcp:8080` and open the same address in Chrome. `/<slug>?ficar` keeps an Android
visitor on the page instead of sending them to Play.
