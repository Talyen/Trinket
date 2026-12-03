---
type: execution-plan
status: active
created: 2026-12-02
updated: 2026-12-02
expires: 2026-12-16
---

# Alchemy equipment and artwork for Trinket

Bring over **11 equipment bases, 7 Trinkets and 15 named Uniques**, with all 39 distinct original portraits those selections use. The six recent ordinary affixes are already in Trinket. These are proposed selections and starting values. The approved catalog rule allows zero, one or several named Uniques on the same equipment base. A good base can ship on its own.

## What Alchemy shipped

Compared Trinket `382eb56bb` with Alchemy main `6464229c6`, including the December 2 combat and artwork fixes. The November 26 batch added six ordinary affixes. December 2 added 13 Trinkets, 16 Uniques with dedicated portraits on existing bases, and 12 bases with a further 12 Uniques that use their base's Astral portrait. The 28 signature affixes belong exclusively to those Uniques. The three supporting powers per Unique reuse existing affixes.

Use these pinned Alchemy sources for exact identities, support triples, magnitudes and master filenames. The base checkout's October snapshot predates this work.

- [Equipment bases](https://github.com/Talyen/Alchemy/blob/6464229c6/src/lib/gear/base-items.ts), [Trinket powers](https://github.com/Talyen/Alchemy/blob/6464229c6/src/lib/game-data/compendium/trinket-definitions.ts), [Unique definitions](https://github.com/Talyen/Alchemy/blob/6464229c6/src/lib/gear/unique-catalog.ts) and [affix rows](https://github.com/Talyen/Alchemy/blob/6464229c6/src/lib/gear/affix-rows.ts).
- [Resolved Unique interactions](https://github.com/Talyen/Alchemy/blob/6464229c6/Docs/UNIQUE_ITEMS.md), [equipment artwork mapping](https://github.com/Talyen/Alchemy/blob/6464229c6/scripts/assets/gear-assets.mjs) and [Trinket artwork mapping](https://github.com/Talyen/Alchemy/blob/6464229c6/scripts/assets/content-assets.mjs).

## Equipment bases

Keep the source names, convert IDs to Trinket's snake case, and author these affinities in the [item base manifest](../../ContentManifest/item_bases.tsv). Check the actual slot pool for each base at both rarities. Existing gear supplies a precedent for resolving a bow attack as Physical. For effects that specifically require a bow, use the wearer's equipped ranged primary and an ordinary Physical attack card. Carry that eligibility into battle setup and previews. Never infer it from a localized card name.

| Alchemy base | Trinket slot and proposed affinities | Named Unique in this port |
|---|---|---|
| Dueling Rapier | One-handed weapon · Physical, Dodge, Bleed | None. An enemy cannot Dodge the wearer's attack in Trinket. |
| Harvest Scythe | Two-handed weapon · Physical, Bleed, Leech | The Reaper’s Due |
| Thornbow | Two-handed ranged weapon · Physical, Thorns, Bleed. Register in the ranged base set so it accepts a Quiver. | Bramblewake |
| Star Astrolabe | Omit. Wish is its only affinity. Trinket's Wishing Well favors loot and has no battle-card Wish. | Omit The Fixed Star. |
| Venom Flask | Off-hand weapon · Poison, Bleed. The vial remains a repeatable gear base for Poison builds. | None |
| Thornwood Shield | Off-hand weapon · Thorns, Block. Check roll depth since several Thorns affixes belong to the armor slot. | None |
| Chainmail | Armor · Physical, Block, Health. Use the defensive body slot and its affixes. | None |
| Runeweave Robe | Armor · Mana, Freeze, Block | Frostscript |
| Pilgrim’s Mantle | Armor · Holy, Health, Cleanse, Block | The Pilgrim’s Vow |
| Ashen Coat | Armor · Burn, Block, Health. Its fire protection stands alone. | None |
| Coin Brooch | Accessory · Gold, Mana | Settled Accounts |
| Falconer’s Whistle | Accessory · Physical, Health. Beastbond and Kinbound give the falconry theme real companion rolls. | None |

## Trinkets

Give each selected Trinket a base and a single fixed matching-ID power, following [Trinket item construction](../../Packages/TrinketContent/Sources/TrinketContent/Equipment/GameContent+SampleInventory.swift). The wearer can be a Hero or a Companion. Use the normal owner, cap, hand, and healing rules.

| Bring over | Rule in Trinket |
|---|---|
| Dancer's Slipper | While the wearer has positive Mana, add 10 percentage points of Dodge before the normal cap. A wearer without a Mana pool gets no bonus. |
| Packhunter's Fletching | The wearer's ranged-primary Physical attack cards gain 1 damage while their partner lives. This preserves the bow-and-partner condition without adding Archery. |
| Quench Tongs | When the wearer successfully Freezes a Burning enemy, resolve one immediate Burn tick with normal decay and source credit. Settle Frostfire first. Only tick surviving Burn, and grant no natural-turn preparation credit. |
| Bloodglass Lancet | When the wearer actually pays Health for a card, apply 1 Bleed to the enemy through the explicit stack grant. Zero cost, prevented payment and incoming damage do nothing. |
| Barbed Fang | A Poison card hit by the wearer that attaches Poison to an already Bleeding target adds 1 extra stored potency. Venomtrail already boosts damage against Bleeding enemies. Keep the Fang's immediate damage unchanged and attach the extra potency once. |
| Guard's Pennant | If possible, include one card that grants Block in the wearer's scheduled opening draws. Move an existing physical copy only if the opening draw would miss. Preserve each party member's draw count, deck order of other cards, and shared hand limit. |
| Mender's Bobbin | Add 1 to the first qualifying direct card heal per resolution by the wearer. Share that one-point allowance across multi-effect or multi-target healing. Leech, periodic healing and triggered equipment heals keep their ordinary values. |

| Leave in Alchemy | Dependency |
|---|---|
| Rivet Punch | Card-granted Armor while holding Forge. Neither resource exists in Trinket combat. |
| Purifying Salts | Using an inventory Potion. Trinket's named Potion abilities are deck cards. |
| Oracle's Mirror | A choice offered by a combat Wish. |
| Camp Kettle | Brewing at a Campfire. |
| Handler's Glove | Summoning a Companion during battle to gain Armor. Trinket deploys the party together. |
| Crystal Cradle | A card granting a Mana Crystal. Ordinary restoration is frequent and serves a different purpose. |

## Named Uniques

Each row gives the Alchemy identity, a proposed Trinket signature and three **existing Trinket support IDs** for the first balance pass. Resolve supports at Astral maximum. Use the existing item-local pinned support mechanism when the slot differs. Where source keywords cross a base's affinities, declare the signature's actual keywords on the item and allow only the necessary item-specific exceptions. Check support keyword sets too. Globally widening an established base would change its ordinary rolls.

| New Unique on an existing base | Signature and timing | Proposed supports |
|---|---|---|
| Blood Channel · Double Axe | Add 25% of current enemy Bleed potency to each Physical attack hit, sampled before that hit. Use current potency, excluding projected future ticks. | keen, serrated, shredding |
| Cold Kiln · Staff | Against an already Burning enemy, half the Freeze attack damage absorbed by Block contributes to Freeze buildup. Include fully blocked attacks, honor control restrictions, and settle a successful Freeze once. | glacial, smoldering, shatter |
| Breachcall · Crossbow | While the partner lives, each point of the wearer's Physical card damage absorbed by enemy Block can remove two Block. Round an odd remainder against the attacker. Apply normal mitigation to overflow and combine with existing Block-break multipliers through the same resolver. | keen, shredding, beastbond |
| Shatterbell · Mace | On a Stun card hit, spend rounded half of the target's current Freeze buildup and add exactly that amount to the hit before Block. Read the meter, preserving active Frozen skips. | concussive, dazed, knockout |
| Stillwater Bastion · Kite Shield | At turn end, protect up to 2 Block per unspent wearer Mana and apply ordinary decay to the remainder. Take the strongest retention outcome with Deepwell. Retained Block can trigger Ironbriar, and retaining it grants no new Block. | sentinel, defenders, deepwell |
| Last Word · Quiver | A Physical card attack gains 50% damage when it is the wearer's only Physical attack card in the playable hand at commitment. Quiver equipment supplies the ranged restriction. Exclude the partner's cards and pending buffer. Snapshot the play for immediate repeats. | keen, shredding, bloodletting |
| Blood Hunger · Ruby Amulet | Use **Hungering Ruby** as its display name. Below half Health, attacks already guaranteed to Leech gain 25% damage. Check before damage and healing. The Panther's Blood Hunger talent can enable the item. | vampiric, bloodstone, biting |
| Borrowed Time · Sapphire Ring | When Freeze actually costs the enemy an action, give the living wearer 1 extra Mana at the next normal refill. Key the award to the skipped action. Stun, applying Freeze alone or a removed Freeze cannot earn it. | rime, aetherward, rimeglass |
| Venombriar · Emerald Amulet | Add 25% of the wearer's current Thorns potency to Poison card attacks. The ordinary Poison attachment uses resolved Health damage. Ticks and detonations receive no second bonus. | verdigris, spitebloom, beastbond |
| The Gilded Seal · Topaz Ring | Positive combat Gold earned by the wearer readies one Holy attack Critical Hit. Refresh one charge and spend it on a hit that deals Health damage. Gold from that hit can prepare the next one. Check existing guaranteed Crit and Golden Crucible ordering. | lucky, gilded, absolving |

| New Unique using the new base's Astral portrait | Signature and timing | Proposed supports |
|---|---|---|
| The Reaper’s Due · Harvest Scythe | The wearer's natural Bleed ticks Leech 25% of actual enemy Health lost. Apply the larger eligible base Leech once, then normal Leech scaling. Detonation uses its existing Leech settlement. | serrated, leeching, red_temper |
| Bramblewake · Thornbow | The wearer's Physical card attacks grant Thorns equal to half the damage enemy Block actually absorbs. Full absorption qualifies. Measuring absorbed damage prevents Breachcall-style Block destruction from inflating the grant. | keen, bloodletting, thornwrought |
| Frostscript · Runeweave Robe | On player turn end, deal Freeze damage equal to half the living wearer's unspent Mana before the enemy acts. Use normal Block, resistance, control and equipment-damage rules. Zero yields no hit. | rimed, arcane_ward, deepwell |
| The Pilgrim’s Vow · Pilgrim’s Mantle | At full Health, each Holy attack hit dealing enemy Health damage Cleanses one harmful effect from the wearer. Recheck Health per hit and use the existing Cleanse resolver. | vital, hallowguard, absolving |
| Paid in Full · Coin Brooch | Use **Settled Accounts** as its display name. A successful positive theft against a surviving enemy restores 1 wearer Mana through the normal cap. The Wildcard already has a different Paid in Full talent. | lucky, gilded, tolltaker |

Keep stable source-derived template IDs (`blood_hunger`, `paid_in_full`) even with the proposed display names. Keep the source filenames as well. Use Trinket rounding and combat attribution throughout. Run the highest-impact interactions first: Last Word with Breachcall (The Returning Flight occupies the same Quiver slot), Cold Kiln with Quench Tongs and Frostfire, Stillwater with Deepwell and Ironbriar, and the Seal with Gold-on-Crit effects.

| Omitted Unique and base | Reason |
|---|---|
| Flashwick · Wand; Hushweave · Leather Armor; The Second Dose · Venom Flask; Emberkeeper · Ashen Coat | Each signature counts or consumes genuine Consume cards. Ordinary play, discard and Mana empowerment would change its cadence and theme. |
| Book of Offerings · Spellbook; The Fixed Star · Star Astrolabe | Wish offers, Consume eligibility or temporary card upgrading from a Wish. |
| Briarjack · Leather Armor; Heartglass Plate · Plate Armor | Both scale from current Armor. Substituting Block would make the same spendable pool both the defense and the scaling input. Bristling already supports Block-based Thorns. |
| Kilnplate · Plate Armor; Blacksteel Mail · Chainmail | Depend on Forge plus Armor effectiveness or decay. |
| The Second Salute · Dueling Rapier | The enemy must Dodge a Bleed attack. Trinket enemies have zero Dodge. |
| Ironwood Gate · Thornwood Shield; Wingbeat · Falconer’s Whistle | Nature retaliation tied to Armor or a Companion action. Their ordinary bases retain the shield and companion themes. |

## Ordinary affixes

All six IDs, trigger magnitudes and rarity bounds already exist in the [Trinket affix manifest](../../ContentManifest/affixes.tsv). Keep their native slot, targeting, balance and serialization. None has a standalone source portrait. The December signatures above stay outside ordinary loot and inscription pools.

| Existing ID | Basic / Astral | Trinket behavior |
|---|---|---|
| blood_groove | 1 / 2–3 | Extra Bleed attack damage against an enemy without Bleed. |
| red_temper | 1–2 / 3–4 | Per-attack cap on Block from excess Leech. |
| bell_metal | 1–2 / 3–4 | Full Block prepares bonus buildup for the next Stun attack. |
| banked_ember | 1 / 2–3 | Preserve potency on the first Burn tick. |
| tolltaker | 1–2 / 3–5 | Theft prepares partial Block bypass. |
| deepwell | 60–64% / 65–70% | Full-Mana Block retention. Keep Trinket's accessory slot. |

## Artwork transfer

The source commits contain **53 distinct PNG masters**. Their headers resolve at 1152 × 1536 or 1024 × 1536. The equipment and Trinket tables above are the asset checklist. There are 39 corresponding selected files and 14 attached only to excluded content. Alchemy retains originals for every exclusion.

| Source under Alchemy’s `assets/sources/2d Assets/Game Sources/Items/` | Available → copy | Trinket registration |
|---|---:|---|
| `Equipment/<display name>/<display name> - Basic.png` and `- Astral.png` | 24 → 22 | Two item rows per included base, `<base_id>-basic` and `<base_id>-astral`. The five accepted Uniques on new bases share their Astral masters. |
| `Equipment/Unique/<original Unique name>.png` | 16 → 10 | One item row keyed by the named Unique's stable template ID for every row in the existing-base Unique table. The original Blood Hunger filename maps to Hungering Ruby. |
| `Trinkets/<original Trinket name>.png` | 13 → 7 | One item row per accepted Trinket, keyed by base ID. Quench Tongs has a source-specific fit correction. |
| Ordinary affixes and signature overlays | 0 → 0 | Existing shine and keyword presentation apply. |

Use a full-assets task checkout for implementation. Copy the selected original bytes into the matching `AssetSources/2d Assets/Game Sources/Items/` paths, preserving straight or curly apostrophes exactly as recorded in Git. Compare source and destination hashes and require one manifest mapping per copied master. Register stable asset names and focal points in the [curated manifest](../../ArtManifest/curated-assets.tsv). The [authored lookup template](../../Scripts/internal/media_templates/art-extensions.swift-template) already tries the template ID before the base Astral fallback. Reuse it, update its comment and the blanket Astral-art test, and verify dedicated art on locked, owned, equipped and corrupted instances.

Generate full and thumbnail HEICs through [the art pipeline](../../ArtManifest/README.md). Review each portrait at detail and tile sizes, with special attention to Quench Tongs' tips and handles on its narrow master. Its source fix used contain framing. Verify the silhouette on iOS before choosing focal adjustment or contained display. Check the artwork memory report, first-screen pins and incremental bundle cost with the complete set.

## Implementation order and acceptance

1. **Catalog and saves.** Apply the [approved base rule](../Product/UniqueItems.md) to the existing one-per-base assertion in [UniqueCatalogTests](../../Packages/TrinketContent/Tests/TrinketContentTests/Equipment/UniqueCatalogTests.swift). Require unique template IDs, valid base references, one exclusive signature and three resolved supports. Exercise one base with no Unique and two same-base Uniques owned together. The [duplicate policy](../../Packages/TrinketContent/Sources/TrinketContent/Equipment/InventoryDuplicatePolicy.swift) already keys collectibles by template. Verify equip, Collection, corruption, wishes, and save/reload retain both, reject a second copy of the same template, and preserve old saves and inactive defaults for new fields.
2. **Bases, artwork and acquisition.** Add the base rows and both rarity portraits together. Exercise seeded Basic/Astral generation and inscription for each, two-handed scaling and Quiver legality. Use native slot-based salvage. Check [forge eligibility](../../Packages/TrinketContent/Sources/TrinketContent/Homestead/BlacksmithForgePlan.swift) with zero, one and two eligible Uniques. Add thematic placements for every new collectible to the [Mystery pools](../Product/MysteryEvents.md), for example Frostscript at Enchanted Spring, The Reaper’s Due at Mountain Pass and Mender's Bobbin at Medicinal Herb Garden. Retain each choice's ordinary base, category weights, ownership filters and current progression gates. Verify each named item remains obtainable when its same-base sibling is owned.
3. **Trinkets, then Unique signatures.** Author matching Trinket base/affix rows, the named Unique definitions and their fixed supports. Extend authored trigger families only for missing behavior. Resolve effects in the existing damage, control, healing, deck, turn or Gold owner in BattleEngine. Reuse the [native damage and reaction rules](../AgentContext/battle-damage.md). Compare deterministic cases with the item equipped and removed, both party slots, manual and Auto Battle, prevention, repeats, full resources, and simultaneous effects. Keep forecasts and resolved values consistent.
4. **Balance and delivery.** Compare early and late fights against matched seeds with identical supports and the signature enabled or disabled. Inspect turn count, Health loss, control skips and collectible acquisition as well as wins. Keep source magnitudes provisional until they pass Trinket's [balance checks](../AgentContext/battle-balance.md). Verify all assets resolve in inventory, Collection, offers and detail, and run [localization](../Platform/Localization.md) for all player-facing names and effects with independent review. Regenerate from authored inputs, run the [verification gates](../Platform/Verification.md) and use the [task workflow](../../AGENTS.md#workspace-and-workflow). Retire the plan after implementation and fold the resulting behavior into its owners.
