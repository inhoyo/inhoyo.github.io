/* ── Nav scroll ──────────────────────────────────────────────────────────── */
const nav = document.querySelector('.site-nav');
if (nav) {
  const tick = () => nav.classList.toggle('scrolled', window.scrollY > 40);
  window.addEventListener('scroll', tick, { passive: true });
  tick();
}

/* ── Mobile menu ─────────────────────────────────────────────────────────── */
const burger = document.querySelector('.nav-hamburger');
const mobileMenu = document.querySelector('.mobile-menu');
if (burger && mobileMenu) {
  burger.addEventListener('click', () => {
    const open = burger.classList.toggle('open');
    mobileMenu.classList.toggle('open', open);
    document.body.style.overflow = open ? 'hidden' : '';
  });
  mobileMenu.querySelectorAll('a').forEach(a => a.addEventListener('click', () => {
    burger.classList.remove('open');
    mobileMenu.classList.remove('open');
    document.body.style.overflow = '';
  }));
}

/* ── Collapsible toggles (publications / co-authored timeline) ───────────── */
document.querySelectorAll('[data-toggle-target]').forEach(btn => {
  const target = document.getElementById(btn.getAttribute('data-toggle-target'));
  if (!target) return;
  btn.addEventListener('click', () => {
    const nowHidden = !target.hidden;
    target.hidden = nowHidden;
    btn.querySelector('[data-show]').hidden = !nowHidden;
    btn.querySelector('[data-hide]').hidden = nowHidden;
  });
});

/* ── Intersection Observer — fade-up ─────────────────────────────────────── */
const fadeEls = document.querySelectorAll('.fade-up');
if (fadeEls.length) {
  const io = new IntersectionObserver(
    entries => entries.forEach(e => {
      if (e.isIntersecting) { e.target.classList.add('visible'); io.unobserve(e.target); }
    }),
    { threshold: 0.1, rootMargin: '0px 0px -40px 0px' }
  );
  fadeEls.forEach(el => io.observe(el));
}

/* ── About page: nav always scrolled ────────────────────────────────────── */
if (nav && document.body.dataset.page === 'about') {
  nav.classList.add('scrolled');
}

/* ── Reduced motion gate (all decorative motion below respects it) ──────── */
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

/* ── News: show the latest few updates, the rest on demand ───────────────── */
(() => {
  const list = document.querySelector('.news-list');
  if (!list) return;
  const rows = [...list.querySelectorAll('.news-row')];
  const LIMIT = 3;
  if (rows.length <= LIMIT) return;
  const extra = rows.slice(LIMIT);
  extra.forEach(r => { r.hidden = true; });

  const more = document.createElement('button');
  more.type = 'button';
  more.className = 'news-more btn btn-outline';
  more.setAttribute('aria-expanded', 'false');
  more.innerHTML =
    '<span data-i18n="news.more.show">Show all updates</span>' +
    '<span data-i18n="news.more.hide" hidden>Show fewer</span>';
  list.after(more);

  more.addEventListener('click', () => {
    const open = more.getAttribute('aria-expanded') !== 'true';
    more.setAttribute('aria-expanded', String(open));
    more.querySelector('[data-i18n="news.more.show"]').hidden = open;
    more.querySelector('[data-i18n="news.more.hide"]').hidden = !open;
    extra.forEach(r => { r.hidden = !open; });
    if (open && typeof anime !== 'undefined' && !reduceMotion) {
      anime({ targets: extra, opacity: [0, 1], translateY: [12, 0], delay: anime.stagger(45), duration: 500, easing: 'easeOutQuad' });
    } else if (!open) {
      list.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  });
})();
