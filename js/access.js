import { readInvitation } from './invitation.js';

const form = document.querySelector('.access__form');
const password = form.querySelector('input');
const submit = form.querySelector('button');
const error = form.querySelector('[role="alert"]');

if (!crypto.subtle) error.textContent = 'Please open this invitation over HTTPS in a current browser.';
else submit.disabled = false;

form.addEventListener('submit', async event => {
  event.preventDefault();
  if (submit.disabled) return;
  submit.disabled = true;
  submit.textContent = 'Opening…';
  error.textContent = '';
  let html;
  try {
    const response = await fetch('assets/invitation.bin', { cache: 'no-cache' });
    if (!response.ok) throw new Error('Invitation unavailable');
    html = await readInvitation(new Uint8Array(await response.arrayBuffer()), password.value);
  } catch (cause) {
    error.textContent = cause.name === 'OperationError'
      ? 'That password didn’t work. Please try again.'
      : 'Couldn’t load the invitation. Check your connection and try again.';
    submit.disabled = false;
    submit.textContent = 'Enter';
    password.select();
    return;
  }

  password.value = '';
  document.body.innerHTML = html;
  const main = document.getElementById('main');
  main.inert = document.documentElement.classList.contains('intro-active');
  const entry = main.inert ? document.querySelector('.intro__door') : main;
  entry.focus({ preventScroll: true });
  await import('./main.js');
  // The carousel collapses five static entries into one, moving the sections below it.
  const section = document.getElementById(location.hash.slice(1));
  if (section) {
    await document.fonts.ready;
    section.scrollIntoView();
  }
});
