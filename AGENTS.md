# Guest-facing changes

- Preserve the approved gate top in `scripts/artwork/approved-gate-top.png`. Do not redraw its initials or substitute another crest, including during an asset rebuild. A change to that artwork requires explicit approval.
- Run `npm test` locally on the final frontend candidate before handing it off or publishing it. It includes the artwork check and Playwright journeys in Chromium and WebKit. A unit-only run, a mocked component, or a screenshot of the final state does not replace those journeys.
- For changes to the entrance, inspect intermediate frames on a phone and desktop as well as the final invitation. Keep test submissions local; never send fixture addresses to the live receiver.
