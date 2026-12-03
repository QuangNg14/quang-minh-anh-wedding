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

### Free private database (Cloudflare D1)

Use the couple’s **personal Workers Free account**, not a work account or a paid plan. GitHub Pages serves the static site; it cannot store submissions.

1. In Cloudflare, create a D1 database for the wedding. Run `receiver/schema.sql` in its console.
2. Create a Worker with the code in `receiver/worker.js`. Add a **D1 database binding** named `DB` pointing to the wedding database, then deploy the Worker. It accepts guest submissions only; there is no guest-list read route.
3. Set `RSVP_ENDPOINT` to `https://<your-worker>.<your-subdomain>.workers.dev/invitations`. The Worker allows browser posts from `https://quangng14.github.io`; if the site moves, update that origin. The public endpoint is not a secret or a guarantee against spam; keep the database private and the account on the [free plan](https://developers.cloudflare.com/d1/platform/pricing/).
4. From the published site, send a fictional submission and confirm the row in D1 before inviting guests. Only a successful write opens the navigation menu with a receipt. Keep the Worker endpoint and credentials distinct: no database token belongs in frontend code.

### Existing Google Sheet receiver (alternative)

1. In **your personal Google account**, create a private sheet with a tab named `Invitations` and column headings `Received`, `Name(s)`, `Postal address`, `Preferred contact`. Do not publish or share the sheet with guests.
2. In **Extensions > Apps Script**, paste `scripts/address-receiver.gs`. In **Project Settings > Script properties**, set `SHEET_ID` to the spreadsheet ID (between `/d/` and `/edit` in its URL).
3. Deploy as a **Web app**, executing as yourself, with access for **Anyone** so guests need no Google login. Put the deployment’s `/exec` URL, not the sheet link, into `RSVP_ENDPOINT`. The receiver is write-only to visitors; submitted addresses are never returned or written to the public site.
4. Before inviting guests, submit a fictional entry from the site while signed out of Google. Confirm **both** the receipt and the row in your private sheet. For any receiver, accept `FormData` fields `name`, `address`, optional `contact`, and return a successful HTTP response with JSON `{"ok":true}` **only after storing the entry**.

With no endpoint, the button opens the guest’s native share sheet, or copies a message for them to send to either partner. Neither action displays a receipt. The site does not read or retain old browser-only preview submissions.

## Art and photos

- `scripts/draw_art.py` generates the lace doors, burgundy calla and blush trumpet-lily arch, botanical envelope, seal, garland and paper texture. The hero uses the couple’s fountain photograph rather than the lake-and-tower illustration.
- `python scripts/paint_fountain.py` rebuilds both portrait editions from `_private/notion-review/background.jpg` using Pillow, without copying original metadata.
- `scripts/optimize_photos.py` resizes, warm-grades, and strips metadata from the couple's photos (`_private/originals/` -> `assets/photos/`).
- The countdown uses the supplied crosswalk wedding portrait in two metadata-free WebP sizes, 600 and 900 pixels wide.
- Fonts are self-hosted Google Fonts under the SIL Open Font License (`assets/fonts/OFL-*.txt`).
