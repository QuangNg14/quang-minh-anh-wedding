# Quang & Minh Anh · December 19, 2027 · Hanoi

The wedding website for Quang and Minh Anh. It is a static site (plain HTML, CSS, and ES modules) with no runtime dependencies.

Textless olive lace doors open onto a fountain portrait and twin **A & Q** heart lockets. The save the date is for **18–19 December 2027**; the ceremony, countdown, and calendar event are on **19 December**. Guests choose “Kindly share your address with us” to bring up the envelope. This is not an attendance RSVP.

## Run it locally

```powershell
python -m http.server 5173 --bind 127.0.0.1
```

Open http://127.0.0.1:5173. Keep `--bind 127.0.0.1`: the server exposes the whole folder, including the git-ignored `_private/` directory, so it must not be reachable on the network. The default edition uses watercolor; add `?art=photo` for the photographic version, or `?intro=0` to jump past the doors. The prior rose-door and automatic-envelope design is preserved at git revision `d2a8bc8`.

## Test

```powershell
npm test
```

Runs the countdown and address-receiver tests using Node's built-in test runner.

## Configuration (`js/config.js`)

| Setting | Purpose |
|---|---|
| `WEDDING_START` | Countdown target (`2027-12-19T00:00:00+07:00`). Update when the exact ceremony time is confirmed. |
| `RSVP_ENDPOINT` | Public submission URL for the couple’s private mailing list. Without it, guests send a private message themselves; there is no automatic delivery or browser storage. |
| `MUSIC_SRC` | Optional path to a licensed local audio file (auto-fades in on door click). When blank, the Vinyl Music drawer uses Spotify's official embed for Elvis Presley's *"Can't Help Falling in Love"*. |

### Collecting addresses in a private Google Sheet

1. In **your personal Google account**, create a private sheet with a tab named `Invitations` and column headings `Received`, `Name(s)`, `Postal address`. Do not publish or share the sheet with guests.
2. In **Extensions > Apps Script**, paste `scripts/address-receiver.gs`. In **Project Settings > Script properties**, set `SHEET_ID` to the spreadsheet ID (between `/d/` and `/edit` in its URL).
3. Deploy as a **Web app**, executing as yourself, with access for **Anyone** so guests need no Google login. Put the deployment’s `/exec` URL, not the sheet link, into `RSVP_ENDPOINT`. The receiver is write-only to visitors; submitted addresses are never returned or written to the public site.
4. Before inviting guests, submit a fictional name and postal address from the site while signed out of Google. Confirm **both** the receipt on screen and the row in your private sheet. Remove the test row. For another receiver, accept `FormData` fields `name` and `address`, allow browser cross-origin reads, and return a successful HTTP response with JSON `{"ok":true}` **only after storing the entry**.

With no endpoint, the button opens the guest’s native share sheet, or copies a message for them to send to either partner. Neither action displays a receipt. The site does not read or retain old browser-only preview submissions.

## Art and photos

- `scripts/draw_art.py` generates the lace doors, burgundy calla and blush trumpet-lily arch, botanical envelope, seal, garland and paper texture. The hero uses the couple’s fountain photograph rather than the lake-and-tower illustration.
- `python scripts/paint_fountain.py` rebuilds both portrait editions from `_private/notion-review/background.jpg` using Pillow, without copying original metadata.
- `scripts/optimize_photos.py` resizes, warm-grades, and strips metadata from the couple's photos (`_private/originals/` -> `assets/photos/`).
- Fonts are self-hosted Google Fonts under the SIL Open Font License (`assets/fonts/OFL-*.txt`).
