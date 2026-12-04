import TrinketCore

extension UniqueCatalog {
    static let meleeDefinitions: [UniqueItemDefinition] = [
        unique(
            id: "the_unclosing_wound", name: "The Unclosing Wound", base: "double_axe",
            keywords: [.bleed], supports: ["keen", "serrated", "leeching"],
            description: "Your Bleed continues after its normal duration, halving in potency each additional turn",
        ) { $0.bleedHalvesAfterExpiration = true },
        unique(
            id: "kingbreaker", name: "Kingbreaker", base: "maul",
            keywords: [.stun, .block], supports: ["keen", "concussive", "defenders"],
            description: "Your Stun damage ignores enemy Block and gains damage equal to that Block",
        ) { $0.stunDamageAddsEnemyBlock = true },
        unique(
            id: "everkeen", name: "Everkeen", base: "greatsword",
            keywords: [.physical], supports: ["keen", "serrated", "dazed"],
            description: "Your first Physical Critical Hit each turn strikes again",
        ) { $0.firstCriticalHitRepeatsPerTurn = true },
        unique(
            id: "red_harvest", name: "Red Harvest", base: "hatchet",
            keywords: [.physical, .bleed], supports: ["keen", "serrated", "leeching"],
            description: "Physical Critical Hits that remove Health detonate Bleed",
        ) { $0.redHarvestPhysicalCriticalDetonatesBleed = true },
        unique(
            id: "oathkeeper", name: "Oathkeeper", base: "longsword",
            keywords: [.physical, .holy], supports: ["keen", "consecrated", "serrated"],
            description: "Your Physical damage bonuses also strengthen Holy damage",
        ) { $0.physicalBonusesApplyToHoly = true },
        unique(
            id: "the_patient_edge", name: "The Patient Edge", base: "shortsword",
            keywords: [.block], supports: ["keen", "serrated", "envenomed"],
            description: "Blocking an attack makes your next manually played attack Critically Hit",
        ) { $0.blockPreparesCritical = true },
        unique(
            id: "vipers_courtesy", name: "Viper’s Courtesy", base: "dagger",
            keywords: [.poison, .bleed], supports: ["envenomed", "serrated", "leeching"],
            description: "After Dodging, your next manually played card hit that removes Health deals additional Poison and Bleed damage, each equal to half the Health lost",
        ) { $0.dodgeNextHitPoisonAndBleedPercent = 0.5 },
        unique(
            id: "the_lingering_bell", name: "The Lingering Bell", base: "mace",
            keywords: [.stun], supports: ["concussive", "consecrated", "dazed"],
            description: "Stunning an enemy preserves a quarter of the Stun buildup that triggered it",
        ) { $0.stunRetainedBuildupPercent = 0.25 },
    ]
}
