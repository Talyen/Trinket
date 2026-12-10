# Architecture

High-level structure for Trinket.

## Repository layout

```text
Trinket/                    Thin app target — entry, roots, non-Battle product screens
  App/                      TrinketApp, ContentView, launch/error presentation
  Features/                 Play, Collection, Homestead, Options, Onboarding, and Full Game offer screens
  Assets.xcassets           Processed art (HEIC) from ArtManifest
  Media/Music               AAC tracks from MusicManifest
  Media/SFX                 AAC clips from SoundManifest
  LaunchArtwork/            Authored launch PNG layers (outside curated art generation)

Packages/
  TrinketCore/              Domain primitives (effects, stats, enums, progression)
  TrinketContent/           Authored content by game domain + Generated/ catalogs (see package structure)
  BattleEngine/             Card combat rules, effect handlers, decks/hand (app-unlinked `BattleBalanceTools`)
  TrinketPersistence/       Save model, stores, migration, CloudKit sync
  TrinketDesignSystem/      App chrome, surfaces, typography, Keyword visuals (TrinketCore only)
  TrinketFeatureSupport/    Package hosting shared UI and contract/adapter products
    Sources/TrinketFeatureSupport/    Shared game UI, presentation models, artwork/frame support, reward ExperienceBar
    Sources/TrinketFeatureContracts/ Navigation/deep-link values and battle boundary contracts (SwiftUI-free)
    Sources/TrinketFeatureAdapters/  Save-backed map/detail adapters
  TrinketBattleFeature/     Battle facade, read lanes, presentation, outcome, and Battle UI
    Sources/TrinketBattleFeature/Resources/BossIdles/  Authored bundled boss MP4s
  TrinketAppState/          App/Play/Purchases orchestration and audio

Shared test fixtures (`CombatantFixtures`, `ItemFixtures`, `BattlePartyFixtures`)
live in `TrinketContent`'s `TrinketContentTestSupport` target so
`TrinketContentTests` can use them without a package cycle.

ContentManifest/            affixes.tsv, item_bases.tsv, stages.tsv, combatants.tsv, …
ArtManifest/                curated-assets.tsv, app-icon.tsv
MusicManifest/              music.tsv
SoundManifest/              sfx.tsv
AssetSources/               Selected raw masters, outside app target membership
Scripts/                    generate, build, test, CI commands; internal/ Python and lib/ shell helpers
```

