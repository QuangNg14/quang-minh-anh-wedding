# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
Wedding guests opening a shared link, primarily on phones, travelling to or celebrating in Hanoi on December 19, 2027. Quang and Minh Anh own and maintain the site.

## Product Purpose
An interactive English-language wedding invitation and destination guide for Quang & Minh Anh's celebration in Hanoi, Vietnam. Guests experience the lace-door opening, immediately share their mailing address & RSVP with the fewest clicks possible so physical invitations can be sent, and explore the couple's long-distance journey, wedding weekend, Hanoi traveler's guide (e-visa, Grab, stays), sights, and FAQs.

## Positioning
A custom-coded luxury stationery experience rather than a generic template: laser-cut olive lace doors with antique brass doorknobs, an olive-green envelope lined in deep rose-red botanicals with a rising **A & Q** invitation card, vinyl music player, and curated editorial moments.

## Operating Context
Static site hosted on GitHub Pages under `QuangNg14/quang-minh-anh-wedding`. English only.

## Capabilities and Constraints
- Countdown to December 19, 2027 in Hanoi time (UTC+7), without a technical midnight disclaimer note.
- Interactive mailing-address & RSVP form inside the toggleable invitation letter (local persistence out of the box, 1-line webhook integration via `RSVP_ENDPOINT` in `js/config.js`).
- Vinyl music player featuring Elvis Presley's *"Can't Help Falling in Love"* via Spotify's official embed (no copyrighted audio stored in the repository) plus an optional `MUSIC_SRC` local audio hook.
- Exact venue, times, dress code, and hotel recommendations remain to be announced and are never fabricated.

## Brand Commitments
- Names: **Quang & Minh Anh** across the site, with **A & Q** (**AQ** on circular seals) inside the envelope and monograms.
- Palette: olive-moss green, deep rose-red / burgundy, dusty blush pink, antique champagne gold, and seamless ivory cotton paper.
- Botanical motifs: laser-cut olive filigree lace doors with antique brass doorknobs & ring knockers; burgundy, blush, and ivory garden roses & olive eucalyptus foliage.
- Curated couple photography (not a photo album); zero private material or third-party photos committed.

## Evidence on Hand
- Story milestones (long-distance & geography): together since November 15, 2019 (Hanoi), long distance begins August 13, 2021 (Houston, TX ↔ Philadelphia, PA), first full-time jobs July 2024 (Seattle, WA ↔ New York, NY), moved in together July 29, 2025 (New York), proposal, marriage registered in New York City (June 26, 2026), wedding in Hanoi (December 19, 2027).
- Wedding Weekend order: Welcome & Rehearsal Dinner -> Traditional Tea Ceremony -> The Bridal Procession -> Ceremony & Wedding Banquet.
- Five optimized couple photos in `assets/photos/`; originals stay in git-ignored `_private/`.

## Product Principles
1. Minimal friction: one click on the lace doors opens straight into the invitation and mailing-address form.
2. Reversible tactile delight: return to the doors anytime and open/close the envelope freely.
3. Never invent unconfirmed logistics; keep unknowns transparent.
4. Mobile-first performance, clean contrast, and reduced-motion accessibility.
5. Keep private source files out of version control.

## Accessibility & Inclusion
Keyboard-accessible doors (Enter/Space/Escape), focus-contained modal menu and lightbox, `inert` management on closed intro/letter layers, WCAG AA contrast, and `prefers-reduced-motion` fallbacks.
