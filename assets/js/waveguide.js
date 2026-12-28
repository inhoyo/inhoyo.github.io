/* One waveguide runs down the homepage margin and fills as you scroll. */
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

  function draw() {
    var ref = document.querySelector('#news .container');
    if (!ref) return;
    var text = ref.getBoundingClientRect().left + parseFloat(getComputedStyle(ref).paddingLeft);
    var x = window.innerWidth < 900 ? 10 : Math.max(24, text - 46);
    start = top(hero) + hero.offsetHeight + 30;
    end = top(footer) - 70;
    var d = 'M' + x + ' ' + start + 'L' + x + ' ' + end;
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
