# Spires

Each Spire has one damage keyword and 20 floors with fixed enemy levels and permanent completion.

Any Hero and Companion can enter every Spire, regardless of their ability keywords,
equipped cards, or talent affinities. Floor progression and Full Game access still
apply; free players can enter the first ten floors of every Spire under the
[access contract](Monetization.md#access).

Every floor receives one node modifier, with equal odds, from its Spire keyword's damage bonus, resistance, or guaranteed keyword equipment reward. Boss floors (10 and 20) choose only between the damage bonus and resistance because bosses already have a [guaranteed item reward](../../Packages/TrinketContent/README.md#random-item-rewards). The player's world seed, Spire ID, and floor number fix the result across previews, retries, and relaunches; no modifier data is added to the save. Only the current floor shows its modifier on the climb screen. Inspecting its enemy shows the same modifier used for enemy effects, battle details, and loot. A keyword equipment reward keeps the Spire's usual keyword loot bias and guarantees the matching keyword on the awarded item.
