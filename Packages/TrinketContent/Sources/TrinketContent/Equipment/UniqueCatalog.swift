import Foundation
import TrinketCore

enum UniqueCatalog {
    static let definitions: [UniqueItemDefinition] = [
        unique(
            id: "wardbreaker", name: "Wardbreaker", base: "flail",
            keywords: [.stun, .holy], supports: ["dazed", "concussive", "sentinel"],
            description: "Purge all buffs when you Stun an enemy\nDeal 2 Holy damage per buff removed",
        ) { $0.stunPurgeDealHolyPerEffect = 2 },
        unique(
            id: "dance_of_blades", name: "Dance of Blades", base: "leather_armor",
            keywords: [.dodge], supports: ["riposte", "untouchable", "sidestep"],
            description: "When you Dodge, immediately draw and play a card\nIf it's a Critical Hit, repeat this effect",
        ) { $0.onDodgeDrawAndPlayCardChainOnCrit = true },
        bloodfireSignet,
        rimeheartLocket,
        unique(
            id: "blackfletch", name: "Blackfletch", base: "crossbow",
            keywords: [.physical, .bleed, .poison], supports: ["infected", "lingering", "contagion"],
            description: "Critical Hits detonate and consume all remaining Bleed and Poison damage",
        ) { $0.criticalDetonateBleedAndPoison = true },
        unique(
            id: "twin_casting", name: "Twin Casting", base: "staff",
            keywords: [.burn, .freeze, .mana], supports: ["smoldering", "glacial", "channeled"],
            description: "After you spend Mana to empower a Burn card, draw a Freeze card, and vice versa",
        ) { $0.empoweredElementDrawOpposite = true },
        saintfallPlate,
        unique(
            id: "golden_verdict", name: "Golden Verdict", base: "topaz_ring",
            keywords: [.holy, .gold, .stun], supports: ["stunning", "lucky", "absolving"],
            description: "Holy damage causes Stun build-up and steals 1 Gold when it Stuns an enemy",
        ) {
            $0.holyStunBuildupPercent = 1
            $0.holyTriggeredStunGoldFlat = 1
        },
    ] + meleeDefinitions + rangedDefinitions + offhandDefinitions + accessoryDefinitions + expansionDefinitions

    private static let bloodfireSignet = unique(
        id: "bloodfire_signet", name: "Bloodfire Signet", base: "ruby_ring",
        signatureID: "bloodfire",
        keywords: [.burn, .bleed], supports: ["biting", "vampiric", "bloodstone"],
        description: "Dealing Burn damage has a 20% chance to deal 1 Bleed damage, and vice versa\nBurn and Bleed damage gain Leech",
    ) {
        $0.burnProcsBleedChancePercent = 0.20
        $0.bleedProcsBurnChancePercent = 0.20
        $0.burnDamageLeech = true
        $0.bleedDamageLeech = true
    }

    private static let rimeheartLocket = unique(
        id: "rimeheart_locket", name: "Rimeheart Locket", base: "sapphire_amulet",
        signatureID: "rimeheart",
        keywords: [.freeze, .block, .mana], supports: ["rime", "aetherward", .pinned("manabound")],
        description: "Dealing Freeze damage grants that amount of Block\nGain Mana equal to your Block when you Freeze an enemy",
    ) {
        $0.freezeDamageGrantsBlock = true
        $0.onFreezeEnemyGainManaEqualBlock = true
    }

    private static let saintfallPlate = unique(
        id: "saintfall_plate", name: "Saintfall Plate", base: "plate_armor",
        signatureID: "saintfall",
        keywords: [.block, .health, .holy, .stun], supports: ["bulwark", "sanctum", "vital"],
        description: "The first time each round your Block is broken, deal 6 Holy and 6 Stun damage to the attacker, then restore 6 Health",
    ) { $0.blockBrokenSaintfallPower = 6 }
}
