# Modifier API reference

Use shared APIs for product colors, typography, glass, and recurring chrome.
Ordinary native layout and control composition remain appropriate, including plain
buttons and system toolbar styling.

| Modifier / API | Use for |
|----------------|---------|
| `.trinketScreenBackground()` | Inherited canvas: `TrinketDesign.Colors.canvas` by default, the shared sheet color beneath `.trinketSheetSurface()` |
| `.trinketSheetSurface()` | Opaque sheet presentation/body surface and inherited canvas color for artwork blends; apply at the sheet boundary |
| `.trinketSurface(_:)` | Secondary panels, cards, and dense rows |
| `.trinketMaterial(_:)` | `.bottomBar`: regular glass on iOS 26+, regular material with a semantic stroke on iOS 18; `.subtleOverlay`: standard ultra-thin material with a semantic stroke; `.frostedPanel`: thin material with a subtle border for Homestead action and benefit panels |
| `.trinketGlassChip(_:)` | Regular-glass capsules on iOS 26+, regular material on iOS 18; `.standard` / `.emphasis` select shared padding and emphasis stroke |
| `.trinketTypography(_:)` | Scalable text hierarchy (`TypographyRole`) |
| `.trinketCardSurface(showsStroke:)` | Card identity tiles (`showsStroke` adds the artwork clip + subtle stroke) |
| `.trinketArtworkPickerSelectionBorder(isSelected:color:lineWidth:)` | Selection border around artwork picker cards |
| `.trinketLockedCardEffect(isLocked:cornerRadius:)` | Subtle desaturation + opaque content blur, larger opaque paper lock with ink edge contrast |
| `TrinketDesign.Layout.collectionGridItems` / `.partyPickerGridItems` / `.hubGridItems(for:)` | Shared collection, party-picker, and size-class hub grids (via `Spacing`) |
| `TrinketDesign.Layout.collectionShelfPreviewLimit` | Peek-shelf card count for Collection / party shelves |
| `.trinketPrimaryActionButton()` | Primary CTAs (`.glassProminent` on iOS 26+, `.borderedProminent` on iOS 18) |
| `.trinketSecondaryActionButton()` | Secondary CTAs (`.glass` on iOS 26+, `.bordered` on iOS 18) |
| `.trinketArtworkCardButtonStyle()` | Press-scale feedback for card buttons; accepts optional `pressedScale` (default `0.99`), with `TrinketMotion.Interaction.choiceCardPressedScale` for talent choices |
| `.trinketCardLabelSpace(_:)` | Reserved label height under cards |
| `.trinketSoftTopScrollEdge(isHidden:)` | Native soft top scroll-edge treatment on iOS 26+, preserving inherited visibility unless `isHidden` is supplied; earlier systems retain native chrome |
| `.trinketToolbarBackgroundHidden { ... }` | Install toolbar content with its shared glass background hidden on iOS 26+; earlier systems retain native toolbar styling |
| `.trinketAccessibilityIdentifier(_:)` | Optional test identifier passthrough |
| `.optionalMatchedTransitionSource(id:in:)` | Matched transitions with an optional namespace |
| `.trinketCollectionShelfCardWidth()` | Peek-shelf width bounded by `Layout.collectionShelfMaximumCardWidth`; expanded windows reveal more cards |
| `.trinketFittedText()` / `.trinketSingleLineFittedText()` | Native text shrinking/wrapping |
| `Text(balanced:)` / `String.trinketBalanced()` | Widow-proof titles |
| `.trinketShineText(colors:)` | Animated shine over explicit colors (Reduce Motion aware, freezes while parked); for a `Shine` model value use FeatureSupport's `shineText(_:)` |
| `TrinketWalletGrid` / `TrinketWalletResourcePill` / `TrinketCompactResourceChip` | Wallet grid and resource pills/chips |
| `.trinketCenteredPrimaryAction()` | Centered lone primary action: starts at half the container width and grows with Dynamic Type, capped inside normal content margins |
| `.trinketOnArtText(_:)` | Opaque paper foreground + crisp ink outline on artwork; iOS 18 adds opaque ink backing for contrast; preserves explicit colored and shine fills |
| `.trinketBottomArtworkBlend(color:)` | Bottom-edge blend into a destination color (inherits the screen/sheet canvas; pass an explicit color for another surface, panel, or section fill below the art) |
| `.trinketSensoryFeedback(_:trigger:enabled:)` | Gate `.sensoryFeedback` on Options haptics toggle |
| `.trinketDecorativeMotion(_:)` | Park decorative clocks (shine, plasma, aura) for a subtree; AND-composed so descendants cannot re-enable under a suppressed ancestor |
| `.trinketPresentationVisibility(_:opacity:)` | Retained/reveal visibility owning opacity, hit testing, and accessibility together without unmounting prewarmed surfaces |
| `.trinketExceptionalLootMotion(trigger:isActive:)` / `.trinketPurchaseMotion(trigger:isActive:)` | One-shot arrival scale for exceptional loot and purchases (Reduce Motion fades instead) |
| `.trinketWalletIncreaseBump(trigger:delay:)` | Wallet increase bump (entrance via `TrinketMotion.Interaction.walletBump`, settle via `press`); package-internal, reached through the wallet pill and chip |

Native toolbar buttons use the system-provided container without custom glass
button styling.

Wallet resource titles use opaque paper text and shrink to fit one line on
all supported systems; see [wallet contrast and layout](VisualRoles.md#surface-roles).
Basic rarity labels use secondary text on iOS 26+ and primary text on iOS 18.

Glass chips and bar materials route through `.glassEffect` inside this package
only. Glass buttons intentionally use `.buttonStyle(.glass/.glassProminent)`,
which is the button-system equivalent, with native material/bordered fallbacks on
iOS 18; feature views must not call either directly — use the `trinket*` modifiers above.

Artwork blends transition full-bleed art into the surface below. Use `.trinketBottomArtworkBlend()` where art meets a lower surface. Keep text-only contrast treatments such as `.trinketOnArtText(_:)` when they serve a separate readability purpose.

For text placed directly over artwork, use `.trinketOnArtText(_:)`: titles receive
a stronger outline than eyebrows and supporting copy. iOS 18 also uses opaque ink
backing because its native audit does not establish contrast from the outline alone.
Keep this fallback in the shared modifier; do not add a text-only gradient or soft
halo behind the label group. Existing outlined combat feedback
keeps its specialized renderer. Labels below artwork and controls with their own
surfaces keep their existing surface treatment.

Platform API notes: [Apple platform reference](../../../Docs/Platform/ApplePlatformReference.md). Fluid motion: [apple-design skill](../../../.agents/skills/apple-design/SKILL.md) (`TrinketMotion`, families `Interaction`/`Reward`/`Shine`/`Content`/`Screen` — animations plus scales, staggers, delays, and durations; prefer these tokens over inline curves). Standing stack rules: [Architecture.md](../../../Docs/Platform/Architecture.md).

Wallet resource pills accept either a numerical balance or a formatted value for
production rates and comparisons. Amounts default to the primary text color;
formatted values accept `valueColor` for semantic states such as insufficient
Homestead costs, which use `TrinketDesign.Colors.destructive`. Increasing numeric
balances bump the whole pill by default; `keepsArtworkStationary: true` bumps only
the amount text so collection artwork remains fixed at its destination. Each pill
exposes its resource title and displayed amount as one accessible element, keeping
its artwork decorative.
