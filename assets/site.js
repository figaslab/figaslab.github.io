(function () {
  var d = document.documentElement;

  // language toggle (initial pick happens in the <head> script)
  document.querySelectorAll('[data-set-lang]').forEach(function (b) {
    b.addEventListener('click', function () {
      var l = b.getAttribute('data-set-lang');
      d.setAttribute('data-lang', l);
      try { localStorage.setItem('lang', l); } catch (e) {}
    });
  });

  // category filter on the home page
  var chips = document.querySelectorAll('[data-filter]');
  chips.forEach(function (c) {
    c.addEventListener('click', function () {
      var f = c.getAttribute('data-filter');
      chips.forEach(function (x) { x.classList.toggle('on', x === c); x.setAttribute('aria-pressed', x === c ? 'true' : 'false'); });
      document.querySelectorAll('.games .card').forEach(function (card) {
        card.hidden = f !== 'all' && card.getAttribute('data-cat') !== f;
      });
    });
  });

  // Android: a tap on a game card opens its Play listing (the tap allows it) and moves this tab to
  // the game's page, so Back from Play lands on that game. Following the plain link instead would
  // make the game page jump to Play on its own, and Chrome drops such a page from history.
  if (d.classList.contains('android')) {
    document.querySelectorAll('a.card[data-play]').forEach(function (a) {
      a.addEventListener('click', function (e) {
        if (e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey) return;
        e.preventDefault();
        var page = a.getAttribute('href').replace(/\/?$/, '/') + '?ficar';
        if (window.open(a.getAttribute('data-play'), '_blank')) {
          setTimeout(function () { location.href = page; }, 50);
        } else {
          location.href = page;
        }
      });
    });
  }

  // trailer: the feature graphic turns into the YouTube player on click
  document.querySelectorAll('[data-yt]').forEach(function (m) {
    m.addEventListener('click', function () {
      if (m.querySelector('iframe')) return;
      var f = document.createElement('iframe');
      f.src = 'https://www.youtube-nocookie.com/embed/' + m.getAttribute('data-yt') + '?autoplay=1&rel=0';
      f.allow = 'autoplay; encrypted-media; picture-in-picture';
      f.allowFullscreen = true;
      f.title = 'Trailer';
      m.appendChild(f);
    });
  });

  // "read more" on the game description
  document.querySelectorAll('[data-expand]').forEach(function (b) {
    var box = document.getElementById(b.getAttribute('data-expand'));
    if (!box) return;
    b.addEventListener('click', function () { box.classList.add('open'); b.remove(); });
  });

  // iPhone: share the page link to an Android device
  document.querySelectorAll('[data-share]').forEach(function (b) {
    b.addEventListener('click', function () {
      var url = b.getAttribute('data-share');
      if (navigator.share) {
        navigator.share({ title: b.getAttribute('data-title'), url: url }).catch(function () {});
      } else if (navigator.clipboard) {
        navigator.clipboard.writeText(url).then(function () {
          b.textContent = d.getAttribute('data-lang') === 'pt' ? 'Link copiado' : 'Link copied';
        });
      }
    });
  });
  // screenshot strip: prev/next buttons and a position rail instead of the native scrollbar
  document.querySelectorAll('.shots-sec').forEach(function (sec) {
    var strip = sec.querySelector('.shots'), nav = sec.querySelector('.shots-nav');
    if (!strip || !nav) return;
    var prev = nav.querySelector('[data-dir="-1"]'), next = nav.querySelector('[data-dir="1"]');
    var rail = sec.querySelector('.shots-rail'), thumb = rail && rail.firstElementChild;
    var reduce = window.matchMedia('(prefers-reduced-motion: reduce)'), raf = 0;
    function visible() {
      return [].filter.call(strip.querySelectorAll('img'), function (i) { return i.getClientRects().length > 0; });
    }
    function update() {
      raf = 0;
      var sw = strip.scrollWidth, cw = strip.clientWidth, sl = strip.scrollLeft, over = sw - cw > 2;
      nav.hidden = !over;
      if (rail) rail.hidden = !over;
      prev.disabled = sl <= 2;
      next.disabled = sl + cw >= sw - 2;
      if (thumb && over) { thumb.style.width = (cw / sw * 100) + '%'; thumb.style.left = (sl / sw * 100) + '%'; }
    }
    function queue() { if (!raf) raf = requestAnimationFrame(update); }
    function step(dir) {
      var sl = strip.scrollLeft, cw = strip.clientWidth, list = visible(), t = null, k;
      if (dir > 0) {
        for (k = 0; k < list.length; k++) {
          if (list[k].offsetLeft > sl + 2 && list[k].offsetLeft + list[k].offsetWidth > sl + cw + 2) { t = list[k]; break; }
        }
      } else {
        for (k = 0; k < list.length; k++) {
          if (list[k].offsetLeft >= sl - cw - 2 && list[k].offsetLeft < sl - 2) { t = list[k]; break; }
        }
      }
      strip.scrollTo({ left: t ? t.offsetLeft : (dir > 0 ? strip.scrollWidth : 0), behavior: reduce.matches ? 'auto' : 'smooth' });
    }
    prev.addEventListener('click', function () { step(-1); });
    next.addEventListener('click', function () { step(1); });
    strip.addEventListener('scroll', queue, { passive: true });
    strip.querySelectorAll('img').forEach(function (i) { i.addEventListener('load', queue); });
    if (window.ResizeObserver) new ResizeObserver(queue).observe(strip); else window.addEventListener('resize', queue);
    new MutationObserver(function () { strip.scrollLeft = 0; queue(); })
      .observe(d, { attributes: true, attributeFilter: ['data-lang'] });
    update();
  });

  // horizontal rows (home "Discover", "More games"): prev/next buttons scroll by most of a view
  document.querySelectorAll('[data-scroller]').forEach(function (sec) {
    var strip = sec.querySelector('.hscroll'), btns = sec.querySelectorAll('[data-step]');
    if (!strip || !btns.length) return;
    var reduce = window.matchMedia('(prefers-reduced-motion: reduce)'), raf = 0;
    function update() {
      raf = 0;
      var sl = strip.scrollLeft, max = strip.scrollWidth - strip.clientWidth;
      btns.forEach(function (b) { b.disabled = b.getAttribute('data-step') < 0 ? sl <= 2 : sl >= max - 2; });
    }
    function queue() { if (!raf) raf = requestAnimationFrame(update); }
    btns.forEach(function (b) {
      b.addEventListener('click', function () {
        strip.scrollBy({ left: b.getAttribute('data-step') * strip.clientWidth * 0.9, behavior: reduce.matches ? 'auto' : 'smooth' });
      });
    });
    strip.addEventListener('scroll', queue, { passive: true });
    if (window.ResizeObserver) new ResizeObserver(queue).observe(strip); else window.addEventListener('resize', queue);
    update();
  });
})();
