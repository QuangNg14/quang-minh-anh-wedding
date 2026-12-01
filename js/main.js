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

function showIntro() {
  window.clearTimeout(openTimer);
  if (menu.open) menu.close();
  if (letter.open) letter.close();
  closeMusicDrawer();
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
  }, reduceMotion.matches ? 450 : 2650);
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

const letter = $('#address-dialog');
const envelope = $('.envelope', letter);
const letterSheet = $('#invite-card');
const letterControls = $$('[aria-controls="invite-card"]', letter);
let unsealTimer;
let returnFocus;

function setEnvelopeOpen(open) {
  clearTimeout(unsealTimer);
  envelope.dataset.open = String(open);
  letterSheet.setAttribute('aria-hidden', String(!open));
  letterSheet.inert = !open;
  for (const el of letterControls) el.setAttribute('aria-expanded', String(open));
}

function presentLetter(trigger) {
  if (letter.open) return;
  returnFocus = menu.contains(trigger) ? menuBtn : trigger;
  if (menu.open) menu.close();
  closeMusicDrawer();
  letter.showModal();
  letter.scrollTop = 0;
  unsealTimer = setTimeout(() => setEnvelopeOpen(true), reduceMotion.matches ? 0 : 950);
}

$('.seal', letter).addEventListener('click', () => {
  setEnvelopeOpen(true);
  $('.rsvp-card', letter).focus({ preventScroll: true });
});
$('.envelope__flap', letter).addEventListener('click', () => setEnvelopeOpen(envelope.dataset.open !== 'true'));
$('.letter__dismiss', letter).addEventListener('click', () => letter.close());
letter.addEventListener('click', e => { if (e.target === letter) letter.close(); });
letter.addEventListener('close', () => {
  setEnvelopeOpen(false);
  if (!root.classList.contains('intro-active')) returnFocus?.focus({ preventScroll: true });
});
for (const link of $$('.js-open-letter-link')) {
  link.addEventListener('click', e => { e.preventDefault(); presentLetter(link); });
}

setEnvelopeOpen(false);

/* ---------------------------------------------------------------- mailing addresses */

const rsvpForm = $('#rsvp-form');
const rsvpError = $('.rsvp-error', rsvpForm);
const rsvpDone = $('#rsvp-done');
const rsvpHeading = $('[data-rsvp-heading]', rsvpDone);
const rsvpSummary = $('[data-rsvp-summary]', rsvpDone);
const submitBtn = $('.rsvp-submit', rsvpForm);
const copyBtn = $('.address-copy', rsvpForm);
const help = $('#address-help');
// Retire the old local-only preview without reading or transmitting its guest data.
try { localStorage.removeItem('minh_anh_quang_rsvp_v2'); } catch (error) {
  if (error.name !== 'SecurityError') throw error;
}
const submitLabel = RSVP_ENDPOINT ? 'Send mailing address' : navigator.share ? 'Share in a private message' : 'Copy address for a message';
submitBtn.textContent = submitLabel;
copyBtn.hidden = Boolean(RSVP_ENDPOINT || !navigator.share || !navigator.clipboard?.writeText);
help.textContent = RSVP_ENDPOINT ? 'We’ll use this only to mail your invitation.' :
  'Please send this to Quang or Minh Anh in your usual private chat. This page does not collect it.';

rsvpForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  rsvpError.hidden = true;
  const name = rsvpForm.elements.name.value.trim();
  const address = rsvpForm.elements.address.value.trim();

  if (!name) {
    rsvpError.textContent = 'Please enter the name or names for your envelope.';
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

  submitBtn.disabled = true;
  try {
    if (!RSVP_ENDPOINT) {
      const text = `Our mailing address for your wedding invitation:\n${name}\n${address}`;
      if (navigator.share && e.submitter !== copyBtn) {
        await navigator.share({ text });
        help.textContent = 'If you sent the message to either of us, you’re all set. Nothing is stored on this page.';
      } else {
        await navigator.clipboard.writeText(text);
        help.textContent = 'Copied, not sent. Paste the address into your private chat with Quang or Minh Anh and press Send.';
      }
      return;
    }
    submitBtn.textContent = 'Sending…';
    const body = new FormData();
    body.set('name', name);
    body.set('address', address);
    const res = await fetch(RSVP_ENDPOINT, { method: 'POST', headers: { Accept: 'application/json' }, body });
    if (!res.ok || (await res.json()).ok !== true) throw new Error('Unconfirmed submission');
    rsvpForm.reset();
    rsvpForm.hidden = true;
    rsvpDone.hidden = false;
    rsvpSummary.textContent = 'We received your mailing address. Look out for a paper invitation from us.';
    rsvpHeading.focus();
  } catch (error) {
    if (!RSVP_ENDPOINT && error.name === 'AbortError') {
      help.textContent = copyBtn.hidden ? 'Nothing was sent. You can try sharing again.' :
        'Nothing was sent. Try sharing again, or copy your address for a message.';
      return;
    }
    rsvpError.textContent = RSVP_ENDPOINT ? 'We couldn’t confirm delivery. Try again, or message either of us privately.' :
      'Please copy your name and address from the fields and send them to either of us in a private message.';
    rsvpError.hidden = false;
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = submitLabel;
  }
});

$('.rsvp-done__edit', rsvpDone).addEventListener('click', () => letter.close());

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
  if (location.hash === '#letter') presentLetter($('.address-link'));
} else {
  root.classList.add('intro-active');
  main.inert = true;
  topbar.inert = true;
}
