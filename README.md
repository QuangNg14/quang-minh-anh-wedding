# Quang & Minh Anh · December 19, 2027 · Hanoi

The wedding website for Quang and Minh Anh. It is a static site (plain HTML, CSS, and ES modules) with no runtime dependencies.

Guests click anywhere on olive laser-cut baroque lace arched doors with antique brass doorknobs. The doors swing open onto a watercolor Hanoi scene, and an olive-green envelope lined in deep rose-red botanicals opens automatically so the concise **A & Q** invitation and mailing-address RSVP card rises smoothly out of the pocket. The envelope toggles open and closed repeatedly, and the top bar lets guests return to the doors or open the vinyl music player anytime.

## Run it locally

```powershell
python -m http.server 5173 --bind 127.0.0.1
```

Open http://127.0.0.1:5173. Keep `--bind 127.0.0.1`: the server exposes the whole folder, including the git-ignored `_private/` directory, so it must not be reachable on the network. Add `?intro=0` to jump past the doors.

## Test

```powershell
npm test
```

Runs the countdown time-zone unit tests (Hanoi, UTC+7) using Node's built-in test runner.

## Configuration (`js/config.js`)

| Setting | Purpose |
|---|---|
| `WEDDING_START` | Countdown target (`2027-12-19T00:00:00+07:00`). Update when the exact ceremony time is confirmed. |
| `RSVP_ENDPOINT` | Optional Formspree or Google Apps Script webhook URL for collecting live guest addresses & RSVPs. Blank saves responses locally in the guest's browser. |
| `MUSIC_SRC` | Optional path to a licensed local audio file (auto-fades in on door click). When blank, the Vinyl Music drawer uses Spotify's official embed for Elvis Presley's *"Can't Help Falling in Love"*. |

## Art and photos

- `scripts/draw_art.py` procedurally generates the laser-cut olive lace doors with antique brass doorknobs and ring knockers, garden-rose arch frame, golden-hour Hanoi scene, olive & rose-red botanical envelope, bronze wax seal, rose bouquets & garland, lace border, stamp, and seamless cotton paper texture. Run `pip install pillow resvg_py` then `python scripts/draw_art.py`.
- `scripts/optimize_photos.py` resizes, warm-grades, and strips metadata from the couple's photos (`_private/originals/` -> `assets/photos/`).
- Fonts are self-hosted Google Fonts under the SIL Open Font License (`assets/fonts/OFL-*.txt`).
