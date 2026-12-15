# Quang & Minh Anh · December 19, 2027 · Hanoi

The wedding website for Quang and Minh Anh. It is a static site (plain HTML, CSS, and ES modules) with no runtime dependencies.

Guests unlock the invitation, then the doors part onto a fountain portrait and a handwritten **Save The Date**. The wedding weekend is **18–19 December 2027**; the countdown and calendar event point to the **4 PM vows on December 19** in Hanoi. Guests click the envelope to open the form. After the receiver confirms that their details were saved, the letter returns to its envelope. This is for sending invitations, not attendance RSVPs.

## Editing the invitation

GitHub Pages serves `index.html` and an encrypted `assets/invitation.bin`. The browser decrypts the invitation locally using Web Crypto (PBKDF2-SHA256 and AES-GCM). The password is not sent to the receiver or saved by the site. This is a shared password, not per-guest access control. The public artwork, previously published photos, calendar, and Git history are not protected by it.

From the repository root in PowerShell 7, use the current wedding password. `open` creates the ignored `_private/invitation.html` and will not overwrite it. Skip `open` if you already have the current editable copy. After editing, `seal` verifies the password against the existing encrypted file before replacing it. Never publish the plaintext, password, or original feedback.

```powershell
$env:WEDDING_PASSWORD = Read-Host 'Wedding password' -MaskInput
node scripts\invitation.js open
# Edit _private\invitation.html locally.
node scripts\invitation.js seal
npm test
Remove-Item Env:WEDDING_PASSWORD
```

## Run it locally

```powershell
python -m http.server 5173 --bind 127.0.0.1
```

Open http://127.0.0.1:5173. Keep `--bind 127.0.0.1`: the server exposes the whole folder, including the git-ignored `_private/` directory, so it must not be reachable on the network. The default edition uses watercolor; add `?art=photo` for the photographic version, or `?intro=0` to jump past the doors. The prior rose-door and automatic-envelope design is preserved at git revision `d2a8bc8`.

## Test

```powershell
npm test
```

Run `npm test` locally before publishing frontend changes. It runs the Node tests and the Playwright guest journeys in **Chromium, WebKit and Firefox**; a browser failure fails the command. Browser tests prompt for the wedding password if `WEDDING_PASSWORD` is unset. They serve the site on loopback and do not submit guest information to Google or contact Spotify.

The approved reference in `scripts/artwork/approved-gate-top.png` is locked. The test gate checks both the source fingerprint and the shipped artwork's lettering, flowers and stone arch against it. Do not update the reference or loosen the comparison to make a redesign pass.

The gate requires Node 22.13+, Python Playwright, Pillow and NumPy (`python -m pip install playwright pillow numpy`, then `python -m playwright install chromium webkit firefox`). To use installed Chrome or Edge for the Chromium pass on Windows, set `$env:PW_CHANNEL='chrome'` or `'msedge'`. Use `npm run test:ui` for the browser suite alone. WebKit covers Safari's rendering engine, not the native iOS or macOS Safari app.

Windows Playwright WebKit stalls on inline MP3s. It tests the gate gesture and plays the same decrypted bytes over loopback. For soundtrack changes, also run `guest_music.py` with `PW_BROWSER=webkit` on Linux or macOS to verify inline playback advances.

## Configuration (`js/config.js`)

| Setting | Purpose |
|---|---|
| `WEDDING_START` | Countdown target (`2027-12-19T16:00:00+07:00`). |
| `RSVP_ENDPOINT` | Public submission URL for the couple’s private mailing list. Without it, guests send a private message themselves; there is no automatic delivery or browser storage. |
| `MUSIC_SRC` | Leave blank to use the recording embedded in `#background-audio` inside the encrypted invitation. A relative path overrides it with a public, licensed local file. Without either source the site is silent. Playback starts on the first gate tap, with controls only in the menu. Replaying the gate respects a guest’s pause. |

Guests enter their invitation name(s), email and phone. Mailing address and preferred digital channel are independently optional. Email, phone and any digital delivery instructions share the existing **Preferred Contact** cell as labeled lines.

### Free Google Drive / Google Sheets setup (60 seconds, recommended)

1. Open [sheets.new](https://sheets.new) in **your personal Google account** (keep the sheet private in Google Drive).
2. Click **Extensions > Apps Script**, paste `scripts/address-receiver.gs`, and click **Save**. No script properties or manual headers are required; the script auto-creates column headers (`Received`, `Name(s)`, `Mailing Address`, `Preferred Contact`) on the first submission.
3. Click **Deploy > New deployment > Web app**, set **Execute as: Me** and **Who has access: Anyone**, and authorize. Copy the `/exec` URL into `RSVP_ENDPOINT` in `js/config.js` (never share the sheet link itself).

The configured Google web app expects a nonempty address. When a guest skips it, the site sends the literal `Not provided` to Apps Script, which displays that text in **Mailing Address**. This works with the existing receiver contract; no Google deployment or sheet changes are required. Use only the local tests for fictional submissions.

### Free private database alternative (Cloudflare D1)

Use the couple’s **personal Workers Free account**, not a work account or a paid plan. GitHub Pages serves the static site; it cannot store submissions.

1. In Cloudflare, create a D1 database for the wedding. Run `receiver/schema.sql` in its console.
2. Create a Worker with the code in `receiver/worker.js`. Add a **D1 database binding** named `DB` pointing to the wedding database, then deploy the Worker. It accepts guest submissions only; there is no guest-list read route.
3. Set `RSVP_ENDPOINT` to `https://<your-worker>.<your-subdomain>.workers.dev/invitations`. The Worker allows browser posts from `https://quangng14.github.io`; if the site moves, update that origin. The public endpoint is not a secret or a guarantee against spam; keep the database private and the account on the [free plan](https://developers.cloudflare.com/d1/platform/pricing/).
4. When updating an existing D1 installation, redeploy the Worker; no table migration is needed. It writes an empty string for a missing mailing address, including on the original `NOT NULL` schema, and `NULL` for missing contact. Test fictional submissions locally. Only a successful write opens the navigation menu with a receipt. No database token belongs in frontend code.

With no endpoint, the button opens the guest’s native share sheet, or copies a message for them to send to either partner. Neither action displays a receipt. The site does not read or retain old browser-only preview submissions.

## Art and photos

- `python scripts/build_facade_doors.py` builds the full-bleed 3-door watercolor villa facade with zero left/right margins, intertwined burgundy Q & A crest, swinging olive leaves, and fallback surround (`assets/art/frame.webp`, `door-left.webp`, `door-right.webp`, `wall-bg.webp`) from `_private/originals/heic-design.png`.
- The envelope layers (`invitation-*.webp`) and camera (`story-camera.webp`) are cropped from the supplied artwork. `scripts/draw_art.py` generates the lace border and seamless cotton paper texture. The hero uses the couple’s fountain portrait rather than the lake-and-tower illustration.
- `python scripts/paint_fountain.py` exports both portrait editions (`fountain-watercolor.webp` from `_private/originals/fountain-watercolor-source.png` and `fountain-photo.webp` from `_private/notion-review/background.jpg`) without metadata.
- `scripts/optimize_photos.py` resizes, warm-grades, and strips metadata from the couple's photos (`_private/originals/` -> `assets/photos/`).
- The countdown uses the supplied crosswalk wedding portrait in two metadata-free WebP sizes, 600 and 900 pixels wide.
- Fonts are self-hosted Google Fonts under the SIL Open Font License (`assets/fonts/OFL-*.txt`).