Selected raw art, music, SFX, icon, and animation masters are tracked in `AssetSources/`;
[the media pipeline](../AgentContext/content-and-manifests.md#media-assets) owns
source selection and preparation.

## Module ownership

| Concern | Owner | Notes |
|---------|-------|-------|
| Effects, keywords, stats, progression | [TrinketCore](../../Packages/TrinketCore/README.md) | Domain primitives; no UI or app dependencies |
| Battle Gold flow and reward values | TrinketCore / TrinketContent | Gross gains/spending fields retain compatibility; current combat content is gain-only |
| Content values, catalogs and progression rules | [TrinketContent](../../Packages/TrinketContent/README.md) | Loot/rewards, encounters and scaling, roster/builds, equipment transformations, and Homestead rules; Persistence adapts saved inputs and commits results |
| Combat rules and card combat | [BattleEngine](../../Packages/BattleEngine/README.md) | Simulation owner |
| Player save, stores, and sync wiring | [TrinketPersistence](../../Packages/TrinketPersistence/README.md) | Canonical save graph and write policy |
| Shared UI chrome | [TrinketDesignSystem](../../Packages/TrinketDesignSystem/README.md) | Product colors, materials, typography, and reusable chrome |
| Shared feature support | [TrinketFeatureSupport](../../Packages/TrinketFeatureSupport/README.md) | Game-specific presentation support and contracts |
| Feature contracts | [TrinketFeatureContracts](../../Packages/TrinketFeatureSupport/README.md) | SwiftUI-free contract values; no save or view adapters |
| Battle presentation | [TrinketBattleFeature](../../Packages/TrinketBattleFeature/README.md) | Battle lifecycle, projection, feedback, spectacle, and UI |
| App and Play orchestration | [TrinketAppState](../../Packages/TrinketAppState/README.md) | Composition, shell navigation, mode owners, and audio |
| App entry and non-Battle screens | `Trinket` | SwiftUI roots and product screens |
| Processed bundle assets | `Trinket/Assets.xcassets`, `Trinket/Media/` | Generated app resources |
| Authored animation resources | `Trinket/LaunchArtwork/`, BattleFeature `Resources/BossIdles/` | [Bundling and update ownership](../AgentContext/content-and-manifests.md#authored-animation-resources); outside manifest generation |

Battle launch/DTO contract: [battle-runtime.md](../AgentContext/battle-runtime.md). Persistence graph: [TrinketPersistence README](../../Packages/TrinketPersistence/README.md). UIKit feedback island: [TrinketBattleFeature README](../../Packages/TrinketBattleFeature/README.md). SwiftUI standing rules: [swiftui-features.md](../AgentContext/swiftui-features.md) and [TrinketDesignSystem README](../../Packages/TrinketDesignSystem/README.md). Shared fixtures: [Testing.md](Testing.md#fixtures).

## Product tabs vs code

```text
Play → Collection → Homestead → Options
```

| UI label | `AppTab` | Feature owner |
|----------|----------|----------------|
| Play | `.play` | `Trinket/Features/Play` |
| Collection | `.collection` | `Trinket/Features/Collection` — Heroes, Companions, and Inventory |
| Homestead | `.homestead` | `Trinket/Features/Homestead` |
| Options | `.options` | `Trinket/Features/Options` |

## Generate

Single entry point: `./Scripts/generate.sh` (add `--assets` for art, music, and SFX). Operational steps, authored vs generated inputs, and consistency checks: [content-and-manifests.md](../AgentContext/content-and-manifests.md).

## Dependency rules

`project.yml` and each `Package.swift` enumerate the actual target
dependencies; `./Scripts/check-module-boundaries.sh` enforces the production
restrictions below, and reverse edges are forbidden. `TrinketFeatureSupport`,
`TrinketFeatureContracts`, and `TrinketFeatureAdapters` are products/targets
hosted by the single `Packages/TrinketFeatureSupport` package. The app target
composes `TrinketAppState`, `TrinketBattleFeature`, `TrinketFeatureSupport`,
and `TrinketFeatureAdapters`; lower-level layering is `BattleEngine` /
`TrinketFeatureSupport` / `TrinketPersistence` → `TrinketContent` → `TrinketCore`;
FeatureContracts also depends on BattleEngine for boundary values, with `TrinketDesignSystem` → `TrinketCore`.

`BattleEngine` and `TrinketPersistence` remain siblings and never import one another.
`TrinketFeatureSupport` is persistence- and battle-engine-free reusable presentation.
`TrinketFeatureContracts` owns SwiftUI-free route, lifecycle, preparation-handle,
progression-delegate, and presentation contracts. It references BattleEngine values
but contains no save-backed behavior or concrete lifecycle implementation.
`TrinketFeatureAdapters` owns save-backed map/detail adapters;
it uses Content combat builds and cannot import or depend on `BattleEngine` or `TrinketBattleFeature`. Neither support target may depend on
`TrinketBattleFeature` or `TrinketAppState`.
`TrinketBattleFeature` cannot depend on `TrinketAppState`. `TrinketAppState` depends on
`BattleEngine` values and FeatureContracts (`BattleRuntime`) in production, never the presentation feature.
`TrinketAppStateTests` may use concrete BattleFeature and shared presentation
support for integration tests; those test-only dependencies do not permit
production imports. No package may import the `Trinket`
app module. `./Scripts/check-module-boundaries.sh` enforces these rules in source imports
and package manifests.

The app target is the composition root; AppState never owns save-backed adapters.
Views take the narrowest owner. Launch/DTO details:
[battle-runtime.md](../AgentContext/battle-runtime.md).

## Cross-cutting ownership pointers

The canonical persistence graph, CloudKit enablement policy, and options split
live in [persistence context](../AgentContext/persistence.md) and
[Identity.md](../Product/Identity.md). Audio ownership is in
[audio context](../AgentContext/audio.md). Do not copy those mutable details into
the architecture map.

## Extension policy (hub containment)

Keep `BattleState` and `PlayerSaveStore` as thin facades. Keep `AppState` as composition/wiring.

| Hub | Put new code here | Not here |
|-----|-------------------|----------|
| `BattleState` | `EffectHandlers/`, `*Engine`, `DamagePipeline`, or `BattleState+*.swift` for shared mutation plumbing | Catalog-specific branches; app/feature call sites for engine mutations |
| `PlayerSaveStore` | Save value models and edit validation in `Models/`; reward, item, and Homestead rules in Content; domain commands and cross-slice writes in the matching store extension or applier; open/config in `PlayerSaveStoreConfiguration` | Feature-specific methods on the hub class; empty pass-through facades |
| `AppState` / `PlaySession` | Bootstrap/wiring; shell navigation via `play.battle`; mode construction in the `PlaySession` initializer; battle transitions/claims in `PlayBattleCoordinator`; pure launch/reward assembly helpers | Mode-specific prepare/start/complete bodies on `PlaySession`; Persistence write policy; a parallel `AppState.battle` handle |
| Combat triggers | Authored `CombatTraitTriggers` (Content + codegen); nested on `CombatModifierProfile.triggers` | Parallel flat fields on `CombatModifierProfile` |

`BattleState` public mutation API is card/turn/opening-hand commands and log lifecycle.
State, roster, and combatant fields are externally read-only. Handler and engine
mutation entry points are package-scoped; resolution owns action/card talent frames.
Persistence owns save commands and durable publication; AppState supplies inputs
and acts on committed results. Mutation, receipt, and replay rules live in the
[transaction contract](../AgentContext/persistence.md#transactions).
Battle completion and Retry read authoritative coordinator records; presentation
contracts receive a supplied reward plan and never define saved reward policy.

## Deferred architecture seams

Keep these boundaries until a concrete need justifies changing them:

| Boundary | Revisit when |
|---|---|
| Content catalogs and procedural systems in one package | A third independent consumer or a measured build or ownership problem requires a split. |
| FeatureSupport domains in one package | A domain gains an independent consumer or an ownership boundary the package cannot express cleanly. |
| Battle simulation, projection, feedback, and spectacle | A trace-backed performance or ownership problem shows an existing owner cannot remain cohesive. |

The forcing function differs by boundary; a third consumer is not a universal
requirement or automatic approval. Review proposed operations and their callers:
dependency checks alone cannot establish that behavior belongs on a hub. For
CloudKit distribution and release, use the [storage contract](../AgentContext/persistence-storage.md#cloudkit-preparation)
and [CloudKit guide](CloudKitPreShipChecklist.md).
