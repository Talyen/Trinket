# Trinket Apple API choices

Official Apple sources remain authoritative. This file records Trinket's platform
adoption choices. Motion and materials procedure: [apple-design skill](../../.agents/skills/apple-design/SKILL.md).
Chrome tokens: [TrinketDesignSystem README](../../Packages/TrinketDesignSystem/README.md).
Banned legacy APIs are enforced by `./Scripts/check-api-bans.sh`.

## Platform support

[PD-026](../Product/Decisions.md) establishes iOS 18 as the supported minimum.
Give the newest release primary design attention; an older deployment target must
not prevent adopting useful current APIs or native system behavior. Use small
`#available` checks where an older supported version
needs the existing behavior. Avoid parallel UI frameworks and speculative shims.
Apple recommends [supporting older versions while adopting new APIs](https://developer.apple.com/documentation/xcode/running-code-on-a-specific-version/).

The deployment target is the **minimum** supported OS, not the SDK version or a
maximum OS. The authored values in `project.yml` and `Packages/*/Package.swift`
remain authoritative. Keep iOS 18 support when adopting newer SDKs; a new public
major does not automatically raise the minimum. Review support cost and critical
capabilities before explicitly changing the minimum, preserve saves, and explain
any changed requirement in player-facing release notes. iOS 26+ keeps native glass
and scroll-edge treatments; shared controls use native bordered styles and material
surfaces on iOS 18. Keep the iOS and iPadOS 18.0 App Store compatibility floor.
The [hosted test matrix](PlayerCoverage.md#ci-and-profiles) starts at iOS and
iPadOS 26.

Availability also applies to Swift standard-library conformances and concurrency
runtime features. Indexed rows follow the [ForEach guidance](../../.agents/skills/swiftui-specialist/references/foreach.md);
resource teardown follows [Core lifetime support](../../Packages/TrinketCore/README.md#resource-lifetime)
to preserve the iOS 18.0 minimum.

Test new iOS/Xcode betas and release candidates before launch. [Toolchain selection](../../Scripts/Reference.md#toolchain-ladder)
owns which Xcode CI and local runs use, including version/build logging and helper-tool pins.
The package manifests, `project.yml`, and `.swiftformat` own their respective
tool, language, and formatting versions. The language mode is distinct from the
compiler and package tools versions:
`swiftc -swift-version` accepts `6`, not `6.4`. Do not change `SWIFT_VERSION`
merely to match Xcode's bundled Swift compiler.

## Portrait device support

[PD-033](../Product/Decisions.md) owns the shared stacked game arrangements for
iPhone, Duo, and native iPad. `project.yml` is authoritative for device families
and orientations; regenerate through the managed build workflow after changes.

iOS 27.1 and later use the native SwiftUI scene root so display transitions,
window geometry, and framework safe areas reach the game directly. All four
orientations are declared for iPhone and iPad. Layout follows current container
geometry rather than device orientation. iPad's larger battle cards still fit the
current window; device identity never substitutes for available dimensions. Keep
enemy-above-party
battle arrangements and vertically stacked hubs in compact and expanded windows.
Bound shelf cards and hub widths so expansion reveals choices instead of indefinitely
enlarging artwork. Detail artwork uses the current usable viewport height as well
as width. Reward screens pin their actions when the usable viewport is short or
wide, including when larger text makes the inline arrangement unsuitable.
The compact horizontal presentation retains tab icons and stacked hubs; native
system bars may move with the available space. Do not add device-specific panels.

Before iOS 27.1, `PortraitAppRoot` retains the upright portrait lock through its
first-party hosting controller. Forward public scene/display inputs into that
hosted root; copying the entire `EnvironmentValues` replaces hosting's internal
accessibility state and hides cold-launch controls.
Text size belongs to the hosting controller's native traits; forwarding a captured
SwiftUI text size overrides native accessibility-audit changes.
Apply blanket safe-area ignoring only to the legacy representable. Native game
content receives system safe areas; full-bleed artwork owns any scoped background
exception. Root scroll-edge and appearance modifiers belong to the shared game content.

`UIRequiresFullScreen` retains legacy orientation compatibility; the system
ignores it starting with iOS 27.1, matching the native root. Maintain runtime
resizing evidence for this versioned opt-out under
[TN3192](https://developer.apple.com/documentation/technotes/tn3192-Migrating-your-app-from-the-deprecated-UIRequiresFullScreen-key).
Verify reachable controls, sheets, and retained battle state through compact,
expanded, and rotated sizes; an orientation declaration alone proves none of them.
Resize during card dragging, inspection, Auto Battle, automatic casts, and outcome
reveal. Confirm that cancelled gestures cannot later commit, commands and rewards
do not repeat, and the active battle and navigation remain intact.
Use live safe areas and measured insets instead of fixed tab-bar or inspector
clearances. Preserve prepared artwork and the shared interaction hierarchy.

## Content beside native bars

At native accessibility text sizes, hero artwork heights become minimums: text
and footers can grow the header, and its measured height owns navigation-title
pinning. Stage titles wrap; active stage footers and metadata stack when needed.
Action labels omit their decorative icon when needed to fit, and ability/equipment
slot grids use a scaled minimum card width. Standard text sizes retain the existing
hero heights, single-line stage titles, horizontal footers, and slot rows. Keep
these accommodations scoped so the usual game presentation stays unchanged.

Keep Auto-Lock disabled only while an active battle is displayed on Play in an
active scene. Browsing and Options retain the system idle timer; tab changes,
battle entry/exit and scene transitions refresh that policy.

Keep a continuous canvas beneath native bars on every screen. The side bar is
system-owned foreground chrome, not a separate app panel. Background artwork,
gradients and decorative effects may extend behind it; readable and actionable
foreground uses the native safe area plus the screen's normal content margins.
Center bounded content in that usable area, not the physical display. Handle each
edge independently; bars can move to the other side in landscape or multitasking.
Do not hard-code a side-bar width, duplicate native insets, or pack controls into
gaps between individual toolbar buttons.

Vertical lists, grids, forms and reading content must keep their entire horizontal
extent clear of the bars. Horizontal shelves may scroll behind them, but native
content margins and snapping must let every card, including both endpoints, settle
fully within the usable area. Preserve native bar hit testing over underlapping
content. Do not blur, duplicate or extend the interactive shelf itself as a background.

`DetailHeroHeader` extends only its decorative artwork with
`backgroundExtensionEffect()` after cropping and blending, then applies overscroll
transforms to the extended artwork together. No outer horizontal clip may cut off
that extension. Its title and footer remain safe-area foreground. Full-screen
scenes extend only their background layer with
`ignoresSafeArea`. Primary actions and their costs stay together inside the content
area; `safeAreaInset` reserves scrolling space for pinned docks. Back, Close,
navigation, filters and global actions retain native placement. Meaningful numeric
balances may retain a horizontal toolbar representation rather than becoming an
unreadable vertical icon. Do not recreate system menus, popovers or StoreKit chrome.

| Screen family | Content treatment and executable owner |
| --- | --- |
| Launch/recovery and empty states | Full canvas; safe-area title, progress and recovery controls in `TrinketApp` and `LaunchWarmupView` |
| Starter hero/companion selection | Full plasma background; safe-area selected card/name/action, horizontal wheel underlap, vertical overflow scrolling in `StarterRouletteScreen` |
| Play, Explore and Spires hubs | Bounded stacked cards inside the safe area in `HubGridScaffold`; wide Explore fits its first two cards vertically with 40-point side margins and extra vertical breathing room |
| Campaign, Contracts, Voyage and Spire routes | Extended scenic header; safe-width stage rows, modifiers and party/actions in `StageSelectScreen` and `StageSelectList` |
| Labyrinth | Safe-width actionable map and bottom inspector in `LabyrinthMapView`; decorative background may underlap |
| Collection and party shelves | Native horizontal underlap, content margins and view-aligned snapping in `CategoryBrowseShelf` |
| Collection, equipment, ability and party grids | Safe-width adaptive cells in `CollectionGridShell` and `OptionPickerGrid`; names, selection and search remain unobstructed |
| Combatant, item, ability and forged/corrupted details | Extended art, safe-area information and action docks in `DetailHeroHeader`, `DetailHeroScrollShell` and detail consumers; hero combatants retain the upper portrait crop |
| Talent trees and post-battle talent choice | Height-bounded extended header; safe-area nodes and bounded bottom inspector in `CombatantTalentsView` |
| Battle | Safe-area field owns combatant, hand, held-card and cast geometry; decorative canvas/effects may extend. `BattleAbilityCardView` uses one horizontal projection for drawing and release; resizing cancels held input |
| Victory, defeat, Mystery rewards and recruitment | Safe-area reveal content and adaptive pinned actions in `RewardRevealShell`; presentation and claim ownership stay outside sizing decisions |
| Shop and Mystery choices | Safe-width merchandise, prices, narrative and choices; content action docks in `ShopEncounterView` and Mystery detail/selection consumers |
| Homestead overview/gallery | Extended scenic header with safe-area wallet, Collect and bounded category cards; adaptive safe-width project grid |
| Homestead buildings | Full scenery; safe-area identity and bounded scrolling controls/benefits in `HomesteadNodeDetailView` |
| Forge, wallet and improvement sheets | Sheet-local safe-area content; reserved cost/action docks and native detents in Forge and Homestead sheet owners |
| Full Game offer | Extended promotional header, safe-area benefits and purchase dock, native StoreKit presentation in `FullGameOfferView` |
| Options and combat log | Native safe-area Form/List content and continuous backgrounds; developer previews follow their owning screen's policy |

This applies to native iPad and ordinary iPhone layouts too. Changes in bar placement,
sheet size or window size must preserve selection, navigation and scroll state.
Use measured reserved regions only where a custom layout needs finer displacement;
ordinary content should rely on native safe areas. Qualification and outstanding
pose/interaction evidence belong to [Player coverage](PlayerCoverage.md).

Apple references: [Prepare your app for iPhone Duo](https://developer.apple.com/videos/play/tech-talks/111461/),
[Raise the bar](https://developer.apple.com/videos/play/tech-talks/111462/), and
[background extension](https://developer.apple.com/documentation/swiftui/view/backgroundextensioneffect()).

## Apple skill references

Two SwiftUI skills incorporate Apple's Xcode guidance:

- [swiftui-specialist](../../.agents/skills/swiftui-specialist/SKILL.md): SwiftUI
  implementation, observation, environment, identity, animation, and localization.
- [swiftui-whats-new-27](../../.agents/skills/swiftui-whats-new-27/SKILL.md): SDK 27
  migration diagnostics, new APIs, and their availability.

The reference snapshot was exported from **Xcode 27.0, build 27A266a**, and
compared on 2026-12-05 against Xcode 27.1 (`27A9275`), whose export has no
content changes for these skills.
Entrypoints and implementation references
are adapted for Trinket: local guidance distinguishes useful defaults from hard
invariants and removes repetitive examples. These are maintained adaptations,
not verbatim Apple policy.
These are on-demand technical references, not additional product or workflow
policy. [Documentation precedence](../README.md#policy-precedence), this page's
platform choices, and the routed package contracts still apply. When a snapshot
conflicts with the selected SDK, verify its public declarations and current Apple
documentation before adopting a symbol or updating the reference.

When refreshing for a new Xcode build, export to a temporary directory, compare
only the two selected skills while preserving local adaptations, then
update the snapshot version here; do not export directly over `.agents/skills/`.
Validate skill frontmatter, local links, and the scoped documentation handoff.

### ios-device snapshot

The [ios-device skill](../../.agents/skills/ios-device/SKILL.md) carries a separate
Apple snapshot for native device inspection, independent of the SwiftUI references
above. Its [input reference](../../.agents/skills/ios-device/references/apple-device-interaction.md)
is adapted from Apple's Xcode 27.0 export, build `27A266a`, obtained on 2026-10-02
with `xcrun agent plugin path --plugin-format codex`, and compared on 2026-12-05
against Xcode 27.1 (`27A9275`), whose export is unchanged. The original export is
retained in Git history at `cef5dd21c` under
`.agents/skills/device-interaction/references/`. Its subagent-only workflow,
default-destination selection and non-iOS examples are excluded from the
operational adaptation. On an Xcode update, export to a temporary location,
compare relevant event semantics, and refresh this section and the reference
without replacing Trinket's session safeguards.

## Design reference routing

Apple HIG and WWDC material informs the [apple-design skill](../../.agents/skills/apple-design/SKILL.md)
topic files (gestures, foundations, materials, writing, feedback); that skill
owns the Trinket application of each source. Revisit the relevant Apple source
when changing the behavior or adopting a new SDK; a reviewed date does not
certify runtime behavior.

Broader accessibility remains governed by PD-014. Native iPad support
follows PD-033 and the [device contract](#portrait-device-support). macOS expansion,
controllers, and new account or AI features need a product use case; appearing on
Apple's design site does not add them to Trinket.
New iOS APIs and symbols are evaluated for value and availability, not deferred
solely because they postdate the minimum supported OS.

## Liquid Glass

Start here: [Adopting Liquid Glass](https://developer.apple.com/documentation/technologyoverviews/adopting-liquid-glass). Custom glass: [Applying Liquid Glass to custom views](https://developer.apple.com/documentation/swiftui/applying-liquid-glass-to-custom-views).

| API | Trinket choice |
|-----|----------------|
| `.tabBarMinimizeBehavior(.onScrollDown)` | Omitted — tab bar stays fully expanded |
| `.toolbarBackgroundVisibility(.hidden)` | Retained on Battle / detail-hero screens |
| `.buttonStyle(.glass)` / `.glassProminent` | Route through `TrinketDesignSystem` (`check-ui-style.py`) |
| Raw `.glassEffect` in feature views | Forbidden — DesignSystem only |

Let system chrome adopt glass where it does not fight art-forward screens. Use glass sparingly through existing semantic components, such as compact resource chips. Dense Collection / Inventory / Options stay on solid themed surfaces. Floating combat feedback follows the [BattleFeature rendering contract](../../Packages/TrinketBattleFeature/README.md#uikit-feedback-island). Do not stack glass on glass. Accessibility: PD-014.

## Current vs banned SwiftUI

| Area | Use | Do not reintroduce |
|------|-----|-------------------|
| Navigation | `NavigationStack` | `NavigationView` |
| State | `@Observable`, `@Environment(Type.self)`, `@Bindable` | `ObservableObject`, `@Published`, `@StateObject`, `@EnvironmentObject` |
| Change handling | two-parameter `onChange` | single-parameter `onChange` |
| Tabs | `Tab(...)` + `TabView(selection:)` | `.tabItem` + `.tag` on roots |

## Purchases and unused frameworks

Full Game uses StoreKit; [Purchases.md](Purchases.md) owns its development and
release workflow. New 3D work would use RealityKit, not SceneKit. GameKit and
Foundation Models are unused.

## App icon

Trinket selects its repo-local `AssetSources/` Icon Composer package in `ArtManifest/app-icon.tsv` and installs
it as `Trinket/AppIcon.icon` via `Scripts/prepare-app-icon.sh`. Keep edits in the
authored package. [Icon Composer](https://developer.apple.com/documentation/xcode/creating-your-app-icon-using-icon-composer)
owns the platform format; use the version compatible with the selected toolchain.

When changing the icon or adopting a new major OS, inspect recognition and clipping
at small Home Screen size across default, dark, clear, and tinted appearances
available on that OS. Preserve the same identifying silhouette across appearances;
let the system apply masking and material effects. Use the official
[app icon guidance](https://developer.apple.com/design/human-interface-guidelines/app-icons)
and templates to assess safe composition. A layered package alone does not prove
every appearance works, and an illustrative icon does not automatically need to
be redrawn as a flat symbol.
