import { MUSIC_SRC, SPOTIFY_EMBED_URL } from './config.js';

export function initMusic() {
  const musicBtn = document.querySelector('.music-btn');
  const soundBtn = document.querySelector('.sound-btn');
  const soundText = soundBtn.querySelector('span');
  const drawer = document.querySelector('#music-drawer');
  const closeBtn = drawer.querySelector('.music-drawer__close');
  const localToggle = drawer.querySelector('.music-drawer__toggle');
  const link = drawer.querySelector('.music-drawer__link');
  const slot = drawer.querySelector('[data-spotify-slot]');
  const audio = MUSIC_SRC ? new Audio() : null;
  let firstEntry = true;
  let localRequested = false;
  let opener;

  function updateControls() {
    const canStop = audio ? localRequested : !drawer.hidden;
    soundText.textContent = canStop ? 'Turn off' : audio ? 'Play' : 'Listen';
    soundBtn.setAttribute('aria-label', canStop ? 'Turn off music' : audio ? 'Play music' : 'Listen on Spotify');
    localToggle.textContent = localRequested ? 'Pause' : 'Play';
  }

  function setPlaying(on) {
    musicBtn.classList.toggle('is-playing', on);
    drawer.classList.toggle('is-playing', on);
  }

  function openDrawer(button) {
    opener = button;
    drawer.hidden = false;
    musicBtn.setAttribute('aria-expanded', 'true');
    musicBtn.classList.add('is-open');
    closeBtn.focus({ preventScroll: true });
    if (!audio) {
      const frame = document.createElement('iframe');
      frame.title = 'Spotify player: Can’t Help Falling in Love by Elvis Presley';
      frame.referrerPolicy = 'no-referrer';
      frame.allow = 'autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture';
      frame.src = SPOTIFY_EMBED_URL;
      slot.append(frame);
      updateControls();
    }
  }

  function closeDrawer() {
    if (drawer.hidden) return;
    const restoreFocus = drawer.contains(document.activeElement);
    drawer.hidden = true;
    musicBtn.setAttribute('aria-expanded', 'false');
    musicBtn.classList.remove('is-open');
    if (!audio) {
      // Removing the cross-origin player stops it, including while it is still loading.
      slot.replaceChildren();
      updateControls();
    }
    if (restoreFocus) opener.focus({ preventScroll: true });
  }

  function toggleLocal() {
    firstEntry = false;
    localRequested = !localRequested;
    updateControls();
    if (localRequested) {
      audio.play().catch(() => {
        if (audio.paused) {
          localRequested = false;
          updateControls();
        }
      });
    } else {
      audio.pause();
      setPlaying(false);
    }
  }

  if (audio) {
    audio.preload = 'none';
    audio.src = MUSIC_SRC;
    audio.loop = true;
    audio.volume = 0.5;
    drawer.querySelector('.music-drawer__local').hidden = false;
    slot.hidden = true;
    link.hidden = true;
    audio.addEventListener('playing', () => setPlaying(!audio.paused));
    audio.addEventListener('waiting', () => setPlaying(false));
    audio.addEventListener('pause', () => {
      if (audio.paused) {
        localRequested = false;
        updateControls();
        setPlaying(false);
      }
    });
    soundBtn.addEventListener('click', toggleLocal);
    localToggle.addEventListener('click', toggleLocal);
  } else {
    const hint = document.createElement('p');
    hint.textContent = 'Select Play in Spotify to hear our song. Opening the menu or invitation closes this player and stops the music. Spotify may use cookies.';
    slot.before(hint);
    soundBtn.addEventListener('click', () => drawer.hidden ? openDrawer(soundBtn) : closeDrawer());
  }

  link.referrerPolicy = 'no-referrer';
  updateControls();
  musicBtn.addEventListener('click', () => drawer.hidden ? openDrawer(musicBtn) : closeDrawer());
  closeBtn.addEventListener('click', closeDrawer);
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && !drawer.hidden) closeDrawer();
  });
  return { enter: () => { if (audio && firstEntry) toggleLocal(); }, closeDrawer };
}
