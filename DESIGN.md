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

- **Architectural Doors:** Three-door Beaux-Arts wrought-iron facade (`frame.webp`) painted with layered olive-and-sage watercolor shade blocks over a harmonious multi-watercolor limestone wall (sunlit pale buttercream yellow, warm ochre, blush travertine, and pale sky-blue mist synced to `fountain-watercolor.webp` and `wall-bg.webp`), crowned above the center arch by an olive-and-pink floral oval crest with intertwined **Q & A** letters. Wide screens show all three doors; narrow portrait phones frame the center arched main door only (feathering the flanking bays cleanly into `wall-bg.webp`). The two center door leaves (`door-left.webp`, `door-right.webp`) swing inward below the fixed fanlight transom while the facade stays put and the fountain watercolor smoothly expands outward (`scale(0.94)` to `scale(1.04)`). The only caption is a clickable “Save the date” with a fine right arrow below the facade.
- **Portrait:** Watercolor by default, with the original photographic treatment available at `?art=photo`. The names, place and date belong on the portrait, not on the doors.
- **Interactive Envelope:** An olive-green cotton cover, bronze `AQ` seal and burgundy foliage lining without roses. The envelope rises, pauses, then slowly opens to a scrollable letter topped by the same heart lockets. A confirmed save leads to the section menu.
- **Music:** The vinyl drawer contains the official Spotify player for Elvis Presley's *"Can't Help Falling in Love"*. A licensed `MUSIC_SRC` enables background playback on the door gesture and a separate one-click off control. Without one, guests choose Listen and press Play in Spotify.
- **Stationery Sections:** Arched gold-rimmed portraits, polaroids with blush washi tape, 9-slice crochet-lace Wedding Weekend card, Hanoi travel postcard + Traveler's Pocket Guide (Vietnam e-visa & Grab), burgundy-pinned guidebook, FAQ accordion, and garden-rose garland footer (`garland.webp`).

## Motion

- Clicking anywhere on the doors swings the center olive leaves inward while the facade stays stationary and the fountain watercolor behind them glides smoothly outward from inside the doorway (`scale(0.94)` to `scale(1.04)`). “Save The Date” writes from left to right while the remaining lettering comes forward. The envelope is not part of this reveal.
- The top bar `Doors` control smoothly brings the closed doors back without reloading; the envelope toggles open and closed repeatedly via a 3D flap rotation paired with a `grid-template-rows` slot expansion and vertical slide.
- `prefers-reduced-motion: reduce` replaces 3D swings, sweeps, drawer slide-in, and vinyl spin with clean fades.
- Seamless toroidal `paper.webp` provides cotton grain without tiling seams; animated assets ship as WebP bitmaps for smooth mobile compositing.
