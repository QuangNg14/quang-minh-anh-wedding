# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
Wedding guests opening a shared link, primarily on phones, travelling to or celebrating in Hanoi on December 19, 2027. Quang and Minh Anh own and maintain the site.

## Product Purpose
An English-language save the date and destination guide for Quang & Minh Anh’s Hanoi wedding weekend, 18–19 December 2027. Guests can share a mailing address for their paper invitation, read the couple’s long-distance story and plan a day in their home city. Attendance is requested with the formal invitation, not here.

## Positioning
A custom-coded luxury stationery experience rather than a generic template: laser-cut olive lace doors with antique brass doorknobs, an olive-green envelope lined in deep rose-red botanicals with a rising **A & Q** invitation card, vinyl music player, and curated editorial moments.

## Operating Context
Static site hosted on GitHub Pages under `QuangNg14/quang-minh-anh-wedding`. English only.

## Capabilities and Constraints
- Countdown to December 19, 2027 in Hanoi time (UTC+7), without a technical midnight disclaimer note.
- Invitation-details letter, presented by request. A private receiver saves names, mailing address and optional international contact; the section menu follows a confirmed save. With no receiver, guests can instead message either partner. Details are not persisted in the browser.
- Vinyl music player featuring Elvis Presley's *"Can't Help Falling in Love"* via Spotify's official embed (no copyrighted audio stored in the repository) plus an optional `MUSIC_SRC` local audio hook.
- Exact venue, times, dress code, and hotel recommendations remain to be announced and are never fabricated.

## Brand Commitments
- Names: **Quang & Minh Anh** across the site, with **A & Q** (**AQ** on circular seals) inside the envelope and monograms.
- Palette: olive-moss green, deep rose-red / burgundy, dusty blush pink, antique champagne gold, and seamless ivory cotton paper.
- Botanical motifs: olive wrought-iron Beaux-Arts 3-door facade over warm pale-yellow limestone watercolor with an olive-and-pink floral **Q & A** oval crest above the main gate; burgundy foliage and paired A & Q heart lockets on the envelope stationery (no roses on the envelope).
- Curated couple photography (not a photo album); zero private material or third-party photos committed.

## Evidence on Hand
- Story milestones (long-distance & geography): together since November 15, 2019 (Hanoi), long distance begins August 13, 2021 (Houston, TX ↔ Philadelphia, PA), first full-time jobs July 2024 (Seattle, WA ↔ New York, NY), moved in together July 29, 2025 (New York), proposal, marriage registered in New York City (June 26, 2026), wedding in Hanoi (December 19, 2027).
- Wedding Weekend order: Welcome & Rehearsal Dinner -> Traditional Tea Ceremony -> The Bridal Procession -> Ceremony & Wedding Banquet.
- Curated couple photographs, including the fountain portrait supplied with the review. Originals and review screenshots stay in git-ignored `_private/`.

## Product Principles
1. Show the fountain save the date first. One intentional click on its address button presents and unseals the envelope.
2. Reversible tactile delight: return to the doors anytime and open/close the envelope freely.
3. Never invent unconfirmed logistics; keep unknowns transparent.
4. Mobile-first performance, clean contrast, and reduced-motion accessibility.
5. Keep private source files out of version control.

## Accessibility & Inclusion
Keyboard-accessible doors (Enter/Space/Escape), focus-contained modal menu and lightbox, `inert` management on closed intro/letter layers, WCAG AA contrast, and `prefers-reduced-motion` fallbacks.
