// Booking form on book.html.
(() => {
  // Google Apps Script web app. Its code is not part of this repository.
  const API_URL = "https://script.google.com/macros/s/AKfycbynPag7jEtBPhBurjHU_eLY6__hhZ2XPE_D_jvXfqCON0JQsnpKwDLsKzbZJKDxfg0e/exec";

  const $ = id => document.getElementById(id);
  const lang = () => document.documentElement.lang || "en";
  const t = key => (TRANSLATIONS[lang()] || TRANSLATIONS.en)["book." + key];
  const fmt = (iso, opts) => new Intl.DateTimeFormat({ de: "de-DE", ko: "ko-KR" }[lang()] || "en-GB", opts).format(new Date(iso));
  // Remembers which message an element shows, so a language switch can redraw it.
  const say = (id, key) => {
    $(id).dataset.i18n = key ? "book." + key : "";
    $(id).textContent = key ? t(key) : "";
  };
  let slots = [], chosen = null, chosenDay = null;

  function chip(label, onClick) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "bk-chip";
    b.textContent = label;
    b.setAttribute("aria-pressed", "false");
    b.onclick = () => {
      [...b.parentNode.children].forEach(c => c.setAttribute("aria-pressed", String(c === b)));
      onClick();
    };
    return b;
  }

  function pressedChip(label, pressed, onClick) {
    const b = chip(label, onClick);
    b.setAttribute("aria-pressed", String(pressed));
    return b;
  }

  // Draws days, times and the chosen slot from state.
  function draw() {
    const days = new Map();
    slots.forEach(s => {
      const key = new Date(s).toDateString();
      days.set(key, [...(days.get(key) || []), s]);
    });
    $("days").replaceChildren(...[...days].map(([key, list]) =>
      pressedChip(fmt(list[0], { weekday: "short", day: "numeric", month: "short" }), key === chosenDay, () => {
        chosenDay = key;
        chosen = null;
        say("status", "");
        draw();
      })));
    $("times").replaceChildren(...(days.get(chosenDay) || []).map(s =>
      pressedChip(fmt(s, { hour: "2-digit", minute: "2-digit" }), s === chosen, () => {
        chosen = s;
        draw();
      })));
    $("hint").hidden = days.has(chosenDay);
    say("hint", slots.length ? "selectDay" : "none");
    $("details").hidden = !chosen;
    $("chosen").textContent = chosen ? fmt(chosen, { dateStyle: "full", timeStyle: "short" }) : "";
  }

  function render() {
    chosen = chosenDay = null;
    draw();
  }

  async function load() {
    try {
      say("hint", "loading");
      slots = (await (await fetch(API_URL)).json()).slots;
      render();
    } catch {
      say("hint", "");
      say("status", "loadError");
    }
  }

  $("form").onsubmit = async e => {
    e.preventDefault();
    if (!chosen) return;
    const button = e.target.querySelector("button");
    button.disabled = true;
    say("status", "booking");
    try {
      // text/plain avoids a CORS preflight, which Apps Script cannot answer.
      const body = JSON.stringify({ ...Object.fromEntries(new FormData(e.target)), start: chosen });
      const result = await (await fetch(API_URL, { method: "POST", headers: { "Content-Type": "text/plain" }, body })).json();
      if (!result.ok) {
        await load();
        say("status", "err." + (result.code || "failed"));
        return;
      }
      slots = slots.filter(s => s !== chosen);
      e.target.reset();
      render();
      say("status", "booked");
    } catch {
      say("status", "error");
    } finally {
      button.disabled = false;
    }
  };

  $("tz").textContent = Intl.DateTimeFormat().resolvedOptions().timeZone;
  new MutationObserver(draw).observe(document.documentElement, { attributeFilter: ["lang"] });
  // Contact Google only once the visitor opens the booking panel.
  document.querySelector('[data-panel="booking-panel"]').addEventListener("click", load, { once: true });
})();
