import { getCountdown } from './countdown.js';
import { WEDDING_START, VENUE_UTC_OFFSET_MINUTES, RSVP_ENDPOINT } from './config.js';
import { playOnFirstEntry } from './music.js';

const root = document.documentElement;
const $ = (sel, scope = document) => scope.querySelector(sel);
const $$ = (sel, scope = document) => [...scope.querySelectorAll(sel)];

/* ---------------------------------------------------------------- lace doors */

const intro = $('#intro');
const topbar = $('.topbar');
const main = $('#main');
const doorBtn = $('.intro__door');
let opening = false;
let revealRun = 0;

function showIntro() {
  revealRun++;
  if (menu.open) menu.close();
  if (letter.open) letter.close();
  root.classList.remove('intro-done', 'is-revealed');
  root.classList.add('intro-active');
  intro.classList.remove('is-opening');
  intro.classList.add('is-returning');
  main.inert = true;
  topbar.inert = true;
  opening = false;
  window.scrollTo({ top: 0, behavior: 'instant' });
  doorBtn.focus({ preventScroll: true });
}

function finishIntro(skip = false) {
  root.classList.add('intro-done');
  root.classList.remove('intro-active');
  if (skip) root.classList.remove('is-revealed');
  intro.classList.remove('is-returning');
  main.inert = false;
  topbar.inert = false;
  main.focus({ preventScroll: true });
}

async function openDoors({ immediate = false } = {}) {
  if (opening && !immediate) return;
  opening = true;
  const run = ++revealRun;
  intro.classList.remove('is-returning');
  if (immediate) {
    finishIntro(true);
    return;
  }
  playOnFirstEntry();
  intro.classList.add('is-opening');
  root.classList.add('is-revealed');
  // Follow the rendered fade, including reduced motion or disabled animations.
  await Promise.allSettled(intro.getAnimations().map(animation => animation.finished));
  if (run === revealRun) finishIntro();
}

intro.addEventListener('click', () => openDoors());
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && root.classList.contains('intro-active')) openDoors({ immediate: true });
  else if (e.key === 'Escape' && !document.querySelector('dialog[open]')) root.classList.remove('is-revealed');
});

$('.doors-btn').addEventListener('click', showIntro);
$('.menu__doors').addEventListener('click', showIntro);
$('.footer__replay').addEventListener('click', showIntro);

/* ---------------------------------------------------------------- menu dialog */

const menu = $('#menu');
const menuBtn = $('.menu-btn');

function openMenu(saved = false) {
  const receipt = $('.menu__receipt', menu);
  receipt.hidden = !saved;
  menu.querySelector('.js-open-letter-link').closest('li').hidden = saved;
  menu.showModal();
  menuBtn.setAttribute('aria-expanded', 'true');
  root.classList.add('menu-open');
  if (saved) receipt.focus();
}
menuBtn.addEventListener('click', () => openMenu());
menu.addEventListener('close', () => {
  menuBtn.setAttribute('aria-expanded', 'false');
  root.classList.remove('menu-open');
  if (!letter.open && !root.classList.contains('intro-active') && document.activeElement === document.body) {
    menuBtn.focus({ preventScroll: true });
  }
});
$('.menu__close').addEventListener('click', () => menu.close());
for (const link of $$('a', menu)) link.addEventListener('click', () => menu.close());

/* ---------------------------------------------------------------- toggleable olive / rose-red letter */

const letter = $('#address-dialog');
const envelope = $('.envelope', letter);
const letterSheet = $('#invite-card');
const letterControls = $$('[aria-controls="invite-card"]', letter);
const dismiss = $('.letter__dismiss', letter);
let letterVisit = 0;
let returnFocus;

function setEnvelopeOpen(open) {
  envelope.dataset.open = String(open);
  letterSheet.setAttribute('aria-hidden', String(!open));
  letterSheet.inert = !open;
  for (const el of letterControls) {
    el.setAttribute('aria-expanded', String(open));
    el.inert = open || envelope.hasAttribute('data-returning');
  }
}

function resetEnvelope() {
  if (envelope.hasAttribute('data-returning')) {
    rsvpForm.reset();
    delete envelope.dataset.returning;
  }
  setEnvelopeOpen(false);
}

