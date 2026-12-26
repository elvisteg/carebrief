// Shared header on Sanivius pages other than Home: text size works here; the bell shows the same count as Home.
(function () {
  try {
    var get = function (k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } };
    var markZ = function (n) { document.documentElement.setAttribute('data-svz', n >= 1.3 ? 'xl' : n >= 1.2 ? 'l' : 'm'); };
    markZ(+get('sanivius.size') || 1.15);
    document.addEventListener('click', function (e) {
      var a = e.target.closest && e.target.closest('[data-svsize]'); if (!a) return;
      e.preventDefault();
      var cur = +get('sanivius.size') || 1.15, nx = cur >= 1.3 ? 1.15 : cur >= 1.2 ? 1.35 : 1.25;
      localStorage.setItem('sanivius.size', JSON.stringify(nx));
      document.documentElement.style.setProperty('--zoom', nx); markZ(nx);
      a.setAttribute('aria-label', 'Text size: ' + (nx >= 1.3 ? 'largest' : nx >= 1.2 ? 'larger' : 'standard') + '. Tap to change');
    });
    var ready = function () {
      var n = +get('sanivius.unread') || 0, b = document.querySelector('.sv-badge');
      if (b && n > 0) { b.textContent = n > 9 ? '9+' : String(n); b.hidden = false; var bell = b.parentNode; bell.setAttribute('aria-label', 'Notifications, ' + n + ' new'); }
      if (get('sanivius.emailed') === 'confirmed') { var m = document.querySelector('[data-svmail]'); if (m) { m.classList.add('sv-on'); m.setAttribute('aria-label', 'Daily email: you’re subscribed'); m.title = 'Daily email: subscribed'; } }
    };
    var askBtn = function () {  // the same Ask button as Home; it opens Ask on Home and comes back here when closed
      if (document.querySelector('.sv-ask')) return;
      var logo = document.querySelector('.sv-logo'), home = (logo && logo.getAttribute('href')) || './';
      var b = document.createElement('a'); b.className = 'sv-ask'; b.href = home + '#ask'; b.setAttribute('aria-label', 'Ask Sanivius a question'); b.textContent = 'Ask';
      var wrap = document.createElement('aside'); wrap.setAttribute('aria-label', 'Ask Sanivius'); wrap.appendChild(b); document.body.appendChild(wrap);
      var lastY = window.scrollY || 0;
      window.addEventListener('scroll', function () { var y = window.scrollY || 0, d = y - lastY; if (Math.abs(d) < 8) return; b.classList.toggle('sv-away', d > 0 && y > 160 && document.activeElement !== b); lastY = y; }, { passive: true });
      b.addEventListener('focus', function () { b.classList.remove('sv-away'); });
    };
    var ready0 = ready; ready = function () { ready0(); askBtn(); };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', ready); else ready();
  } catch (e) {}
})();
