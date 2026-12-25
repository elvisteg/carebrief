// Shared header on Sanivius pages other than Home: text size works here; the bell shows the same count as Home.
(function () {
  try {
    var get = function (k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } };
    document.addEventListener('click', function (e) {
      var a = e.target.closest && e.target.closest('[data-svsize]'); if (!a) return;
      e.preventDefault();
      var cur = +get('sanivius.size') || 1.15, nx = cur >= 1.3 ? 1.15 : cur >= 1.2 ? 1.35 : 1.25;
      localStorage.setItem('sanivius.size', JSON.stringify(nx));
      document.documentElement.style.setProperty('--zoom', nx);
      a.setAttribute('aria-label', 'Text size: ' + (nx >= 1.3 ? 'largest' : nx >= 1.2 ? 'larger' : 'standard') + '. Tap to change');
    });
    var ready = function () {
      var n = +get('sanivius.unread') || 0, b = document.querySelector('.sv-badge');
      if (b && n > 0) { b.textContent = n > 9 ? '9+' : String(n); b.hidden = false; var bell = b.parentNode; bell.setAttribute('aria-label', 'Notifications, ' + n + ' new'); }
      if (get('sanivius.emailed') === 'confirmed') { var m = document.querySelector('[data-svmail]'); if (m) m.hidden = true; }
    };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', ready); else ready();
  } catch (e) {}
})();
