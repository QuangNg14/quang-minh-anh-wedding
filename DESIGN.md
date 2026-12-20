# Design

A paper save the date: wordless olive lace doors open onto the couple’s fountain portrait. Burgundy twin heart lockets marked **A** and **Q** sit in the sky above the date; the lower edge of the portrait holds the mailing-address invitation.

## Color

Sampled from the couple's palette deck and stationery references. Tokens live at the top of `css/styles.css`.

| Role | Token | Value |
|---|---|---|
| Cotton ivory paper | `--ivory` | #faf6ee |
| Soft petal blush | `--blush` | #f4e6ea |
| Dusty blush silk | `--blush-mid` | #dfbac5 |
| Olive lace & envelope cover | `--olive` | #5f6b3a |
| Deep olive velvet (countdown, footer) | `--olive-deep` | #3d4721 |
| Deep rose-red (liner, formal invite, schedule band) | `--rose-red` | #560e28 |
| Oxblood depth | `--rose-deep` | #3c0619 |
| Antique champagne gold | `--gold`, `--gold-light` | #c7a45a, #ebd08d |
| Body & secondary ink | `--ink`, `--ink-soft` | #322f25, #595342 |

All text pairings exceed WCAG AA (ivory on deep olive ~9.8:1, gold-light on deep olive ~6.4:1, ivory on deep rose-red ~12.4:1, rose-red on ivory ~11.1:1). Dark sections use `--gold-light` focus rings.

## Typography

- Display calligraphy: WindSong for *Save The Date*, the password screen, invitation letter title and signature, Our Story, Wedding Events, FAQ heading and footer. The menu, countdown heading, header initials and story titles use the same Cormorant SC as the event dates.
- Our Story and FAQs share cotton ivory paper. Story dates stand alone. The first two titles use rose-red, the next two use olive, and the December 2027 title and date share the same gold ink.
- Engraved small-caps serif: Cormorant SC (400–600) in olive stationery ink for couple names, wedding dates, Hanoi location, and tagline beneath *Save The Date*.
- Editorial serif: Cormorant Garamond (400–600) for body copy, italic lines, and form fields.
- Self-hosted WOFF2 fonts with SIL Open Font License files in `assets/fonts/`.

## Components

- **Architectural Doors:** A full-bleed watercolor villa with three sage-olive doors on desktop and a center-door crop on phones. The fixed upper gate is approved artwork: preserve its original burgundy lettering, flowers and stone arch. Do not redraw, replace or regenerate that design without the couple's explicit approval. The “Save the date →” control sits over the steps.
- **Portrait:** Watercolor by default, with the original photographic treatment available at `?art=photo`. The names, place and date belong on the portrait, not on the doors.
- **Interactive Envelope:** The details link presents an embossed olive envelope. The sealed envelope has no close button (Escape or a tap outside closes it); the × appears once the form opens. Activating its bronze seal or flap pauses on the painted garden liner before the pocket drops and the form expands. Only the dialog scrolls. A confirmed save tucks the paper back into the pocket, closes the flap, and presses the seal before showing the receipt and section menu. A failed save keeps the form and the guest’s entries in place.
- **Music:** The soundtrack is embedded in the encrypted invitation. The first gate tap starts playback. A small header icon is the only player control; the menu shows no audio player. Returning to the gate respects a guest’s pause.
- **Stationery Sections:** Arched gold-rimmed portrait, instant prints, lace-framed weekend schedule, eight travel and invitation FAQs, and a simple deep olive farewell.
- **Story camera:** An olive-and-ivory instant camera feeds a caption-free 3:4 image out in five equal jumps over one second as its milestone appears. Dots and arrows navigate five memories without autoplay; arrow keys work in the navigation. Reduced motion swaps the print immediately. The camera sits above the story on phones and beside it on desktop.
- **Desktop layout:** From `60rem`, section colors and paper grain span the viewport. The two weekend days sit side by side. The opening portrait is framed by plain cream paper, and smaller screens keep the stacked invitation.

## Motion

- The leaves part first. The camera then moves through the central doorway while the fountain view settles. The approved gate artwork is unchanged. The gate clears at about 4.7 seconds; guests can use the page without waiting for the lettering to finish.
- “Save The Date” uses the existing WindSong letterforms with a stroke-following SVG mask. The pen starts near 4.2 seconds; the names, dates, place and note appear in order as the final word finishes. Escape settles the invitation immediately; `RETURN` replays the sequence on request.
- Reduced motion uses a short gate dissolve, presents the complete lettering without a delay, and skips the paper-folding and sealing motions.
- Seamless toroidal `paper.webp` provides cotton grain without tiling seams; animated assets ship as WebP bitmaps for smooth mobile compositing.
