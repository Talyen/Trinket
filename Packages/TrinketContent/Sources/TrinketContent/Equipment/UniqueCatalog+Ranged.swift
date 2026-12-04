import TrinketCore

extension UniqueCatalog {
    static let rangedDefinitions: [UniqueItemDefinition] = [
        unique(
            id: "huntsmasters_call", name: "Huntsmaster’s Call", base: "longbow",
            keywords: [.physical], supports: ["keen", "serrated", "envenomed"],
            description: "Your Physical Critical Hits that remove Health draw from your Companion's deck",
        ) { $0.huntsmasterPhysicalCriticalDrawsCompanion = true },
        unique(
            id: "wrenflight", name: "Wrenflight", base: "shortbow",
            keywords: [.physical], supports: ["keen", "infected", "contagion"],
            description: "Playing your second card each turn draws a card and grants 10% Dodge until your next turn",
        ) { $0.secondCardDrawAndDodgePercent = 0.1 },
        unique(
            id: "the_returning_gale", name: "The Returning Gale", base: "recurve_bow",
            keywords: [.dodge], supports: ["keen", "serrated", "lingering"],
            description: "Once per turn, Dodging returns your last attack card",
        ) { $0.thirdCardReturnsToHand = true },
        unique(
            id: "the_final_spark", name: "The Final Spark", base: "wand",
            keywords: [.burn, .freeze, .mana], supports: ["smoldering", "glacial", "channeled"],
            description: "Once per turn, spending your last Mana to empower a Burn or Freeze card repeats its damage",
        ) { $0.lastManaEmpowermentRepeatsDamage = true },
    ]
}
