import TrinketCore

extension UniqueCatalog {
    static let offhandDefinitions: [UniqueItemDefinition] = [
        unique(
            id: "laughing_guard", name: "Laughing Guard", base: "leather_buckler",
            keywords: [.block, .dodge], supports: [.pinned("elusive"), .pinned("untouchable"), "defenders"],
            description: "Keep Block between turns\nDodging spends half your Block to deal that much Physical damage",
        ) {
            $0.retainAllBlockBetweenTurns = true
            $0.dodgeSpendsHalfBlockAsPhysical = true
        },
        unique(
            id: "the_knights_answer", name: "The Knight’s Answer", base: "kite_shield",
            keywords: [.block], supports: ["concussive", "dazed", "defenders"],
            description: "The first time each turn your Block absorbs attack damage, immediately use your Basic ability",
        ) { $0.blockedAttackBasicOncePerTurn = true },
        unique(
            id: "the_returning_flight", name: "The Returning Flight", base: "quiver",
            keywords: [.physical], supports: ["keen", "envenomed", "infected"],
            description: "Your first Physical card each turn returns to your hand",
        ) { $0.recoverLastAttackCardEachTurn = true },
        unique(
            id: "threefold_grace", name: "Threefold Grace", base: "spellbook",
            keywords: [.burn, .freeze, .holy], supports: ["smoldering", "glacial", "consecrated"],
            description: "Burn, Freeze, or Holy damage has a 10% chance to restore 1 Mana to the wearer",
        ) { $0.threefoldElementalDamageManaChancePercent = 0.10 },
    ]
}
