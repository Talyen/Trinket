# Homestead UX

Player-facing Homestead layout. [PD-012](Decisions.md) owns immediate purchases
without confirmation. Existing row geometry, symbols, and tints live in
[HomesteadEffectViews.swift](../../Trinket/Features/Homestead/HomesteadEffectViews.swift);
Forge detents live in [BlacksmithForgeView.swift](../../Trinket/Features/Homestead/BlacksmithForgeView.swift).
Those shared implementations retain the presentation tuning.

Native bar interaction follows [content beside native bars](../Platform/ApplePlatformReference.md#content-beside-native-bars).
Building scenery fills behind chrome; identity and controls stay in the usable
area. The lower controls/benefits scroll together when constrained. Forge preview
reserves a bottom dock for costs and Forge/Done while its artwork scrolls above.

## Browsing and benefits

The overview keeps its full-bleed landscape hero, centered eight-resource wallet,
and artwork category cards: Farming, Crafting, Alchemy, Training, Arcana.
The wallet keeps its compact artwork beside each name and amount in two rows of
four. Growing balances shrink to fit without changing the column count. Category
cards fill the content width at their artwork's native aspect ratio and stay
vertically stacked.
Cards show tier-sum constructed progress and push stable two-column portrait
building galleries. Buildings have centered names beneath their portraits, without
visible upgrade segments in the galleries. Gallery cards retain accessibility
upgrade values. Buildings retain thin borders without an
affordability glow. Every building is inspectable and has no prerequisite
buildings: materials alone determine whether its next tier can be purchased.
Tier-zero artwork uses 35% saturation in galleries and details; built buildings
use full color. A successful first build restores color smoothly after its offer
sheet dismisses. Existing built saves do not depend on other buildings. Galleries expose balances through Resources, without a
persistent wallet or repeated category hero. Returning from an upgrade refreshes
gallery artwork coloring without replaying the detail celebration.

Building details use full-screen portrait artwork, the building name, and native
gold Back/Resources toolbar controls matching the gallery. A separate Build/Upgrade
section pairs each building's catalog icon with the action and tier segments.
A small gold dot beside Build or Upgrade marks an affordable next tier on the detail screen only.
Completed buildings retain a noninteractive full tier bar.
Building details and their nested activities hide the tab bar. Resources opens a compact expandable
wallet sheet with a Close control.

The bottom panel contains only current bonuses and production. It shares native
`thinMaterial` with Craft, Build, and Upgrade containers, including completed tier
progress. Use the shared subtle border, rounded geometry, and full-width benefit
rows: top-aligned icon, leading title, and wrapping body description with primary
contrast. Names stay stable across tiers. Details and offers share this layout;
offers retain their solid sheet background. Each effect or output gets its own
block, bold values, keyword formatting, and explicit production resources
(for example, “Produce 1 Food per Day”). Scroll rather than truncate. Completed
buildings keep benefits and omit the build/upgrade action.
Unbuilt bonuses and production use 35% saturation in details and first-build offers,
matching the muted artwork while retaining text contrast. Built benefits use full
color, restored alongside the artwork after the first-build offer dismisses.

Benefits reuse semantic keyword symbols and colors; production reuses the
illustrated resources from wallets, collection, and costs. Material names use
their resource colors while quantities and per-Day text retain primary contrast.
Progress uses the catalog's actual tier count. No persistent completion banner,
checkmark, or Tier N label appears.

## Next-stage offers

Build/Upgrade opens the next-stage offer. Both headers use only the building name.
First builds show the resulting bonuses and production. Upgrade offers show
**Upgrade cost**, resource icons and costs, and the Upgrade button.
They omit benefits and current → resulting comparisons. Authored stage names are
not shown. Current benefits remain on the building detail screen.

Build cost/Upgrade cost shows large material artwork, names, and required amounts:
white when affordable, destructive red when insufficient. Do not show owned
balances; accessibility marks insufficient costs without announcing balances.
The offer fits its measured content, expands and scrolls when needed, and dismisses
by swiping down. It has no Close button, empty navigation bar, summary disclosure,
info sheet, or future-tier browser.

## Purchases and feedback

Purchases validate the displayed tier and save immediately. Transient save/cloud
failures retain the action for silent retry under the
[storage contract](../AgentContext/persistence-storage.md); domain rejections retain
their existing feedback. Success closes the offer, then fills the newly earned
segment left-to-right with a spring, followed by numeric transitions and brief gold
emphasis on changed bonuses and increased production. Labels and material artwork
stay still. Hold the previous presentation values until dismissal; animation never
commits progress. Backgrounding or navigation suppresses pending celebration.

## Material collection

Available materials appear above Collect as centered, non-overlapping icons in
wallet order: one row when it fits, otherwise rows of at most four. A staggered
bounce with a rest between passes draws attention without moving surrounding
layout. It runs only while the overview and preview are visible, the app is active,
and collection is available; it has no sound or haptics.

Collect saves first, captures the moving artwork's visible anchors, then gathers
and deposits it into the matching wallet artwork in staggered wallet order.
Displayed totals and their small bumps update on arrival; destination artwork
stays still. The first landing gives one success haptic when enabled. Retain the
collection row's height through transfer, then settle it away after the last landing.

Presentation never grants rewards. Leaving Homestead, backgrounding, or changing
flight geometry cancels the effect and reveals saved balances. Missing or offscreen
endpoints skip travel. Transient save/cloud failures retry silently without success
feedback until committed; other domain outcomes retain their existing feedback.

## Artwork

Portrait and landscape sources coexist in repository `AssetSources/` building subject folders.
[ArtManifest](../../ArtManifest/README.md) owns portrait and gallery-thumbnail
exports. Gallery thumbnails join launch-priority artwork. Full portraits remain
outside broad launch warmup and are pinned by imminent category/detail owners.
Preserve existing pins and memory limits.

## Bonus and production rules

Each building has four tiers. Every numeric bonus and each material output
increases at every tier; tier values replace lower tiers. Crystal Garden grants
percentage Critical damage and produces both Gems and Stone. Library, Agility
Training and Moonlit Sanctum have no production. All material types have a producer.

Descriptions use the same player-directed voice as affixes: Increase, Take,
Restore, Gain, Find, and Produce. Passive bonuses may name their subject instead,
as in “Companion Dodge chance +2%”. They have no trailing periods. Hero and Companion
scopes remain explicit where they differ. Keep descriptions compact at ordinary
phone size and allow natural wrapping on smaller screens or at larger text sizes.
Production remains an absolute quantity per Day
and uses the existing clock; collecting multiple resources preserves each resource's
fractional production independently. Multiple outputs remain individual rows.
After a clock rollback, the next collection wakeup waits for the saved production
cursor plus the remaining time to a whole unit.

[homestead_nodes.tsv](../../ContentManifest/homestead_nodes.tsv) owns tier values,
production and upgrade costs. Homestead bonuses replace lower tiers; Companion
Dodge adds percentage points rather than multiplying the existing chance.
Damage-type, Companion, and ranged
bonuses add before rounding; the Critical bonus multiplies the existing Critical
result separately. Ranged bonuses retain the equipped Bow/Crossbow Physical-damage
scope. Burn/Poison's stored potency is not scaled again on later ticks. General
restoration and Leech-specific bonuses each apply once to Leech healing; the
Leech percentage includes flat equipment and conditional Leech healing bonuses. Resolved
Block transfers do not repeat gain bonuses. No percentage grants a minimum +1.

Library adds its authored Experience percentage to other XP bonuses before
recipient caps. Wishing Well increases positive earned Gold; Moonlit Sanctum
increases existing Gem rewards. Neither changes
production, purchase refunds, or initial balances; the Gem bonus cannot create Gems
in rewards without Gems. Unpaid Gold/Gem hundredths persist separately from production,
so repeated small rewards eventually pay their full percentage. Pure previews do not
consume those fractions; settlement captures them and claim advances them atomically.
Mystery offers pin their reward basis and refresh fractional payouts without rerolling
the item. Older pinned offers remain claimable. Reward previews and settlement share
these adjustments, including overridden battle loot. Existing tiers, save identifiers,
and flat equipment modifier cases remain readable.

Upgrade costs are fixed authored values. Their material proportions account for
production support and total upgrade demand; prices do not depend on which
buildings the player owns.

## Workshop crafting

Blacksmith, Archery Range, and Outfitter share this crafting contract. Each built
workshop exposes **Craft** above Upgrade and its static benefits panel; Blacksmith
uses the anvil icon. Action rows and static benefits share the same
thin material. Action text uses the same row-title typography as
benefit headers. Craft opens a native sheet at
medium height over the workshop, keeping the building's identity visible.
Its opaque semantic surface separates Inventory-sized, two-column recipe artwork
from the building artwork. The sheet can be expanded by dragging and dismissed by swiping down. It has no
Resources or Close toolbar buttons; balances remain accessible on the node screen.

[EquipmentRecipe](../../Packages/TrinketContent/Sources/TrinketContent/Homestead/BlacksmithRecipe.swift)
owns recipe order, workshop membership, costs, research links, and the workshop-only
Astral tier-weight bonus. Standard recipes unlock at the workshop's first tier
without Library. Focused recipes require their Library Research project.
Building upgrades do not change recipes or prices. Tune costs against resource
income, production, other workshops, and salvage; they establish no time-to-earn
promise. Prices preserve a net material sink when ordinary forged gear is
salvaged; no individual craft returns all its input materials. Quiver's
Hide/Wood → Iron/Wood conversion needs cycle analysis rather than a loss of every
individual resource.

| Recipe | Outcomes |
|---|---|
| Standard | Normal Basic/Astral rolls or the selected base's authored, unowned Unique; no Trinkets. Unavailable categories are removed before weights normalize. |
| Focused | Basic/Astral only; one guaranteed named-keyword affix occupies an ordinary slot, with normal remaining rolls. The item retains its base name. |

Crafting uses the non-boss generator with the [shared noncombat item-quality policy](../../Packages/TrinketContent/README.md#random-item-rewards).
The later-tier Astral weight bonus appears with building benefits and is
independent of global drop bonuses.
Crafting consumes materials, never another item, and does not automatically equip
its result. Existing artwork supplies recipes and results.

The recipe grid starts at the working height and can expand to large.
Standard and focused recipes push inside the same sheet at its current height.
Back keeps that height. Direct focused links start expanded. Research and
enemy detail expand the sheet. The preview keeps artwork
and name at the top with material cost and action docked below.
The prepared thumbnail appears while the full artwork finishes preparing.
Artwork readiness does not delay the Forge button.
Forge scroll views use the native soft top scroll-edge effect. Recipe selection
never zooms an artwork into a different layout. Standard previews have no
predicted rarity, powers, or explanatory copy; focused previews state the guaranteed
keyword and that the result is Basic or Astral.

After commitment and artwork preparation, the card compresses for 150 ms
and springs back over 200 ms with a rarity-colored glow. Astral and Unique
items have a stronger glow. The actual artwork, forge sound and one success
haptic arrive together at the turn of the spring. Reduce Motion skips the
keyframes and their delays.
A native source-linked zoom opens Item detail in its own large sheet with
**Added to Inventory** below the name. The crafting sheet retains its height.
Back and swipe-down return directly to the recipe grid. Interrupted preparation
or reveal retains the saved item without a late presentation or repeated feedback.
The completed card can open the item manually or return via Done.

Persistence resolves the recipe, workshop tier, research unlock and current balances
before spending. Spending and inventory insertion commit atomically before success
is presented. Retries revalidate eligibility and retain the same rolled candidate.
Leaving the flow never loses an accepted item, and reveal animation never grants one. Native
navigation, Inventory's item detail presentation, prepared artwork, and existing
motion/haptic preferences govern presentation.

## Library and Archery Range activities

Library adds Bestiary and Research in one quiet activity group above Upgrade and
its separate XP benefit. The rows show Build Library until tier one. Archery Range
retains its ranged-damage benefit, Wood production, and building costs.
[Library](Library.md) owns discovery, project objectives, recipe unlocks and native
navigation. Trinkets and Uniques remain in Collection; Library has no duplicate
item archive.

## Crucible, Runesmith, and Wishing Well

Built Crucible exposes **Transmute** above Upgrade. Its native sheet exchanges any
of the eight resources at 1:1, with exactly 1 or 10 per transaction. Gold uses the
roster wallet. Source/destination cannot match. Choices persist during the building
visit; defaults are Wood → Stone and 1. Show Spend/Receive together, insufficient
cost styling before action, and the committed quantity received afterward.
No earned-resource multiplier, tier restriction, cooldown or fee applies.
Reject destination capacity overflow without spending; debit and credit commit together.
Pending Gold production reserves wallet capacity for conversions, as it does for earned Gold.
Settle production against the pre-conversion wallet so spending Gold cannot reopen
past production that was blocked by the Gold cap.

Built Runesmith exposes **Inscribe**. Choose an owned Basic/Astral item, including
corrupted/equipped gear, then an affix position and an eligible replacement type.
Exclude affix IDs already in other positions; choosing the same type rerolls it.
Show the current effect, minimum/maximum possible effective effects, cost, and
**Values are rolled when you inscribe**.
[ItemInscriptionPlan](../../Packages/TrinketContent/Sources/TrinketContent/Equipment/ItemInscription.swift)
owns rarity-specific costs. Inscribe immediately replaces the effect even if worse or equal.
There is no keep-old step. Use normal rarity magnitude rolls, intrinsically fixed
effects and base multipliers once. Other powers, item identity and equipment stay
unchanged. First commitment permanently pins the only inscribable position, marked
**Inscribed** in item details. Corruption retains that position through additions,
replacements, bumps and rarity upgrades. Reinscribing removes only the replaced
affix's corruption marker; the item remains corrupted. Uniques/Trinkets are ineligible.
Retries retain the rolled candidate and reject changed source items without spending.

Built Wishing Well exposes **Make a Wish**, or **Change Wish** with a selection.
Choose an unowned Unique/Trinket from native category browsing with read-only item
inspection. Selecting or replacing a wish is free, and the current target has a
selection border in the grid. Players cannot clear a wish manually. The item's **Wish** action sets
it as the target. There is no progress, timer, expiry or claim action.
Battle loot rolls its category normally. An eligible wish receives exactly half
of its category's choices; the other half excludes it. A Unique wish cannot change
a Trinket roll. If no other eligible candidate remains, the wished item is guaranteed
within that category. Keep all source eligibility restrictions. Shop, Mystery,
crafting and fixed rewards are excluded. Capture item loot with the prepared battle;
changing the wish never rerolls registered or active rewards. Successful ownership
from any source clears the wish; unknown/already-owned wish IDs sanitize to none.

## Outfitter crafting

Outfitter retains the `woolTailoring` saved identity and existing artwork, passive
bonuses, production and prices. Its Leather Armor recipes use the
[shared workshop contract](#workshop-crafting); [Library](Library.md) owns their
research unlocks.
