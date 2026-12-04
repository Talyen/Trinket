import TrinketCore

extension UniqueCatalog {
    static let expansionDefinitions: [UniqueItemDefinition] = [
        unique(
            id: "blood_channel", name: "Blood Channel", base: "double_axe",
            keywords: [.physical, .bleed], supports: ["keen", "serrated", "shredding"],
            description: "Physical attacks gain damage equal to 25% of enemy Bleed potency",
        ) { $0.physicalAttackBleedPotencyPercent = 0.25 },
        unique(
            id: "cold_kiln", name: "Cold Kiln", base: "staff",
            keywords: [.freeze, .burn], supports: ["glacial", "smoldering", "shatter"],
            description: "Against Burning enemies, half the Freeze attack damage absorbed by Block still builds Freeze",
        ) { $0.blockedFreezeAgainstBurningPercent = 0.5 },
        unique(
            id: "breachcall", name: "Breachcall", base: "crossbow",
            keywords: [.physical], supports: ["keen", "shredding", .pinned("beastbond")],
            description: "While your ally lives, your Physical card attacks remove twice as much enemy Block",
        ) { $0.partnerPhysicalBlockBreakMultiplier = 2 },
        unique(
            id: "shatterbell", name: "Shatterbell", base: "mace",
            keywords: [.stun, .freeze], supports: ["concussive", "dazed", .pinned("knockout")],
            description: "Stun card attacks convert half the enemy’s Freeze buildup into additional damage",
        ) { $0.stunConvertsFreezeBuildup = true },
        unique(
            id: "stillwater_bastion", name: "Stillwater Bastion", base: "kite_shield",
            keywords: [.block, .mana], supports: ["sentinel", "defenders", .pinned("deepwell")],
            description: "Each unspent Mana protects 2 Block from turn-end decay",
        ) { $0.protectedBlockPerMana = 2 },
        unique(
            id: "last_word", name: "Last Word", base: "quiver",
            keywords: [.physical], supports: ["keen", "shredding", "bloodletting"],
            description: "Your only Physical attack card in hand deals 50% more Physical damage",
        ) { $0.solePhysicalCardBonusPercent = 0.5 },
        unique(
            id: "blood_hunger", name: "Hungering Ruby", base: "ruby_amulet",
            keywords: [.health, .leech], supports: ["vampiric", "bloodstone", "biting"],
            description: "Below half Health, your attacks with guaranteed Leech deal 25% more damage",
        ) { $0.leechAttackBonusBelowHalf = 0.25 },
        unique(
            id: "borrowed_time", name: "Borrowed Time", base: "sapphire_ring",
            keywords: [.freeze, .mana], supports: ["rime", "aetherward", "rimeglass"],
            description: "When Freeze makes the enemy skip an action, restore 1 extra Mana at your next refill",
        ) { $0.manaOnFrozenSkip = 1 },
        unique(
            id: "venombriar", name: "Venombriar", base: "emerald_amulet",
            keywords: [.poison, .thorns], supports: ["verdigris", "spitebloom", "beastbond"],
            description: "Your Poison card attacks gain damage equal to 25% of your Thorns",
        ) { $0.poisonAttackThornsPercent = 0.25 },
        unique(
            id: "the_gilded_seal", name: "The Gilded Seal", base: "topaz_ring",
            keywords: [.gold, .holy], supports: ["lucky", "gilded", "absolving"],
            description: "Gaining Gold in combat prepares your next damaging Holy card attack to Critically Hit",
        ) { $0.goldPreparesHolyCritical = true },
        unique(
            id: "the_reapers_due", name: "The Reaper’s Due", base: "harvest_scythe",
            keywords: [.bleed, .leech], supports: ["serrated", "leeching", "red_temper"],
            description: "Your natural Bleed ticks Leech 25% of enemy Health lost",
        ) { $0.naturalBleedLeechPercent = 0.25 },
        unique(
            id: "bramblewake", name: "Bramblewake", base: "thornbow",
            keywords: [.physical, .thorns], supports: ["keen", "bloodletting", .pinned("thornwrought")],
            description: "Gain Thorns equal to half the damage enemy Block absorbs from your Physical card attacks",
        ) { $0.blockedPhysicalGrantsThornsPercent = 0.5 },
        unique(
            id: "frostscript", name: "Frostscript", base: "runeweave_robe",
            keywords: [.mana, .freeze], supports: ["rimed", "arcane_ward", .pinned("deepwell")],
            description: "At the end of your turn, deal Freeze damage equal to half your unspent Mana",
        ) { $0.endTurnManaFreezePercent = 0.5 },
        unique(
            id: "the_pilgrims_vow", name: "The Pilgrim’s Vow", base: "pilgrims_mantle",
            keywords: [.holy, .health, .cleanse], supports: ["vital", "hallowguard", .pinned("absolving")],
            description: "At full Health, a damaging Holy attack Cleanses one harmful effect from you",
        ) { $0.fullHealthHolyHitCleanse = true },
        unique(
            id: "paid_in_full", name: "Settled Accounts", base: "coin_brooch",
            keywords: [.gold, .mana], supports: ["lucky", "gilded", .pinned("tolltaker")],
            description: "Stealing Gold from a surviving enemy restores 1 Mana",
        ) { $0.manaOnPositiveTheft = 1 },
    ]
}
