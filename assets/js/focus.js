/* Research areas: one open topic (and its picture) at a time. */
(function () {
  'use strict';
  var list = document.querySelector('.focus');
  if (!list) return;
  var items = list.querySelectorAll('.focus-item');

  function open(item) {
    items.forEach(function (it) {
      var on = it === item;
      it.classList.toggle('is-active', on);
      it.querySelector('.focus-toggle').setAttribute('aria-expanded', on);
    });
  }

  items.forEach(function (it) {
    it.querySelector('.focus-toggle').addEventListener('click', function () { open(it); });
  });
  list.classList.add('is-ready');
  open(list.querySelector('.is-active'));
})();
