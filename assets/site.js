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
      chips.forEach(function (x) { x.classList.toggle('on', x === c); });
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
})();
