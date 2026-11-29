import { getCountdown } from './countdown.js';
import { WEDDING_START, VENUE_UTC_OFFSET_MINUTES, RSVP_ENDPOINT, MUSIC_SRC, SPOTIFY_EMBED_URL } from './config.js';

const root = document.documentElement;
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const $ = (sel, scope = document) => scope.querySelector(sel);
const $$ = (sel, scope = document) => [...scope.querySelectorAll(sel)];

/* ---------------------------------------------------------------- lace doors */

const intro = $('#intro');
const topbar = $('.topbar');
const main = $('#main');
const doorBtn = $('.intro__door');
let opening = false;
let openTimer;
let autoLetterTimer;

function showIntro() {
  window.clearTimeout(openTimer);
  window.clearTimeout(autoLetterTimer);
  if (menu.open) menu.close();
  closeMusicDrawer();
  setEnvelopeOpen(false);
  root.classList.remove('intro-done', 'is-revealed');
  root.classList.add('intro-active');
  intro.classList.remove('is-opening');
  intro.classList.add('is-returning');
  intro.querySelector('.intro__stage').style.removeProperty('--push');
  main.inert = true;
  topbar.inert = true;
  opening = false;
  window.scrollTo({ top: 0, behavior: 'instant' });
  doorBtn.focus({ preventScroll: true });
}

function finishIntro() {
  root.classList.add('intro-done');
  root.classList.remove('intro-active');
  intro.classList.remove('is-returning');
  main.inert = false;
  topbar.inert = false;
}

function scheduleAutoOpen(delayMs) {
  window.clearTimeout(autoLetterTimer);
  autoLetterTimer = window.setTimeout(() => {
    if (envelope.dataset.open !== 'true') setEnvelopeOpen(true);
  }, delayMs);
}

// Smallest zoom placing every viewport corner inside the arched doorway of frame.webp (720x1040).
function pushScale(stage) {
  const door = doorBtn.getBoundingClientRect();
  const k = door.width / 720;
  const left = door.left + 54 * k;
  const right = door.left + 666 * k;
  const spring = door.top + 324 * k;
  const bottom = door.bottom;
  const cx = (left + right) / 2;
  const rx = (right - left) / 2;
  const ry = 190 * k;
  const oy = (spring + bottom) / 2;
  const inside = (x, y) => x >= left && x <= right && y <= bottom &&
    (y >= spring || ((x - cx) / rx) ** 2 + ((y - spring) / ry) ** 2 <= 1);
  const corners = [[0, 0], [innerWidth, 0], [0, innerHeight], [innerWidth, innerHeight]];
  const fits = (s) => corners.every(([x, y]) => inside(cx + (x - cx) / s, oy + (y - oy) / s));
  let lo = 1;
  let hi = 40;
  while (hi - lo > 0.01) {
    const mid = (lo + hi) / 2;
    if (fits(mid)) hi = mid; else lo = mid;
  }
  stage.style.setProperty('--ox', `${cx}px`);
  stage.style.setProperty('--oy', `${oy}px`);
  return (hi * 1.04).toFixed(3);
}

function openDoors({ immediate = false } = {}) {
  if (opening && !immediate) return;
  opening = true;
  intro.classList.remove('is-returning');
  if (immediate) {
    window.clearTimeout(openTimer);
    finishIntro();
    main.focus({ preventScroll: true });
    scheduleAutoOpen(reduceMotion.matches ? 50 : 250);
    return;
  }
  startLocalMusicIfConfigured();
  const stage = $('.intro__stage', intro);
  stage.style.setProperty('--push', pushScale(stage));
  intro.classList.add('is-opening');
  requestAnimationFrame(() => root.classList.add('is-revealed'));
  openTimer = window.setTimeout(() => {
    finishIntro();
    main.focus({ preventScroll: true });
    scheduleAutoOpen(reduceMotion.matches ? 80 : 650);
  }, reduceMotion.matches ? 650 : 3200);
}

intro.addEventListener('click', () => openDoors());
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && root.classList.contains('intro-active')) openDoors({ immediate: true });
});

$('.doors-btn').addEventListener('click', showIntro);
$('.menu__doors').addEventListener('click', showIntro);
$('.footer__replay').addEventListener('click', showIntro);

/* ---------------------------------------------------------------- vinyl music player */

