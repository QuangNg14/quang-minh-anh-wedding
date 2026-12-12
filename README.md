# Quang & Minh Anh · December 19, 2027 · Hanoi

The wedding website for Quang and Minh Anh. It is a static site (plain HTML, CSS, and ES modules) with no runtime dependencies.

The lace doors and the small **Save the date →** control beneath them open onto a fountain portrait. The save the date is for **18–19 December 2027**; the ceremony, countdown, and calendar event are on **19 December**. The rose-free envelope carries the same twin heart lockets as the portrait. Guests can share names, a postal address and an optional international contact, not an attendance RSVP.

## Run it locally

```powershell
python -m http.server 5173 --bind 127.0.0.1
```

Open http://127.0.0.1:5173. Keep `--bind 127.0.0.1`: the server exposes the whole folder, including the git-ignored `_private/` directory, so it must not be reachable on the network. The default edition uses watercolor; add `?art=photo` for the photographic version, or `?intro=0` to jump past the doors. The prior rose-door and automatic-envelope design is preserved at git revision `d2a8bc8`.

## Test

```powershell
npm test
```

Runs the countdown and address-receiver tests, including inserts into SQLite, using Node 22.13 or later.

For browser regressions, run `python tests/guest_motion.py -v` and `python tests/guest_music.py -v` with Python Playwright and its Chromium browser installed. Set `PW_BROWSER=webkit` to exercise WebKit, or `PW_CHANNEL=msedge` for installed Edge. The tests serve the checkout on loopback and do not send guest data or contact Spotify.

## Configuration (`js/config.js`)

| Setting | Purpose |
|---|---|
| `WEDDING_START` | Countdown target (`2027-12-19T00:00:00+07:00`). Update when the exact ceremony time is confirmed. |
| `RSVP_ENDPOINT` | Public submission URL for the couple’s private mailing list. Without it, guests send a private message themselves; there is no automatic delivery or browser storage. |
| `MUSIC_SRC` | Optional licensed audio file. Opening the doors requests playback once; Turn off stops it, and replaying the doors does not restart it. Without a recording, entry is silent and Listen opens the official Spotify player. Guests press Play there; closing the player stops it. |

### Free Google Drive / Google Sheets setup (60 seconds, recommended)

1. Open [sheets.new](https://sheets.new) in **your personal Google account** (keep the sheet private in Google Drive).
2. Click **Extensions > Apps Script**, paste `scripts/address-receiver.gs`, and click **Save**. No script properties or manual headers are required; the script auto-creates column headers (`Received`, `Name(s)`, `Mailing Address`, `Preferred Contact`) on the first submission.
3. Click **Deploy > New deployment > Web app**, set **Execute as: Me** and **Who has access: Anyone**, and authorize. Copy the `/exec` URL into `RSVP_ENDPOINT` in `js/config.js` (never share the sheet link itself).
4. Submit one fictional entry from the site while signed out of Google and confirm both the navigation receipt on screen and the new row in Google Sheets, then delete the test row.

### Free private database alternative (Cloudflare D1)

Use the couple’s **personal Workers Free account**, not a work account or a paid plan. GitHub Pages serves the static site; it cannot store submissions.

1. In Cloudflare, create a D1 database for the wedding. Run `receiver/schema.sql` in its console.
2. Create a Worker with the code in `receiver/worker.js`. Add a **D1 database binding** named `DB` pointing to the wedding database, then deploy the Worker. It accepts guest submissions only; there is no guest-list read route.
3. Set `RSVP_ENDPOINT` to `https://<your-worker>.<your-subdomain>.workers.dev/invitations`. The Worker allows browser posts from `https://quangng14.github.io`; if the site moves, update that origin. The public endpoint is not a secret or a guarantee against spam; keep the database private and the account on the [free plan](https://developers.cloudflare.com/d1/platform/pricing/).
4. From the published site, send a fictional submission and confirm the row in D1 before inviting guests. Only a successful write opens the navigation menu with a receipt. Keep the Worker endpoint and credentials distinct: no database token belongs in frontend code.

With no endpoint, the button opens the guest’s native share sheet, or copies a message for them to send to either partner. Neither action displays a receipt. The site does not read or retain old browser-only preview submissions.

## Art and photos

- `python scripts/build_facade_doors.py` builds the responsive 3-door olive-green Beaux-Arts architectural facade with synced multi-watercolor shade blocks, the intertwined Q & A floral oval crest, and the ambient surround (`assets/art/frame.webp`, `door-left.webp`, `door-right.webp`, `wall-bg.webp`) from `_private/originals/opera-doors.jpg`.
- `scripts/draw_art.py` generates the botanical envelope, seal, garland, lace border, stamp, and seamless cotton paper texture. The hero uses the couple’s fountain portrait rather than the lake-and-tower illustration.
- `python scripts/paint_fountain.py` exports both portrait editions (`fountain-watercolor.webp` from `_private/originals/fountain-watercolor-source.png` and `fountain-photo.webp` from `_private/notion-review/background.jpg`) without metadata.
- `scripts/optimize_photos.py` resizes, warm-grades, and strips metadata from the couple's photos (`_private/originals/` -> `assets/photos/`).
- The countdown uses the supplied crosswalk wedding portrait in two metadata-free WebP sizes, 600 and 900 pixels wide.
- Fonts are self-hosted Google Fonts under the SIL Open Font License (`assets/fonts/OFL-*.txt`).
