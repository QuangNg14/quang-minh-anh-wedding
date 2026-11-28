# Design

A wedding invitation you walk into. Painted garden doors open onto watercolor Hà Nội at golden hour, and the page continues as stationery.

## Color

From the couple's palette deck. Tokens live at the top of `css/styles.css`.

| Role | Token | Value | Source swatch |
|---|---|---|---|
| Paper | `--ivory` | #fbf7ee | |
| Band: countdown | `--plum` | #672e4b | Plummed Depths |
| Script headings | `--berry` | #86305a | Berry Wine |
| Bougainvillea, focus | `--magenta` | #94116d | Magenta Lacquer |
| Band: schedule | `--olive` | #6b6c40 | Commander Green |
| Footer, dark text | `--olive-deep` | #4e4b38 | Dewy Mulch |
| Greenery accents | `--leaf` | #587341 | Banana Palm |
| Thê Húc bridge, map pins | `--red` | #a52a2f | Pompeian Red |
| Numbers on plum | `--gold` | #daa31a | Fleur de Lis |
| Gold text on light | `--gold-ink` | #8a6410 | darkened Fleur de Lis |
| Sections | `--blush`, `--butter` | #f3e3e5, #f4eccb | 9302 C, Duckling |

Text pairings meet WCAG AA: ivory on plum is about 9.5:1, ivory on olive about 5:1, and berry on ivory about 7.6:1.

## Type

- Script: Pinyon Script for names, section titles and captions.
- Text: Cormorant Garamond 500 for body copy, and 600 in uppercase with wide tracking for labels.
- Both are self-hosted with Vietnamese subsets.

## Components

- Intro doors: trellis frame with bougainvillea and kumquats, olive leaves with brass ring knockers, and a wall made from a box-shadow with a doorway-shaped hole.
- Plum envelope with a lace flap, ivory wax seal (monogram QM) and a calla lily. The invitation card slides out.
- Polaroids with washi tape (story), arch-framed portraits with a gold hairline (countdown, travel), a lace 9-slice card (schedule), a postcard with a Tháp Rùa stamp and postmark (travel), a numbered guidebook list with red pins (things to do), and accordion FAQs.

## Motion

- One authored opening. The leaves swing open into the garden (2.4 s), as in the reference video, then the camera pushes through the doorway; the zoom is solved so every viewport corner ends inside the arch. The scene settles from 1.16×, and the title writes itself in with a sweeping mask.
- Elsewhere, motion is limited to the envelope opening and story items rising in.
- Reduced motion replaces all of this with fades.
- Animated art ships as WebP bitmaps, not SVG, so phones don't re-rasterize during the zoom.
