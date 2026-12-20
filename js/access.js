import { readInvitation } from './invitation.js';
import { setupMusic } from './music.js?v=music-hidden';

const form = document.querySelector('.access__form');
const password = form.querySelector('input');
const submit = form.querySelector('button');
const error = form.querySelector('[role="alert"]');

if (!crypto.subtle) error.textContent = 'Please open this invitation over HTTPS in a current browser.';
else submit.disabled = false;

async function loadInvitation() {
  const response = await fetch('assets/invitation.bin', { cache: 'no-cache' });
  if (!response.ok) throw new Error('Invitation unavailable');
  return new Uint8Array(await response.arrayBuffer());
}

// Download the encrypted soundtrack and invitation while the guest types.
let invitation;
password.addEventListener('input', () => {
  invitation = loadInvitation();
  invitation.catch(cause => {
    console.warn('Could not preload invitation:', cause.name);
    invitation = undefined;
  });
}, { once: true });

form.addEventListener('submit', async event => {
  event.preventDefault();
  if (submit.disabled) return;
  submit.disabled = true;
  submit.textContent = 'Opening…';
  error.textContent = '';
  let html;
  try {
    html = await readInvitation(await (invitation ?? loadInvitation()), password.value);
  } catch (cause) {
    error.textContent = cause.name === 'OperationError'
      ? 'That password didn’t work. Please try again.'
      : 'Couldn’t load the invitation. Check your connection and try again.';
    submit.disabled = false;
    submit.textContent = 'Enter';
    password.select();
    return;
  }

  invitation = undefined;
  password.value = '';
  document.body.innerHTML = html;
  setupMusic();
  const main = document.getElementById('main');
  main.inert = document.documentElement.classList.contains('intro-active');
  const entry = main.inert ? document.querySelector('.intro__door') : main;
  entry.focus({ preventScroll: true });
  await import('./main.js?v=envelope-close');
  // The carousel collapses five static entries into one, moving the sections below it.
  const section = document.getElementById(location.hash.slice(1));
  if (section) {
    await document.fonts.ready;
    section.scrollIntoView();
  }
});
