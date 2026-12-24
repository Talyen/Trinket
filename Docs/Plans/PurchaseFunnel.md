---
type: execution-plan
status: active
created: 2026-12-24
updated: 2026-12-24
expires: 2027-01-20
---

# From first download to Full Game

Use with [daily rotation](LaunchAds.md#repeat-or-stop) and the
[store experiments](StoreConversion.md). Optimize the cost of bringing in
players who explore the game and unlock more of it. Keep the free game intact.

## December 24 audit

[Apple exports](../../Attribution/README.md) refreshed December 24. US Sales
and Trends includes 13, 16 and 17 first app units on Dec 21–23 Pacific and
5, 3 and 4 paid unlock units, respectively. That is $42 in proceeds. The
purchase dates do not identify who installed during those three days.

US standard Analytics by UTC download date, excluding flagged preorders,
through Dec 23. These are reported units grouped by date and source.

| Download date | Search first | Browse first | App referral first | Web referral first | Reported unlock units so far | Days observed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Dec 21 | 6 | 1 | 1 | 3 | 4 | 3 |
| Dec 22 | 7 | unknown | 5 | 1 | 1 | 2 |
| Dec 23 | 3 | 1 | 7 | 1 | 4 | 1 |

Two Dec 23 unlocks appeared under app referral / store sheet. Detailed
purchase rows did not identify a network. Dec 21 browse alone reports two
units against one first download. Never interpret those aggregates as a
linked buyer conversion rate. Search and browse may include Apple Ads.
The three daily observations cannot establish an organic lift.

## Where the offer appears

Static source review, without live checkout timing or player telemetry.

- [Starter selection](../../Trinket/Features/Onboarding/StarterRouletteScreen.swift)
  lets a player pick Rogue for free. Selecting Fox changes the action to
  unlock. Confirming a locked starter opens the offer and returns before
  committing the selection. Check what happens on dismissal and after
  approval. A Fox-led ad may attract a player who expects to start with Fox.
- [Content access](../../Packages/TrinketAppState/Sources/TrinketAppState/Play/PlayContentAccess.swift)
  gates chapter 4, later Voyage locations, Spire floor 11 and Labyrinth
  floor 4. The first three chapters contain 30 authored stages, including
  12 battle entries. A player can encounter a locked character earlier
  through Collection or recruitment. Contracts remain unlimited.
  Options offers a voluntary route. See [access rules](../Product/Monetization.md).
- [Offer presentation](../../Trinket/Features/Monetization/FullGameOfferHost.swift)
  prepares contextual art before presenting the cover. Repeated requests
  during preparation are ignored. Check the delay on a cold device.
  [Checkout](../../Trinket/Features/Monetization/FullGameOfferView.swift)
  uses the same three benefits across origins, StoreKit pricing, close,
  restore, privacy, retry and purchase feedback. Ownership changes dismiss
  the offer. Access still follows normal recruitment outside starter choice.
- [Chapter review](../../Trinket/Features/Play/ChapterReviewPrompt.swift)
  already uses the first victory and return to the campaign list. Keep
  purchase requests away from that moment.

## Next checks and tests

1. On a clean sandbox profile compare Rogue and Fox selection. Cancel,
   return to a free choice, then verify purchase, preserved selection,
   pending approval, restore, restricted payments and offline retry.
   Repeat at the first locked chapter. Check the displayed localized price,
   immediate feedback and path back to play. Record failures before changing copy.
2. First test the selected character's actual benefit in the existing offer
   when reached from starter selection. Preserve the price, artwork, free
   choices and dismissal. Then separately test a preview of the next chapter
   at the chapter 4 gate. No automatic interruption or new trailer.
3. Apple reports cannot distinguish offer exposure, cancellation or checkout
   failure. Use observed sandbox steps for usability. Keep app changes separate
   from paid page tests. Compare mature cohorts under similar acquisition mix,
   logging version and territory. A before/after change alone cannot prove cause.
4. Recheck the Dec 21–23 cohorts after Dec 27–29, Jan 3–5 and Jan 19–21
   UTC respectively, allowing for reporting lag. Carry the last read into
   the next plan review. Record unknowns and refunds separately.
