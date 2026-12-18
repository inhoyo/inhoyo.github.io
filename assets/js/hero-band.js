/* Hero band: endless auto-scroll (px/s). Horizontal swipeable rows on phones,
   vertical columns on desktop. Pauses while the visitor touches/hovers. */
(function () {
  var band = document.getElementById('heroBand');
  if (!band) return;
  var cols = [].slice.call(band.querySelectorAll('.hb-col'));
  var mq = window.matchMedia('(max-width:768px)');
  var reduce = window.matchMedia('(prefers-reduced-motion:reduce)').matches;
  var SPEED = { mobile: 70, desktop: 90 };

  cols.forEach(function (col) {
    var track = col.firstElementChild;
    [].slice.call(track.children).forEach(function (el) {
      var c = el.cloneNode(true);
      c.setAttribute('aria-hidden', 'true');
      if (c.tagName === 'IMG') c.alt = '';
      track.appendChild(c);
    });
    col._pos = 0; col._hold = 0;
  });

  function horiz() { return mq.matches; }
  function half(col) { return (horiz() ? col.scrollWidth : col.scrollHeight) / 2; }
  function get(col) { return horiz() ? col.scrollLeft : col.scrollTop; }
  function set(col, v) { if (horiz()) col.scrollLeft = v; else col.scrollTop = v; }

  var hover = false, last = 0;
  band.addEventListener('mouseenter', function () { hover = true; });
  band.addEventListener('mouseleave', function () { hover = false; });
  cols.forEach(function (col) {
    var hold = function () { col._hold = performance.now() + 1800; };
    ['touchstart', 'pointerdown', 'wheel'].forEach(function (e) {
      col.addEventListener(e, hold, { passive: true });
    });
    col.addEventListener('scroll', function () {
      // keep the user's own swipes inside the looped range
      if (performance.now() < col._hold) {
        var h = half(col), p = get(col);
        if (h > 0 && p >= h) set(col, p - h);
        else if (h > 0 && p <= 0) set(col, p + h);
      }
    }, { passive: true });
  });

  function tick(t) {
    var dt = Math.min((t - (last || t)) / 1000, 0.1); last = t;
    var v = (horiz() ? SPEED.mobile : SPEED.desktop);
    cols.forEach(function (col, i) {
      var h = half(col);
      if (!h) return;
      if (t < col._hold || (hover && !horiz())) { col._pos = get(col); return; }
      var dir = col.dataset.dir === 'rev' ? -1 : 1;
      col._pos = ((col._pos + dir * v * dt) % h + h) % h;
      set(col, col._pos);
    });
    requestAnimationFrame(tick);
  }
  if (!reduce) requestAnimationFrame(tick);
  else cols.forEach(function (c) { c.style.overflow = horiz() ? 'auto' : 'hidden'; });
})();
