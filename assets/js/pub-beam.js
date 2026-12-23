/* ── Publications: a light signal runs down the list as you scroll ────────── */
(function () {
  'use strict';

  var list = document.querySelector('.pub-list');
  if (!list || !('IntersectionObserver' in window)) return;
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  var beam = document.createElement('div');
  beam.className = 'pub-beam';
  beam.setAttribute('aria-hidden', 'true');
  beam.innerHTML = '<div class="pub-beam-fill"></div><div class="pub-beam-head"></div>';
  list.appendChild(beam);
  var fill = beam.firstChild;
  var head = beam.lastChild;
  var rows = list.querySelectorAll('.pub-row');
  var raf = 0;

  function tick() {
    var rect = list.getBoundingClientRect();
    // The signal's head sits about two thirds down the screen.
    var y = Math.max(0, Math.min(rect.height, window.innerHeight * 0.66 - rect.top));
    fill.style.transform = 'scaleY(' + (rect.height ? y / rect.height : 0) + ')';
    head.style.transform = 'translateY(' + y + 'px)';
    head.style.opacity = y > 0 ? '1' : '0';
    Array.prototype.forEach.call(rows, function (row) {
      var r = row.getBoundingClientRect();
      row.classList.toggle('is-lit', r.height > 0 && r.top - rect.top + 36 < y);
    });
    raf = requestAnimationFrame(tick);
  }

  // Only run the loop while the list is near the screen.
  new IntersectionObserver(function (entries) {
    var on = entries[entries.length - 1].isIntersecting;
    if (on && !raf) raf = requestAnimationFrame(tick);
    if (!on && raf) { cancelAnimationFrame(raf); raf = 0; }
  }, { rootMargin: '100px' }).observe(list);
})();
