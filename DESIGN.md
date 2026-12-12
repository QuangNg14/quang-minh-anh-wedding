# Design

A paper save the date: wordless olive lace doors open onto the couple’s fountain portrait. Burgundy twin heart lockets marked **A** and **Q** sit in the sky above the date; the lower edge of the portrait holds the mailing-address invitation.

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

- Display calligraphy: WindSong for *Save The Date*, envelope names, and invitation letter title & signature (paired with Pinyon Script for compact monograms and section headings).
- Engraved small-caps serif: Cormorant SC (400–600) in olive stationery ink for couple names, wedding dates, Hanoi location, and tagline beneath *Save The Date*.
- Editorial serif: Cormorant Garamond (400–600) for body copy, italic lines, and form fields.
- Self-hosted WOFF2 fonts with SIL Open Font License files in `assets/fonts/`.

## Components

- **Architectural Doors:** A full-bleed watercolor villa with three sage-olive doors on desktop and a center-door crop on phones. The fixed upper gate is approved artwork: preserve its original burgundy lettering, flowers and stone arch. Do not redraw, replace or regenerate that design without the couple's explicit approval. The “Save the date →” control sits over the steps.
- **Portrait:** Watercolor by default, with the original photographic treatment available at `?art=photo`. The names, place and date belong on the portrait, not on the doors.
- **Interactive Envelope:** The address link presents a sealed olive envelope. Clicking the envelope or activating the seal or flap opens the letter; entering the site, waiting, or following `#letter` never unseals it. A confirmed save leads to the section menu.
- **Music:** There is no music button on the invitation. A configured licensed local audio file plays on first entry, with native audio controls in the menu. Without a file, the site is silent.
- **Stationery Sections:** Arched gold-rimmed portraits, polaroids with blush washi tape, 9-slice crochet-lace Wedding Weekend card, Hanoi travel postcard + Traveler's Pocket Guide (Vietnam e-visa & Grab), burgundy-pinned guidebook, FAQ accordion, and garden-rose garland footer (`garland.webp`).

## Motion

- The leaves swing on fixed hinges. Behind them the fountain, lettering and invitation link share one camera move: a close view recedes to its natural size as the facade fades. The page becomes interactive when the fade finishes. Escape skips directly to the settled invitation; the envelope opens only on request.
- The top bar `Doors` control smoothly brings the closed doors back without reloading; the envelope toggles open and closed repeatedly via a 3D flap rotation paired with a `grid-template-rows` slot expansion and vertical slide.
- `prefers-reduced-motion: reduce` replaces 3D swings, sweeps, drawer slide-in, and vinyl spin with clean fades.
- Seamless toroidal `paper.webp` provides cotton grain without tiling seams; animated assets ship as WebP bitmaps for smooth mobile compositing.
