# Product decisions

Stable product decisions that guide implementation. Keep entries concise and update a decision only when the product direction changes.

| ID | Decision | Implementation consequence |
|---|---|---|
| PD-001 | Battle is an execution surface, not a pre-battle configuration wizard. | Do not add a setup funnel before battle. |
| PD-002 | Hero and companion loadouts live in their collection detail/drill-in surfaces. | Keep configuration roster-owned and reachable from Collection. |
| PD-003 | Collection prioritizes overview plus drill-ins. | Keep top-level browsing scannable; put detailed changes behind navigation. |
| PD-004 | Equipment is configured from Collection and its resolved build affects combat. | Keep loadout editing roster-owned; bake equipment and affix effects into the battle launch rather than reading live inventory from Battle. |
| PD-005 | Locked UI keeps its structure visible and communicates unavailable gameplay actions. | Disable unavailable gameplay actions; inspection and purchase entry follow the surface's product contract, including [Monetization.md](Monetization.md). Do not remove the locked layout. |
| PD-006 | Native iOS behavior is the default. | Prefer first-party SwiftUI over custom compatibility layers. |
| PD-008 | Identity unlocks cross-device progress only. | iCloud private CloudKit is the sync mechanism; do not add an in-app account. |
| PD-009 | Play is always available without login or iCloud. | No login splash, SIWA, Google, Game Center, or “save progress?” prompts. PD-035 owns the one question about a lost iCloud save. |
| PD-010 | No iCloud on device means full local play. | Progress stays on device; never block on identity or sync errors. |
| PD-011 | Sign in with Apple, Google, and hosted accounts are out of scope. | Do not add account rows, OAuth, or a user directory. See [Identity.md](Identity.md). |
| PD-012 | Homestead build/upgrade is immediate. | No confirmation dialog; the offer sheet’s Build/Upgrade action buys the displayed affordable stage immediately. See [Homestead.md](Homestead.md). |
| PD-013 | Talent tree rows represent UI visual unlock progression only. | All talent nodes share an equivalent flat power budget; do not scale talent magnitude by row or tier. |
| PD-014 | Trinket is visual-first with explicit basic accessibility semantics. | Every SwiftUI image is labeled or hidden from accessibility, and stable `accessibilityIdentifier` values remain available to UI tests. Do not add bespoke accessibility modes or setting-specific layout branches. Bounded critical-control tests may exercise native large text, Reduce Motion, and accessibility audits; they do not establish complete VoiceOver gameplay. |
| PD-016 | Advancing through content must retain increasing difficulty when players change parties. | Campaign uses bounded downward adjustment, Spires use fixed floor levels, and Labyrinth uses rising depth minimums. Exact tuning requires balance verification. |
| PD-017 | Keep the existing roster catch-up XP mechanic. | Preserve role-specific catch-up against the highest hero or companion level when revising encounter scaling and adding leveling opportunities. |
| PD-018 | Character levels and level-driven enemy power have no designed upper cap or terminal plateau. | Replace the enemy power plateau after level 40 with continuing growth; retain numeric safety and mechanic-specific probability limits. Finite content still ends. |
| PD-019 | Campaign and Spires retain permanent completion without replays; Labyrinth continues through infinite floors. | Preserve saved completion and explored Labyrinth maps; no terminal Labyrinth depth is required. |
| PD-021 | Contracts provides unlimited renewable single-battle jobs for any party from the start of Play. | [Contracts.md](Contracts.md) owns offer, difficulty, reward, lifecycle, and presentation rules. |
| PD-022 | Trinket is free to start with one permanent Full Game purchase. | [Monetization.md](Monetization.md) owns the free boundaries, purchase offer, earned progression, and future-content promise. |
| PD-023 | Talents are a finite character kit; levels continue beyond talent completion. | Keep one talent point at even levels, stop talent prompts and affordances when no legal node remains, and preserve uncapped Health, Mana, and level-driven enemy progression. |
| PD-024 | Battle card input plays each valid card on release, even during earlier casts, while full cast animations overlap. | [Card play](CardPlay.md) owns the interaction contract, including visual-only finishing taps. |
| PD-025 | Saving is automatic and player-transparent. | Normal play saves locally and continues offline; cloud synchronization catches up automatically. Handle transient write and sync failures internally without save-error alerts. A saved game that cannot be opened is not transient: startup offers Retry or a clearly named temporary game. Preserve recoverable progress and pending actions; [persistence storage](../AgentContext/persistence-storage.md) owns durability and retry rules. |
| PD-026 | Trinket supports iOS 18 and later while adopting each new iOS release. | Prioritize current native behavior and useful new APIs; test prereleases, ship with a validated stable toolchain. [Platform support](../Platform/ApplePlatformReference.md#platform-support) owns adoption, minimum-version transitions, and verification. |
| PD-027 | Voyage offers finite, repeatable regional adventures with free retries and party changes. | Unlike the advancing-content modes in PD-016, Voyage uses current-party difficulty offsets. [Voyage.md](Voyage.md) owns routes, accessible offers, and completion bonuses. |
| PD-028 | Earned Gold fills available wallet space and only its excess becomes XP; noncombat item quality follows the highest encounter level won, capped at loot level 40. | Apply one settlement to previews and claims; a winning battle uses its own encounter level for that battle's item roll, with the same item-quality cap. |
| PD-029 | Contracts refresh is earned by victory and rare-tier odds modifiers are meaningful chances, not guarantees. | Start with no refresh, hold at most one, consume it on a full-board refresh, and double the named eligible item-tier weight. |
| PD-030 | An opened Mystery keeps its offered item and secondary reward. | Never reroll a shown offer on claim; convert Gold overflow at claim time and deduplicate a cross-device Unique without compensation. |
| PD-031 | Linked devices accept durable Homestead actions offline and reconcile earned progress automatically, including after a reset. | Merge within an account without conflict prompts; preserve distinct upgrades and choices, floor a double-spend shortfall at zero, and use conservative larger balances when the shared history is unknown or crosses a reset. Old progress may return after a reset. |
| PD-032 | Every supported player action produces a prompt, perceptible visual and/or audible response. | [Design principles](DesignPrinciples.md) owns truthful acknowledgment and outcomes, proportional feedback, and review criteria; existing visible responses count and feedback must preserve continuous input. |
| PD-033 | iPhone, Duo, and native iPad share stacked game arrangements and interactions across available sizes. | Keep tab icons, vertically stacked hub cards, and enemy-above-party battles. On iOS 27.1 and later support compact, expanded, and rotated windows using live geometry and bounded card sizing. Earlier systems retain upright portrait hosting. Do not add device-specific panels or behavior. [Platform support](../Platform/ApplePlatformReference.md#portrait-device-support) owns orientation/window configuration. |
| PD-034 | Accept level-60–80 pacing of roughly 10 rounds for regular enemies and 20–25 for bosses with gear-aligned offensive builds. | Retain the current enemy Health curve, including its late-game tail, and shared player/enemy ability values. Use the [late-game comparison builds](../AgentContext/battle-balance.md#late-game-pacing-and-comparison-builds); keep starter selections unchanged. Revisit for a new confirmed gameplay defect or a material content/progression change. |
| PD-035 | Progress never returns to iCloud without consent after the iCloud save is lost. | Pause sync, keep local progress, and ask once. Default to Keep on This Device, which leaves sync off until the player turns it on in Options. Say the save was deleted only when iCloud reports that. |

These are product constraints, not a backlog. Sibling product docs:
[README.md](README.md). For source ownership and tests, read the relevant `Docs/AgentContext/` card.

Keep current decisions only. Update changed direction in place and remove
superseded decisions. Preserve current IDs; never renumber them or reuse retired
IDs (PD-007, PD-015, PD-020). A temporary decision must name its review condition.
