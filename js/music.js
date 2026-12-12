import { MUSIC_SRC } from './config.js';

const audio = document.getElementById('background-audio');
if (MUSIC_SRC) {
  audio.src = MUSIC_SRC;
  audio.volume = 0.5;
  audio.hidden = false;
}

let entered = false;
export function playOnFirstEntry() {
  if (!MUSIC_SRC || entered) return;
  entered = true;
  audio.play().catch(error => {
    // Autoplay may be blocked; native controls remain available in the menu.
    if (error.name !== 'NotAllowedError' && error.name !== 'AbortError') {
      console.warn('Background soundtrack could not play:', error.name);
    }
  });
}
