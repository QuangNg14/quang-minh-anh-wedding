# Design

A luxury paper wedding invitation brought to life on the web: olive laser-cut lace arched doors with antique brass doorknobs open onto golden-hour Hanoi and an olive-and-rose-red interactive envelope whose **A & Q** invitation card slides out from inside.

## Color

Sampled from the couple's palette deck and stationery references. Tokens live at the top of `css/styles.css`.

| Role | Token | Value |
|---|---|---|
| Cotton ivory paper | `--ivory` | #faf6ee |
| Soft petal blush | `--blush` | #f4e6ea |
| Dusty blush silk | `--blush-mid` | #dfbac5 |
| Sage mist | `--sage-mist` | #ecefe3 |
| Olive lace & envelope cover | `--olive` | #5f6b3a |
| Deep olive velvet (countdown, footer) | `--olive-deep` | #3d4721 |
| Deep rose-red (liner, formal invite, schedule band) | `--rose-red` | #560e28 |
| Oxblood depth | `--rose-deep` | #3c0619 |
| Antique champagne gold | `--gold`, `--gold-light` | #c7a45a, #ebd08d |
| Body & secondary ink | `--ink`, `--ink-soft` | #322f25, #595342 |

All text pairings exceed WCAG AA (ivory on deep olive ~9.8:1, gold-light on deep olive ~6.4:1, ivory on deep rose-red ~12.4:1, rose-red on ivory ~11.1:1). Dark sections use `--gold-light` focus rings.

## Typography

- Display script: Pinyon Script for couple names, headings, and captions.
- Editorial serif: Cormorant Garamond 500 for body copy, italic for romantic lines and form labels, and 600 tracked uppercase for dates and metadata.
- Self-hosted WOFF2 fonts with SIL Open Font License files in `assets/fonts/`.

## Components

- **Lace Doors:** Transparent openwork olive laser-cut baroque lace leaves with sculpted antique brass backplates, doorknobs, and hanging ring knockers (`door-left.webp`, `door-right.webp`), framed by a garden-rose arch (`frame.webp`).
- **Interactive Envelope:** Olive-green cotton cover (`envelope-body.webp`, `envelope-flap-front.webp`) with antique bronze `AQ` wax seal (`seal.svg`), hinging open in 3D to expose the deep rose-red peony liner (`envelope-flap-liner.webp`, `envelope-inside.webp`) while the concise **A & Q** `Kindly RSVP` mailing-address card rises directly out of the pocket.
- **Vinyl Music Drawer:** Miniature vinyl button in the top bar opening an olive-and-gold sleeve drawer with Elvis Presley's *"Can't Help Falling in Love"* via Spotify embed (or optional local `MUSIC_SRC` audio).
- **Stationery Sections:** Arched gold-rimmed portraits, polaroids with blush washi tape, 9-slice crochet-lace Wedding Weekend card, Hanoi travel postcard + Traveler's Pocket Guide (Vietnam e-visa & Grab), burgundy-pinned guidebook, FAQ accordion, and garden-rose garland footer (`garland.webp`).

## Motion

- Clicking anywhere on the lace doors swings the lace leaves inward (2.2 s, GPU-composited transforms), glides through the arch onto Hanoi, writes in "Save the Date", and gently unseals the envelope so the **A & Q** address card rises from inside in one click.
- The top bar `Doors` control smoothly brings the closed doors back without reloading; the envelope toggles open and closed repeatedly via a 3D flap rotation paired with a `grid-template-rows` slot expansion and vertical slide.
- `prefers-reduced-motion: reduce` replaces 3D swings, sweeps, drawer slide-in, and vinyl spin with clean fades.
- Seamless toroidal `paper.webp` provides cotton grain without tiling seams; animated assets ship as WebP bitmaps for smooth mobile compositing.
