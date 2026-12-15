import { MUSIC_SRC } from './config.js';

export function setupMusic() {
  const audio = document.getElementById('background-audio');
  if (MUSIC_SRC) audio.src = MUSIC_SRC;
  if (!audio.hasAttribute('src')) return;
  // Prepare the inline MP3 before the tap so decoding doesn't interrupt the gate swing.
  if (!MUSIC_SRC) audio.preload = 'auto';
  audio.volume = 0.5;
  audio.hidden = false;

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
}