const musicBtn = $('.music-btn');
const musicDrawer = $('#music-drawer');
const spotifySlot = $('[data-spotify-slot]', musicDrawer);
const localControls = $('.music-drawer__local', musicDrawer);
const localToggle = $('.music-drawer__toggle', musicDrawer);
const spotifyLink = $('.music-drawer__link', musicDrawer);
let audio = null;
let spotifyLoaded = false;

if (MUSIC_SRC) {
  audio = new Audio(MUSIC_SRC);
  audio.loop = true;
  audio.volume = 0.5;
  localControls.hidden = false;
  spotifySlot.hidden = true;
  spotifyLink.hidden = true;
  audio.addEventListener('play', () => setMusicPlayingUI(true));
  audio.addEventListener('pause', () => setMusicPlayingUI(false));
}

function setMusicPlayingUI(playing) {
  musicBtn.classList.toggle('is-playing', playing);
  musicDrawer.classList.toggle('is-playing', playing);
  localToggle.textContent = playing ? 'Pause' : 'Play';
}

function startLocalMusicIfConfigured() {
  if (!audio || !audio.paused) return;
  audio.play().catch(() => {});
}

function openMusicDrawer() {
  if (!MUSIC_SRC && !spotifyLoaded) {
    const iframe = document.createElement('iframe');
    iframe.src = SPOTIFY_EMBED_URL;
    iframe.title = "Can't Help Falling in Love by Elvis Presley on Spotify";
    iframe.allow = 'autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture';
    iframe.loading = 'lazy';
    spotifySlot.append(iframe);
    spotifyLoaded = true;
  }
  musicDrawer.hidden = false;
  musicBtn.setAttribute('aria-expanded', 'true');
  musicBtn.classList.add('is-open');
}

function closeMusicDrawer() {
  musicDrawer.hidden = true;
  musicBtn.setAttribute('aria-expanded', 'false');
  musicBtn.classList.remove('is-open');
}

musicBtn.addEventListener('click', () => {
  if (musicDrawer.hidden) openMusicDrawer();
  else closeMusicDrawer();
});
$('.music-drawer__close').addEventListener('click', closeMusicDrawer);
localToggle.addEventListener('click', () => {
  if (!audio) return;
  if (audio.paused) audio.play().catch(() => {});
  else audio.pause();
});
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && !musicDrawer.hidden) closeMusicDrawer();
});

/* ---------------------------------------------------------------- menu dialog */

const menu = $('#menu');
const menuBtn = $('.menu-btn');

menuBtn.addEventListener('click', () => {
  closeMusicDrawer();
  menu.showModal();
  menuBtn.setAttribute('aria-expanded', 'true');
  root.classList.add('menu-open');
});
menu.addEventListener('close', () => {
  menuBtn.setAttribute('aria-expanded', 'false');
  root.classList.remove('menu-open');
});
$('.menu__close').addEventListener('click', () => menu.close());
for (const link of $$('a', menu)) link.addEventListener('click', () => menu.close());

/* ---------------------------------------------------------------- toggleable olive / rose-red letter */

const letter = $('#letter');
const envelope = $('.envelope', letter);
const pocket = $('.envelope__pocket', letter);
const letterSheet = $('#invite-card');
const rsvpCard = $('.rsvp-card', letter);
const letterToggle = $('.letter__toggle', letter);
const letterControls = $$('[aria-controls="invite-card"]', letter);
let envelopeScrollRaf = 0;

// Keep the envelope pocket anchored in view while the card rises out of it so the
// guest visibly watches the invitation emerge from inside rather than pushing the pocket off-screen.
function followRisingCard() {
  window.cancelAnimationFrame(envelopeScrollRaf);
  if (reduceMotion.matches) return;
  const targetPocketBottom = Math.min(window.innerHeight - 56, pocket.getBoundingClientRect().bottom + 240);
  const start = performance.now();
  let stopped = false;
  const cancel = () => { stopped = true; window.cancelAnimationFrame(envelopeScrollRaf); };
  window.addEventListener('wheel', cancel, { once: true, passive: true });
  window.addEventListener('touchstart', cancel, { once: true, passive: true });
  function step(now) {
    if (stopped || envelope.dataset.open !== 'true') return;
    const pRect = pocket.getBoundingClientRect();
    const cRect = rsvpCard.getBoundingClientRect();
    // Follow the pocket downward until either it reaches the anchor or the card's top nears the topbar.
    const desiredShift = pRect.bottom - targetPocketBottom;
    const maxShift = Math.max(0, cRect.top - 72);
    const shift = Math.min(desiredShift, maxShift);
    if (shift > 1) window.scrollBy(0, shift);
    if (now - start < 1100) envelopeScrollRaf = requestAnimationFrame(step);
  }
  envelopeScrollRaf = requestAnimationFrame(step);
}

