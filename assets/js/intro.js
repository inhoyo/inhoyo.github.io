/* ── Intro overlay: "Teaching light to think" plays once per browser session ──
   A pre-rendered Blender video: a light signal becomes a brain, its connections
   light up, and they flow into the LUXONNIC mark. The title is HTML, so it
   stays sharp and fits any screen.                                            */
(function () {
  'use strict';

  var SEEN_KEY = 'introSeen';
  var overlay = document.getElementById('intro');
  if (!overlay) return;
  var video = document.getElementById('introVideo');
  var skip = document.getElementById('introSkip');
  var html = document.documentElement;
  var done = false;
  var fallbackTimer = null;
  var TITLE_AT = 3.9; // seconds into the video, once the mark has formed
  var SPEED = 1.7;

  function markSeen() {
    try { sessionStorage.setItem(SEEN_KEY, '1'); } catch (e) { /* storage blocked: fine */ }
  }

  function alreadySeen() {
    try { return sessionStorage.getItem(SEEN_KEY) === '1'; } catch (e) { return false; }
  }

  function removeOverlay() {
    if (overlay.parentNode) overlay.parentNode.removeChild(overlay);
  }

  function finish() {
    if (done) return;
    done = true;
    clearTimeout(fallbackTimer);
    markSeen();
    html.classList.remove('intro-lock');
    if (video) { try { video.pause(); } catch (e) { /* ignore */ } }
    overlay.classList.add('is-hidden');
    overlay.setAttribute('aria-hidden', 'true');
    var gone = false;
    var cleanup = function () { if (!gone) { gone = true; removeOverlay(); } };
    overlay.addEventListener('transitionend', cleanup);
    setTimeout(cleanup, 1200); // safety net if transitionend never fires
  }

  // Skip entirely for returning visitors in this session, or reduced-motion users.
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (alreadySeen() || reduce || !video) {
    removeOverlay();
    return;
  }

  html.classList.add('intro-lock');
  if (skip) skip.addEventListener('click', finish);
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') finish();
  });

  // Safety net: never trap the page if playback stalls.
  fallbackTimer = setTimeout(finish, 9000);

  // Phones held upright get their own cut, so nothing is cropped away.
  var portrait = window.matchMedia && window.matchMedia('(max-aspect-ratio: 4/5)').matches;
  var base = 'assets/video/teaching-light' + (portrait ? '-portrait' : '');
  var source;
  [['mp4', 'video/mp4'], ['webm', 'video/webm']].forEach(function (f) {
    source = document.createElement('source');
    source.src = base + '.' + f[0] + '?v=3';
    source.type = f[1];
    video.appendChild(source);
  });
  source.addEventListener('error', finish); // fires when no source could be played
  video.addEventListener('error', finish);
  video.addEventListener('ended', function () { setTimeout(finish, 350); }); // let the title be read
  video.addEventListener('timeupdate', function () {
    if (video.currentTime >= TITLE_AT) overlay.classList.add('is-title-on');
  });
  video.defaultPlaybackRate = SPEED; // survives load()
  video.load();
  var p = video.play();
  if (p && typeof p.catch === 'function') {
    p.catch(function () { finish(); }); // autoplay blocked: show the landing page
  }
})();
