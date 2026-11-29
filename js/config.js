// Wedding configuration.
// Countdown targets 00:00 on December 19, 2027 in Hanoi time (UTC+7, no DST).
// Update WEDDING_START when the exact ceremony time is confirmed.
export const WEDDING_START = '2027-12-19T00:00:00+07:00';
export const VENUE_UTC_OFFSET_MINUTES = 7 * 60;

// Optional: paste a Formspree or Google Apps Script Web App URL here to collect
// live guest addresses & RSVPs (submitted as FormData to avoid CORS preflight).
// When blank, submissions save only in the guest's browser as a local preview.
export const RSVP_ENDPOINT = '';

// Optional: path to a licensed local audio file (e.g. 'assets/audio/cant-help-falling-in-love.mp3').
// When blank, the Vinyl Music drawer uses Spotify's official embed for
// Elvis Presley's "Can't Help Falling in Love".
export const MUSIC_SRC = '';
export const SPOTIFY_EMBED_URL = 'https://open.spotify.com/embed/track/44AyOl4qVkzS48vBsbNXaC?utm_source=oembed&theme=0';
