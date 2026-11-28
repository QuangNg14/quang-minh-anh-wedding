import { STRINGS } from './i18n.js';
import { getCountdown } from './countdown.js';
import { WEDDING_START, VENUE_UTC_OFFSET_MINUTES } from './config.js';

const root = document.documentElement;
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const $ = (sel, scope = document) => scope.querySelector(sel);
const $$ = (sel, scope = document) => [...scope.querySelectorAll(sel)];

let lang = root.lang === 'en' ? 'en' : 'vi';
const t = (key) => STRINGS[lang][key] ?? STRINGS.vi[key] ?? '';

/* ---------------------------------------------------------------- language */

function applyLanguage(next) {
  lang = next;
  root.lang = next;
  try { localStorage.setItem('lang', next); } catch {}
  for (const el of $$('[data-i18n]')) el.textContent = t(el.dataset.i18n);
  for (const el of $$('[data-i18n-attr]')) {
    const [attr, key] = el.dataset.i18nAttr.split(':');
    el.setAttribute(attr, t(key));
  }
  document.title = t('meta.title');
  $('meta[name="description"]').setAttribute('content', t('meta.description'));
  for (const btn of $$('.lang__btn')) btn.setAttribute('aria-pressed', String(btn.dataset.lang === next));
  renderCountdown();
  layoutEnvelope();
  root.classList.add('i18n-ready');
}

for (const btn of $$('.lang__btn')) btn.addEventListener('click', () => applyLanguage(btn.dataset.lang));

/* ---------------------------------------------------------------- doors */

const intro = $('#intro');
const main = $('#main');
let opening = false;
let openTimer;

function showIntro() {
  root.classList.remove('intro-done', 'is-revealed');
  root.classList.add('intro-active');
  intro.classList.remove('is-opening');
  intro.querySelector('.intro__stage').style.removeProperty('--push');
  main.inert = true;
  opening = false;
  window.scrollTo(0, 0);
  $('.intro__open').focus({ preventScroll: true });
}

function finishIntro() {
  root.classList.add('intro-done');
  root.classList.remove('intro-active');
  main.inert = false;
  try { sessionStorage.setItem('doorsOpened', '1'); } catch {}
}

// Smallest zoom that puts every viewport corner inside the arched doorway, so the
// camera ends up fully "through" the doors. Geometry matches frame.webp (720x1040 units).
function pushScale(stage) {
  const door = $('.intro__door').getBoundingClientRect();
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

function openDoors({ skip = false } = {}) {
  if (opening && !skip) return;
  opening = true;
  if (skip) {
    window.clearTimeout(openTimer);
    finishIntro();
    main.focus({ preventScroll: true });
    return;
  }
  const stage = $('.intro__stage', intro);
  stage.style.setProperty('--push', pushScale(stage));
  intro.classList.add('is-opening');
  requestAnimationFrame(() => root.classList.add('is-revealed'));
  openTimer = window.setTimeout(() => {
    finishIntro();
    main.focus({ preventScroll: true });
  }, reduceMotion.matches ? 700 : 3300);
}

$('.intro__door').addEventListener('click', () => openDoors());
$('.intro__open').addEventListener('click', () => openDoors());
$('.intro__skip').addEventListener('click', () => openDoors({ skip: true }));
intro.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') openDoors({ skip: true });
});
$('.footer__replay').addEventListener('click', showIntro);

/* ---------------------------------------------------------------- menu */

const menu = $('#menu');
const menuBtn = $('.menu-btn');

// A modal <dialog> gives focus containment, Escape and focus restoration natively.
menuBtn.addEventListener('click', () => {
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
      ? t('countdown.today')
      : t('countdown.after').replace('{n}', c.daysSince).replace('{days}', c.daysSince === 1 ? 'day' : 'days');
  }
}

function tick() {
  renderCountdown();
  window.setTimeout(tick, 1000 - (Date.now() % 1000) + 10);
}

/* ---------------------------------------------------------------- envelope */

const letter = $('#letter');
const envelope = $('.envelope', letter);
const card = $('.envelope__card', letter);

// Reserve room above the envelope for the part of the card that slides out.
function layoutEnvelope() {
  const envH = envelope.offsetHeight;
  const rise = card.offsetHeight - envH * 0.61;
  envelope.style.setProperty('--rise', `${Math.round(rise)}px`);
  letter.style.setProperty('--card-space', `${Math.max(0, Math.round(rise - envH * 0.05 + 16))}px`);
}

function openEnvelope() {
  envelope.dataset.open = 'true';
  letter.classList.add('is-open');
  for (const el of $$('[aria-controls="invite-card"]', letter)) el.setAttribute('aria-expanded', 'true');
  card.setAttribute('tabindex', '-1');
  window.setTimeout(() => card.focus({ preventScroll: true }), reduceMotion.matches ? 0 : 900);
}

$('.seal', letter).addEventListener('click', openEnvelope);
$('.letter__open', letter).addEventListener('click', openEnvelope);

/* ---------------------------------------------------------------- photos */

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

/* ---------------------------------------------------------------- reveal */

const io = new IntersectionObserver((entries) => {
  for (const entry of entries) {
    if (entry.isIntersecting) {
      entry.target.classList.add('is-visible');
      io.unobserve(entry.target);
    }
  }
}, { rootMargin: '0px 0px -12% 0px' });
for (const el of $$('.reveal')) io.observe(el);

/* ---------------------------------------------------------------- start */

window.__siteReady = true;
applyLanguage(lang);
tick();
window.addEventListener('resize', layoutEnvelope);
document.fonts?.ready.then(layoutEnvelope);
if (root.classList.contains('intro-done')) {
  main.inert = false;
} else {
  root.classList.add('intro-active');
  main.inert = true;
}
