/* The statement under the hero lights up word by word as you scroll through it. */
(function () {
  'use strict';
  var el = document.querySelector('.statement-text');
  if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var words = [], queued = false;

  function wrap() {
    var walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), nodes = [], n;
    while ((n = walker.nextNode())) nodes.push(n);
    nodes.forEach(function (node) {
      var frag = document.createDocumentFragment();
      node.nodeValue.split(/([ \n\t]+)/).forEach(function (part) {
        if (!part.trim()) { frag.appendChild(document.createTextNode(part)); return; }
        var s = document.createElement('span');
        s.className = 'w';
        s.textContent = part;
        frag.appendChild(s);
      });
      node.parentNode.replaceChild(frag, node);
    });
    words = el.querySelectorAll('.w');
  }

  function update() {
    queued = false;
    var r = el.getBoundingClientRect(), vh = window.innerHeight;
    /* 0 as the first line comes in low, 1 once the last line reaches mid-screen */
    var p = Math.min(1, Math.max(0, (vh * 0.85 - r.top) / (vh * 0.3 + r.height)));
    var lit = p * words.length;
    for (var i = 0; i < words.length; i++) {
      words[i].style.opacity = (0.16 + 0.84 * Math.min(1, Math.max(0, lit - i))).toFixed(3);
    }
  }
  function queue() { if (!queued) { queued = true; requestAnimationFrame(update); } }

  /* a language switch replaces the text, so wrap it again */
  var mo = new MutationObserver(function () {
    mo.disconnect(); wrap(); update(); mo.observe(el, { childList: true });
  });
  wrap(); update();
  mo.observe(el, { childList: true });
  window.addEventListener('scroll', queue, { passive: true });
  window.addEventListener('resize', queue);
})();
