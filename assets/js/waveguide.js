/* One waveguide runs down the homepage margin: light enters through a grating
   coupler under the hero, a directional coupler taps some off to each heading,
   and it leaves through a second grating at the end. It fills as you scroll. */
(function () {
  'use strict';
  var hero = document.querySelector('.hero');
  var footer = document.querySelector('.site-footer');
  if (!hero || !footer) return;
  var NS = 'http://www.w3.org/2000/svg';
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  var root = document.createElement('div');
  root.className = 'wg';
  root.setAttribute('aria-hidden', 'true');
  root.innerHTML = '<svg class="wg-base"><path/></svg><div class="wg-lit"><svg><path/></svg></div>';
  document.body.appendChild(root);
  var svgs = root.querySelectorAll('svg');
  var lit = root.querySelector('.wg-lit');
  var start = 0, end = 0, queued = false, timer = 0;

  function top(el) { return el.getBoundingClientRect().top + window.scrollY; }

  /* grating coupler: a taper opening into curved teeth; dir 1 opens upward */
  function grating(x, y, dir, s) {
    var d = 'M' + x + ' ' + y + 'L' + (x - 9 * s) + ' ' + (y - 16 * s * dir) +
            'M' + x + ' ' + y + 'L' + (x + 9 * s) + ' ' + (y - 16 * s * dir);
    for (var i = 0; i < 5; i++) {
      var r = (20 + i * 6) * s, a = 0.5;
      d += 'M' + (x - r * Math.sin(a)) + ' ' + (y - r * Math.cos(a) * dir) +
           'A' + r + ' ' + r + ' 0 0 ' + (dir > 0 ? 1 : 0) + ' ' + (x + r * Math.sin(a)) + ' ' + (y - r * Math.cos(a) * dir);
    }
    return d;
  }

  function draw() {
    var ref = document.querySelector('#news .container');
    if (!ref) return;
    var text = ref.getBoundingClientRect().left + parseFloat(getComputedStyle(ref).paddingLeft);
    var narrow = window.innerWidth < 900;
    var x = narrow ? 10 : Math.max(24, text - 46), s = narrow ? 0.45 : 1;
    start = top(hero) + hero.offsetHeight + 30;
    end = top(footer) - 70;
    var d = grating(x, start + 50 * s, 1, s) + 'M' + x + ' ' + (start + 50 * s) + 'L' + x + ' ' + (end - 50 * s) + grating(x, end - 50 * s, -1, s);
    if (!narrow) {
      ['#news .section-title', '#venture .section-title', '#publications .section-title', '#contact .contact-statement'].forEach(function (q) {
        var el = document.querySelector(q);
        if (!el) return;
        var y = top(el) + parseFloat(getComputedStyle(el).fontSize) * 0.55;
        /* run alongside the bus, then bend off into the heading */
        d += 'M' + (x + 6) + ' ' + (y - 150) + 'L' + (x + 6) + ' ' + (y - 70) +
             'C' + (x + 6) + ' ' + (y - 20) + ' ' + (x + 8) + ' ' + y + ' ' + (text - 14) + ' ' + y;
      });
    }
    var w = document.documentElement.clientWidth, h = Math.ceil(end + 20);
    root.style.height = h + 'px';
    svgs.forEach(function (svg) {
      svg.setAttribute('width', w); svg.setAttribute('height', h);
      svg.firstChild.setAttribute('d', d);
    });
    update();
  }

  function update() {
    queued = false;
    var y = reduce ? end + 20 : window.scrollY + window.innerHeight * 0.66;
    lit.style.height = Math.max(0, Math.min(end + 20, y)) + 'px';
  }
  function queue() { if (!queued) { queued = true; requestAnimationFrame(update); } }
  function later() { clearTimeout(timer); timer = setTimeout(draw, 120); }

  window.addEventListener('scroll', queue, { passive: true });
  window.addEventListener('resize', later);
  window.addEventListener('load', later);
  if ('ResizeObserver' in window) {
    var ro = new ResizeObserver(later);
    document.querySelectorAll('section, .hero, .statement').forEach(function (el) { ro.observe(el); });
  }
  later();
})();
