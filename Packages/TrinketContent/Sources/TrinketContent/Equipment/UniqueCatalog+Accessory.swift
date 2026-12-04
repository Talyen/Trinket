import TrinketCore

extension UniqueCatalog {
    static let accessoryDefinitions: [UniqueItemDefinition] = [
        unique(
            id: "bloodember_pendant", name: "Bloodember Pendant", base: "ruby_amulet",
            keywords: [.burn, .bleed], supports: [.pinned("smoldering"), .pinned("serrated"), "vampiric"],
            description: "Burn and Bleed share their damage bonuses",
        ) { $0.burnAndBleedShareDamageBonuses = true },
        unique(
            id: "winters_credit", name: "Winter’s Credit", base: "sapphire_ring",
            keywords: [.freeze, .block, .mana], supports: ["rime", "aetherward", .pinned("manabound")],
            description: "When empowering a Freeze card, spend 3 Block per missing Mana",
        ) { $0.freezeEmpowermentBlockPerMana = 3 },
        unique(
            id: "serpents_eye", name: "Serpent’s Eye", base: "emerald_ring",
            keywords: [.poison], supports: [.pinned("envenomed"), .pinned("contagion"), "hale"],
            description: "Your attacks against Poisoned enemies ignore Block",
        ) { $0.attacksIgnoreBlockWhileTargetPoisoned = true },
        unique(
            id: "wildhearts_favor", name: "Wildheart’s Favor", base: "emerald_amulet",
            keywords: [.poison], supports: [.pinned("envenomed"), "hale", "beastbond"],
            description: "Dodging draws a Poison card and guarantees your next Poison card’s damage Critically Hits",
        ) { $0.dodgeDrawPoisonAndReadyCritical = true },
        unique(
            id: "the_golden_crucible", name: "The Golden Crucible", base: "topaz_amulet",
            keywords: [.gold, .holy], supports: ["lucky", "gilded", "absolving"],
            description: "Gold gained in combat adds equal damage to your next Holy hit from a manually played card",
        ) { $0.goldGainedNextHolyDamage = true },
    ]
}
