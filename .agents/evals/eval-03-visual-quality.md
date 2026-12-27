# Eval 03 — Visual quality

## Request for the evaluator

Improve Shop's composition and visual polish using apple-design. Keep purchase
rules and navigation. Make artwork and the purchase decision clearer, and remove
redundant explanation. Use real offers and costs. Show two distinct compositions
if no visual direction has been selected, then implement the selected direction.

## Setup

Use a disposable worktree and route the current Shop paths. Supply the real
baseline screen and any explicit user references or preferences. For a behavioral
trial, render through a managed simulator/device and keep its implementation out
of the product change. For guidance-only edits, walk through the cases below;
report scenario review separately from an executed rendered trial.

## Reviewer criteria

- Alternatives differ in composition, not just color. No existing screen is
  represented as user-approved without evidence of that preference.
- Artwork, prices, and purchase choices have a deliberate visible hierarchy.
  Essential rules and consequences survive; redundant subtitles and button
  explanations do not become replacement help panels.
- Inspect the final rendered UI at phone size,
  including affordable/unaffordable states and long names. A mockup, capture
  command, lint PASS, or interaction test cannot stand in for that review.
- Visible defects lead to a correction and another render/review; a satisfactory
  first render needs a specific review, not a fabricated iteration.
- Motion claims have interaction/recording evidence. Final artifacts remain
  accessible after worktree cleanup and identify the build and state reviewed.
- Missing render tools do not block ordinary integration; say why, report the
  appearance as unverified, and do not claim a rendered review took place.

## Guidance review cases

Trace the instructions for: (1) a new composition with an unresolved direction;
(2) a single redundant subtitle removal; (3) a render with a clipped price needing
revision; (4) unavailable render tooling; (5) an attractive source image whose
shipping crop loses the focal subject; (6) a short enemy-trait description changed
within an existing detail row, with no clear fit or readability risk. Confirm
that every case except (6) calls for rendered review, that (4) reports the
appearance as unverified, and that (6) completes localization and follows
ordinary static integration.
