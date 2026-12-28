/* Research areas: one open topic (and its picture) at a time.
   When it fits the screen, the section pins and the scroll plays through the
   three topics, wiping one picture over the last. Otherwise (short screens,
   reduced motion) it is a plain click-to-open list. */
(function () {
  'use strict';
  var list = document.querySelector('.focus');
  if (!list) return;
  var section = list.closest('section');
  var head = section.querySelector('.section-head');
  var items = Array.prototype.slice.call(list.querySelectorAll('.focus-item'));
  var imgs = items.map(function (it) { return it.querySelector('.focus-img'); });
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var active = null, pinned = false, queued = false;

  function open(item) {
    if (item === active) return;
    active = item;
    items.forEach(function (it) {
      var on = it === item;
      it.classList.toggle('is-active', on);
      it.querySelector('.focus-toggle').setAttribute('aria-expanded', on);
    });
  }

  function navH() {
    var nav = document.querySelector('.site-nav');
    return nav ? nav.offsetHeight : 0;
  }
  function range() { return section.offsetHeight - (window.innerHeight - navH()); }

  /* would heading, list, longest text and picture fit on one screen? */
  function fits() {
    var rows = 0, text = 0;
    items.forEach(function (it) {
      rows += it.querySelector('h3').offsetHeight;
      text = Math.max(text, it.querySelector('p').offsetHeight + 16);
    });
    var wide = window.matchMedia('(min-width:900px)').matches;
    var above = list.getBoundingClientRect().top - head.getBoundingClientRect().top;
    var body = wide
      ? Math.max(rows + text, list.offsetHeight)
      : imgs[0].offsetHeight + 16 + rows + text + 56;   // 56: language switch
    return above + body <= window.innerHeight - navH();
  }

  function update() {
    queued = false;
    if (!pinned) return;
    var p = Math.min(1, Math.max(0, (navH() - section.getBoundingClientRect().top) / range()));
    var n = items.length, x = p * n;
    items.forEach(function (it, k) {
      it.style.setProperty('--p', Math.min(1, Math.max(0, x - k)).toFixed(3));
      if (!k) return;
      /* picture k wipes in around the boundary between topic k-1 and k */
      var t = Math.min(1, Math.max(0, (x - k + 0.25) / 0.5));
      t = t * t * (3 - 2 * t);
      imgs[k].style.clipPath = 'inset(' + ((1 - t) * 100).toFixed(2) + '% 0 0 0)';
    });
    open(items[Math.min(n - 1, Math.floor(x))]);
  }
  function queue() { if (!queued) { queued = true; requestAnimationFrame(update); } }

  function layout() {
    pinned = false;
    if (!reduce) {
      section.classList.add('is-pinned');   // measure with the pinned spacing
      pinned = fits();
      section.classList.toggle('is-pinned', pinned);
    }
    if (!pinned) imgs.forEach(function (img) { img.style.clipPath = ''; });
    queue();
  }

  items.forEach(function (it, k) {
    it.querySelector('.focus-toggle').addEventListener('click', function () {
      if (!pinned) { open(it); return; }
      var y = section.getBoundingClientRect().top + window.scrollY - navH() + range() * (k + 0.5) / items.length;
      if (window.siteScroll) window.siteScroll.scrollTo(y, { duration: 1 });
      else window.scrollTo({ top: y, behavior: 'smooth' });
    });
  });

  list.classList.add('is-ready');
  open(list.querySelector('.is-active'));
  window.addEventListener('scroll', queue, { passive: true });
  window.addEventListener('resize', layout);
  /* new language or late fonts change the text heights */
  new MutationObserver(layout).observe(document.documentElement, { attributes: true, attributeFilter: ['lang'] });
  if (document.fonts) document.fonts.ready.then(layout);
  layout();
})();
