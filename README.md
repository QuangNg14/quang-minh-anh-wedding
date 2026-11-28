# Quang & Minh Anh · 19.12.2027 · Hà Nội

The wedding website for Nhật Quang and Ngô Minh Anh. It is a static site (plain HTML, CSS and JavaScript modules) with no runtime dependencies.

Guests tap painted garden doors that swing open onto a watercolor Hà Nội, then scroll through a countdown, an envelope invitation, our story, the schedule with a short guide to Vietnamese weddings, travel notes, things to do in Hà Nội, and FAQs. The site is in Vietnamese and English with a toggle.

## Run it locally

```powershell
python -m http.server 5173 --bind 127.0.0.1
```

Open http://127.0.0.1:5173. Keep the `--bind 127.0.0.1`: the server exposes the whole folder, including the private `_private/` material, so it must not be reachable from the network. The doors play once per browser session. Add `?intro=0` to skip them, or `?lang=en` / `?lang=vi` to force a language. The footer button replays the doors.

## Test

```powershell
npm test
```

This runs the countdown time math (Hà Nội time, UTC+7) with Node's built-in test runner.

## Edit content

| What | Where |
|---|---|
| All visible text, both languages | `js/i18n.js` (keys match `data-i18n` in `index.html`; the HTML holds the Vietnamese fallback) |
| Wedding moment for the countdown | `js/config.js` (`WEDDING_START`; currently 00:00 Hà Nội time because the ceremony time isn't set) |
| Calendar file | `assets/quang-minh-anh-wedding.ics` (all-day event; add a time when known) |
| Colors, type, layout | `css/styles.css` (tokens at the top) |

When the ceremony time is known, update `WEDDING_START`, the `countdown.note` strings, the `schedule.*` rows and the `.ics` file together.

## Art and photos

- `scripts/draw_art.py` draws every illustration from code with seeded randomness (doors, trellis frame, Hà Nội scene, envelope, wax seal, lace, stamp, calla lily). The door, frame and scene are rendered to WebP so phones animate them smoothly. Run `pip install pillow resvg_py` then `python scripts/draw_art.py`.
- `scripts/optimize_photos.py` resizes, grades and strips metadata from the photos. The originals live in `_private/`, which is git-ignored and must never be committed.
- Fonts are self-hosted Google Fonts under the SIL Open Font License (`assets/fonts/OFL-*.txt`).

## Not done yet (needs a decision)

- Ceremony time, venue, dress code and hotel suggestions. These show as "to be announced".
- RSVP. Planned to come with the formal invitation.
- Publishing. GitHub Pages under the QuangNg14 account is a free option once approved.