function presentLetter(trigger) {
  if (letter.open) return;
  letterVisit++;
  returnFocus = menu.contains(trigger) ? menuBtn : trigger;
  if (menu.open) menu.close();
  resetEnvelope();
  for (const field of addressFields) field.readOnly = false;
  letter.showModal();
  letter.scrollTop = 0;
}

envelope.addEventListener('click', () => {
  if (envelope.dataset.open === 'true' || envelope.hasAttribute('data-returning')) return;
  setEnvelopeOpen(true);
  $('.rsvp-card', letter).focus({ preventScroll: true });
});
function dismissLetter() {
  letter.close();
  returnFocus?.focus({ preventScroll: true });
}
dismiss.addEventListener('click', dismissLetter);
letter.addEventListener('click', e => { if (e.target === letter) dismissLetter(); });
letter.addEventListener('cancel', e => { e.preventDefault(); dismissLetter(); });
letter.addEventListener('close', () => {
  if (!letter.open) resetEnvelope();
});
for (const link of $$('.js-open-letter-link')) {
  link.addEventListener('click', e => { e.preventDefault(); presentLetter(link); });
}

setEnvelopeOpen(false);

/* ---------------------------------------------------------------- mailing addresses */

const rsvpForm = $('#rsvp-form');
const rsvpError = $('.rsvp-error', rsvpForm);
const submitBtn = $('.rsvp-submit', rsvpForm);
const copyBtn = $('.address-copy', rsvpForm);
const help = $('#address-help');
const addressFields = $$('input, textarea', rsvpForm);
// Retire the old local-only preview without reading or transmitting its guest data.
try { localStorage.removeItem('minh_anh_quang_rsvp_v2'); } catch (error) {
  if (error.name !== 'SecurityError') throw error;
}
const submitLabel = submitBtn.textContent;
copyBtn.hidden = Boolean(RSVP_ENDPOINT || !navigator.share || !navigator.clipboard?.writeText);
const deliveryNote = RSVP_ENDPOINT ? 'We’ll use these details only to send you your wedding invitation.' :
  (navigator.share ? 'Direct collection isn’t connected. This opens a private message for you to send to either of us.' :
    'Direct collection isn’t connected. This copies your details so you can send them to either of us privately.');
help.textContent = deliveryNote;

rsvpForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  if (submitBtn.disabled || !letter.open || envelope.dataset.open !== 'true') return;
  const visit = letterVisit;
  const current = () => letter.open && letterVisit === visit;
  rsvpError.hidden = true;
  help.textContent = deliveryNote;
  const fields = rsvpForm.elements;
  const name = fields.name.value.trim();
  const email = fields.email.value.trim();
  const phone = fields.phone.value.trim();
  const address = fields.address.value.trim();
  const channel = fields.contact.value.trim();

  function invalid(field, message) {
    field.after(rsvpError);
    rsvpError.textContent = message;
    rsvpError.hidden = false;
    field.focus();
  }
  if (!name) return invalid(fields.name, 'Please enter the name or names for your envelope.');
  if (!fields.email.validity.valid) return invalid(fields.email, 'Please enter a valid email address.');
  if (phone.replace(/\D/g, '').length < 7) return invalid(fields.phone, 'Please enter your phone number, including the country code outside the US.');

  submitBtn.before(rsvpError);
  // The deployed receiver has a single 500-character contact column.
  const contact = [`Email: ${email}`, `Phone: ${phone}`, channel && `Digital: ${channel}`].filter(Boolean).join('\n');

  submitBtn.disabled = true;
  copyBtn.disabled = true;
  for (const field of addressFields) field.readOnly = true;
  try {
    if (!RSVP_ENDPOINT) {
      const text = ['Our wedding invitation details:', name, address, contact].filter(Boolean).join('\n');
      if (navigator.share && e.submitter !== copyBtn) {
        await navigator.share({ text });
        if (current()) help.textContent = 'If you sent the message to either of us, you’re all set. Nothing is stored on this page.';
      } else {
        await navigator.clipboard.writeText(text);
        if (current()) help.textContent = 'Copied, not sent. Paste your details into your private chat with Quang or Minh Anh and press Send.';
      }
      return;
    }
    submitBtn.textContent = 'Sending…';
    // URLSearchParams sends application/x-www-form-urlencoded (no CORS preflight, populates Apps Script event.parameter).
    const body = new URLSearchParams();
    body.set('name', name);
    if (address) body.set('address', address);
    // The deployed Apps Script requires a nonempty address column.
    else if (new URL(RSVP_ENDPOINT, document.baseURI).hostname === 'script.google.com') body.set('address', 'Not provided');
    body.set('contact', contact);
    const res = await fetch(RSVP_ENDPOINT, { method: 'POST', headers: { Accept: 'application/json' }, body, signal: AbortSignal.timeout(15000) });
    if (!res.ok || (await res.json()).ok !== true) throw new Error('Unconfirmed submission');
    help.textContent = 'Your earlier details were received. Send again only if you’re making a correction.';
    if (!current()) {
      if (letterVisit === visit) rsvpForm.reset();
      return;
    }
    dismiss.focus({ preventScroll: true });
    envelope.dataset.returning = '';
    setEnvelopeOpen(false);
    await Promise.allSettled(envelope.getAnimations({ subtree: true }).map(animation => animation.finished));
    if (!current()) return;
    letter.close();
    openMenu(true);
  } catch (error) {
    if (letterVisit !== visit) return;
    if (!RSVP_ENDPOINT && error.name === 'AbortError') {
      help.textContent = copyBtn.hidden ? 'Nothing was sent. You can try sharing again.' :
        'Nothing was sent. Try sharing again, or copy your details for a message.';
      return;
    }
    rsvpError.textContent = RSVP_ENDPOINT ? 'We couldn’t confirm delivery. Try again, or message either of us privately.' :
      'Please copy your details from the form and send them to either of us in a private message.';
    rsvpError.hidden = false;
  } finally {
    submitBtn.disabled = false;
    copyBtn.disabled = false;
    for (const field of addressFields) field.readOnly = false;
    submitBtn.textContent = submitLabel;
  }
});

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

const story = $('#story');
const moments = $$('.moment', story);
const prints = moments.map(moment => $('.polaroid', moment));
const dots = $('.story-dots', story);
let momentIndex = 0;

async function selectMoment(index) {
  const target = (index + moments.length) % moments.length;
  momentIndex = target;
  const image = prints[target].querySelector('img');
  image.loading = 'eager';
  if (story.classList.contains('story--camera') && !image.complete) {
    try { await Promise.race([image.decode(), new Promise(resolve => setTimeout(resolve, 900))]); }
    catch { /* Still show the milestone and the image's alternative text. */ }
    if (target !== momentIndex) return;
  }
  moments.forEach((moment, i) => {
    const active = i === momentIndex;
    moment.hidden = !active;
    prints[i].hidden = !active;
    dots.children[i].setAttribute('aria-current', String(active));
  });
  $('.story-status', story).textContent =
    `${momentIndex + 1} of ${moments.length}: ${$('.moment__title', moments[momentIndex]).textContent}`;
}

for (const [i, moment] of moments.entries()) {
  const dot = document.createElement('button');
  dot.type = 'button';
  dot.setAttribute('aria-label', `Show ${$('.moment__title', moment).textContent}`);
  dot.addEventListener('click', () => selectMoment(i));
  dots.append(dot);
  $('.story-camera__slot', story).append(prints[i]);
  moment.classList.remove('reveal');
}
for (const arrow of $$('.story-arrow', story)) {
  arrow.addEventListener('click', () => selectMoment(momentIndex + Number(arrow.dataset.step)));
}
$('.story-controls', story).addEventListener('keydown', event => {
  if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
  event.preventDefault();
  selectMoment(momentIndex + (event.key === 'ArrowLeft' ? -1 : 1));
  dots.children[momentIndex].focus();
});
selectMoment(0);
story.classList.add('story--camera');
$('.story__media', story).hidden = false;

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
root.classList.replace('no-js', 'js');
tick();
updateScroll();
if (root.classList.contains('intro-done')) {
  main.inert = false;
  topbar.inert = false;
} else {
  root.classList.add('intro-active');
  main.inert = true;
  topbar.inert = true;
  if (intro.classList.contains('is-opening')) openDoors();
}
