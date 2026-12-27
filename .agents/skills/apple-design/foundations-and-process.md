# Screens and flows in Trinket

The shared `design-judgment` skill covers general critique and method. This page
holds what is particular to Trinket.

For a new flow or substantial redesign, use real game content in Trinket's
portrait-first layout. Build on existing visual roles, palette, and typography
from the design system. Let fantasy artwork and meaningful combat or reward
feedback carry Trinket's identity alongside familiar native navigation and
utility controls, and preserve the battlefield, fanned hand, and card identity.
Apple's [brand guidance](https://developer.apple.com/videos/play/wwdc2026/251/)
supports distinctive content paired with familiar platform interactions.
New artwork direction belongs to the
[artwork production guide](../../../Docs/Product/ArtworkStyleGuide.md#prompt-construction).

Keep immediate input feedback and scripted combat or reward spectacle. Restraint
in utility screens shouldn't mute meaningful battle effects or sound.

If the visual direction is open, offer two portrait compositions that differ in
hierarchy, density, or artwork placement. When the user approves or rejects a
direction that will inform future work, link the reference beside the owning
feature documentation.

## Render and check

Visible changes need [visual inspection](../../../Docs/Platform/Verification.md#visual-inspection)
at normal phone size. Check focal priority, artwork crops, readable costs and
consequences, control grouping, long names, and the empty, unavailable, loading,
success, and failure states the change can reach. For a new flow, check entry,
primary action, exit, and real press, disabled, and dismissal behavior using
shipping SwiftUI components.

Background: Apple's [Principles of great design](https://developer.apple.com/videos/play/wwdc2026/250/)
and [Design with SwiftUI](https://developer.apple.com/videos/play/wwdc2023/10115/).

## Adapted source

Design-intent, hierarchy, restraint, and critique guidance in this reference,
and the linked typography and writing references, was adapted for Trinket from
Anthropic's [frontend-design skill](https://github.com/anthropics/skills/blob/41bbe19d1a1a7eaab5e7bb9050a417e5c6cffc8f/skills/frontend-design/SKILL.md),
revision `41bbe19d1a1a7eaab5e7bb9050a417e5c6cffc8f` (September 3, 2026).
These are modified adaptations, not the upstream skill. The upstream material
is licensed under [Apache-2.0](LICENSE.txt). Web-specific implementation rules
and style prescriptions were omitted; Trinket's design system, native SwiftUI
interactions, artwork direction, and product policies remain authoritative.
