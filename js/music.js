import { MUSIC_SRC } from './config.js';

export function setupMusic() {
  const audio = document.getElementById('background-audio');
  // The header toggle is the only player control; the element stays in the DOM purely for playback.
  audio.hidden = true;
  if (MUSIC_SRC) audio.src = MUSIC_SRC;
  if (!audio.hasAttribute('src')) return;
  // Prepare the inline MP3 before the tap so decoding doesn't interrupt the gate swing.
  if (!MUSIC_SRC) audio.preload = 'auto';
  audio.volume = 0.5;

  // Use the guest's tap even if the main invitation module is still loading.
  const gate = document.getElementById('intro');
  function startMusic() {
    audio.play().catch(error => {
      if (error.name !== 'NotAllowedError' && error.name !== 'AbortError') {
        console.warn('Background soundtrack could not play:', error.name);
      }
    });
  }
  gate.addEventListener('click', startMusic, { once: true });
  audio.addEventListener('play', () => gate.removeEventListener('click', startMusic), { once: true });

  const toggle = document.createElement('button');
  toggle.type = 'button';
  toggle.className = 'topbar__pill music-toggle';
  toggle.setAttribute('aria-label', 'Background music');
  toggle.setAttribute('aria-controls', audio.id);
  toggle.innerHTML = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M9 17V5l10-2v12M9 9l10-2"/>
    <ellipse cx="6" cy="17" rx="3" ry="2"/>
    <ellipse cx="16" cy="15" rx="3" ry="2"/>
    <path class="music-toggle__slash" d="M3 3l18 18"/>
  </svg>`;
  function syncToggle() {
    const playing = !audio.paused && !audio.ended && !audio.error;
    toggle.setAttribute('aria-pressed', String(playing));
    toggle.title = playing ? 'Pause music' : 'Play music';
  }
  for (const event of ['play', 'pause', 'ended', 'error']) {
    audio.addEventListener(event, syncToggle);
  }
  toggle.addEventListener('click', () => {
    if (audio.paused || audio.ended) startMusic();
    else audio.pause();
  });
  syncToggle();
  document.querySelector('.menu-btn').before(toggle);
}