function setEnvelopeOpen(open, { focus = false } = {}) {
  window.clearTimeout(autoLetterTimer);
  window.cancelAnimationFrame(envelopeScrollRaf);
  envelope.dataset.open = String(open);
  letter.dataset.open = String(open);
  letterSheet.setAttribute('aria-hidden', String(!open));
  letterSheet.inert = !open;
  for (const el of letterControls) el.setAttribute('aria-expanded', String(open));
  letterToggle.textContent = open ? 'Close Envelope' : 'Open Invitation & RSVP';
  if (open) followRisingCard();
  if (focus) {
    window.setTimeout(() => {
      if (open) rsvpCard.focus({ preventScroll: true });
      else $('.seal', letter).focus();
    }, reduceMotion.matches ? 50 : 600);
  }
}

function toggleEnvelope() {
  setEnvelopeOpen(envelope.dataset.open !== 'true', { focus: true });
}

$('.seal', letter).addEventListener('click', () => setEnvelopeOpen(true, { focus: true }));
$('.envelope__flap', letter).addEventListener('click', toggleEnvelope);
letterToggle.addEventListener('click', toggleEnvelope);
for (const link of $$('.js-open-letter-link')) {
  link.addEventListener('click', () => setEnvelopeOpen(true));
}

// Start with hidden letter inert so keyboard Tab doesn't enter closed form fields.
letterSheet.setAttribute('aria-hidden', 'true');
letterSheet.inert = true;

/* ---------------------------------------------------------------- RSVP & mailing address form */

const rsvpForm = $('#rsvp-form');
const rsvpError = $('.rsvp-error', rsvpForm);
const rsvpDone = $('#rsvp-done');
const rsvpHeading = $('[data-rsvp-heading]', rsvpDone);
const rsvpSummary = $('[data-rsvp-summary]', rsvpDone);
const RSVP_STORAGE_KEY = 'minh_anh_quang_rsvp_v2';

function showRsvpConfirmation(data, { focus = false } = {}) {
  rsvpForm.hidden = true;
  rsvpDone.hidden = false;
  if (!RSVP_ENDPOINT) {
    rsvpHeading.textContent = `Saved on this device, ${data.name}`;
    rsvpSummary.textContent = `Preview mode: live address collection isn’t connected yet. Your entry (${data.address}) is saved locally here until submissions go live.`;
  } else if (data.attending === 'no') {
    rsvpHeading.textContent = `We’ll miss you, ${data.name}`;
    rsvpSummary.textContent = `Thank you for sharing your address (${data.address}). We’ll still make sure a keepsake invitation finds its way to you.`;
  } else {
    rsvpHeading.textContent = `Thank you, ${data.name}!`;
    rsvpSummary.textContent = `We’ve received your mailing address (${data.address}) so your formal invitation finds its way to you${data.attending === 'yes' ? ' — we can’t wait to celebrate in Hanoi!' : '.'}`;
  }
  if (focus) {
    rsvpDone.scrollIntoView({ behavior: reduceMotion.matches ? 'auto' : 'smooth', block: 'center' });
    rsvpHeading.focus({ preventScroll: true });
  }
}

function loadSavedRsvp() {
  try {
    const raw = localStorage.getItem(RSVP_STORAGE_KEY);
    if (!raw) return;
    const saved = JSON.parse(raw);
    if (!saved?.name || !saved?.address) return;
    rsvpForm.elements.name.value = saved.name;
    rsvpForm.elements.address.value = saved.address;
    if (saved.details) rsvpForm.elements.details.value = saved.details;
    if (saved.attending) {
      const radio = $(`input[name="attending"][value="${saved.attending}"]`, rsvpForm);
      if (radio) radio.checked = true;
    }
    showRsvpConfirmation(saved);
  } catch {}
}

rsvpForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  rsvpError.hidden = true;
  const name = rsvpForm.elements.name.value.trim();
  const address = rsvpForm.elements.address.value.trim();
  const details = rsvpForm.elements.details.value.trim();
  const attending = rsvpForm.elements.attending.value || '';

  if (!name) {
    rsvpError.textContent = 'Please list the names the invitation should arrive to.';
    rsvpError.hidden = false;
    rsvpForm.elements.name.focus();
    return;
  }
  if (!address) {
    rsvpError.textContent = 'Please share your mailing address so we can send your invitation.';
    rsvpError.hidden = false;
    rsvpForm.elements.address.focus();
    return;
  }

  const payload = {
    name,
    address,
    details,
    attending,
    submittedAt: new Date().toISOString(),
  };

  const submitBtn = $('.rsvp-submit', rsvpForm);
  if (RSVP_ENDPOINT) {
    submitBtn.disabled = true;
    submitBtn.textContent = 'Sending...';
    try {
      // FormData avoids CORS preflight so both Formspree and Google Apps Script accept it.
      const body = new FormData();
      for (const [k, v] of Object.entries(payload)) body.append(k, v);
      const res = await fetch(RSVP_ENDPOINT, {
        method: 'POST',
        headers: { Accept: 'application/json' },
        body,
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
    } catch {
      rsvpError.textContent = 'Could not send your details right now. Please try again in a moment.';
      rsvpError.hidden = false;
      submitBtn.disabled = false;
      submitBtn.textContent = 'Send RSVP';
      return;
    }
    submitBtn.disabled = false;
    submitBtn.textContent = 'Send RSVP';
  }

  try { localStorage.setItem(RSVP_STORAGE_KEY, JSON.stringify(payload)); } catch {}
  showRsvpConfirmation(payload, { focus: true });
});

$('.rsvp-done__edit', rsvpDone).addEventListener('click', () => {
  rsvpDone.hidden = true;
  rsvpForm.hidden = false;
  rsvpForm.elements.name.focus();
});

loadSavedRsvp();

/* ---------------------------------------------------------------- countdown */

const countdown = $('#countdown');
const target = Date.parse(WEDDING_START);
const pad = (n) => String(n).padStart(2, '0');

function renderCountdown() {
  const c = getCountdown(Date.now(), target, VENUE_UTC_OFFSET_MINUTES);
  countdown.dataset.state = c.state;
  const message = $('.countdown__message', countdown);
  if (c.state === 'before') {
    for (const unit of ['days', 'hours', 'minutes', 'seconds']) {
      $(`[data-unit="${unit}"]`, countdown).textContent = unit === 'days' ? c.days : pad(c[unit]);
    }
    message.hidden = true;
  } else {
    message.hidden = false;
    message.textContent = c.state === 'today'
      ? 'Today is our wedding day!'
      : `${c.daysSince} ${c.daysSince === 1 ? 'day' : 'days'} since our wedding in Hanoi. Thank you for celebrating with us!`;
  }
}

function tick() {
  renderCountdown();
  window.setTimeout(tick, 1000 - (Date.now() % 1000) + 10);
}

/* ---------------------------------------------------------------- photo lightbox */

const lightbox = $('.lightbox');
for (const btn of $$('.polaroid')) {
  btn.addEventListener('click', () => {
    const src = btn.querySelector('img');
    const img = document.createElement('img');
    img.src = btn.dataset.full;
    img.alt = src.alt;
    lightbox.querySelector('img')?.remove();
    lightbox.prepend(img);
    lightbox.showModal();
  });
}
$('.lightbox__close').addEventListener('click', () => lightbox.close());
lightbox.addEventListener('click', (e) => { if (e.target === lightbox) lightbox.close(); });

/* ---------------------------------------------------------------- scroll progress & reveals */

function updateScroll() {
  const max = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
  root.style.setProperty('--scroll', Math.min(1, Math.max(0, window.scrollY / max)).toFixed(4));
  root.classList.toggle('is-scrolled', window.scrollY > 180);
}
window.addEventListener('scroll', updateScroll, { passive: true });
window.addEventListener('resize', updateScroll, { passive: true });
if (typeof ResizeObserver !== 'undefined') new ResizeObserver(updateScroll).observe(main);

const io = new IntersectionObserver((entries) => {
  for (const entry of entries) {
    if (entry.isIntersecting) {
      entry.target.classList.add('is-visible');
      io.unobserve(entry.target);
    }
  }
}, { rootMargin: '0px 0px -10% 0px' });
for (const el of $$('.reveal')) io.observe(el);

/* ---------------------------------------------------------------- start */

window.__siteReady = true;
// Recover cleanly if the head watchdog flipped to no-js on a slow connection.
root.classList.replace('no-js', 'js');
tick();
updateScroll();
if (root.classList.contains('intro-done')) {
  main.inert = false;
  topbar.inert = false;
  if (location.hash === '#letter') setEnvelopeOpen(true);
} else {
  root.classList.add('intro-active');
  main.inert = true;
  topbar.inert = true;
}
