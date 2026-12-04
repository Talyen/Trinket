import Foundation
import TrinketCore

enum MysteryEventPool {
    static let all = nonAltarEvents + [corruptionAltar]

    static func makeEvent(
        id: String,
        title: String,
        narrative: String,
        artID: String? = nil,
        choices: [(id: String, label: String, effects: [MysteryEffect])],
    ) -> MysteryEvent {
        MysteryEvent(
            id: id,
            title: title,
            narrative: narrative,
            artID: artID ?? "mystery-\(id)",
            choices: choices.map { MysteryChoice(id: $0.id, label: $0.label, effects: $0.effects) },
        )
    }

    static func lootChoice(
        _ id: String, _ label: String, base: String, bonus: MysteryEffect,
        trinkets: Set<String> = [], uniques: Set<String> = [], guaranteedAffixIDs: [String] = [],
    ) -> (id: String, label: String, effects: [MysteryEffect]) {
        let pool = MysteryItemPool(baseTypeID: base, trinketIDs: trinkets, uniqueIDs: uniques, guaranteedAffixIDs: guaranteedAffixIDs)
        return (id, label, [.gainItem(pool), bonus])
    }

    static let corruptionAltarID = "corruption-altar"

    /// Special-cased by nonAltarEvents and the pick gate below; defined here
    /// instead of the shared events file so the altar lives next to its ID.
    static let corruptionAltar = makeEvent(
        id: corruptionAltarID,
        title: "Corruption Altar",
        narrative: "A violet altar remakes gear forever, offering corruption or escape",
        artID: "destination-corruption-altar",
        choices: [
            ("corrupt-item", "Corrupt an Item", [.corruptItem]),
            ("leave", "Leave", [.leave]),
        ],
    )

    private static let eventsByID: [String: MysteryEvent] = Dictionary(
        uniqueKeysWithValues: all.lazy.map { ($0.id, $0) },
    )

    static func event(matching id: String) -> MysteryEvent? {
        eventsByID[id]
    }

    static func pickMysteryEvent(
        context: MysteryEventPickContext,
        using randomNumberGenerator: inout some RandomNumberGenerator,
    ) -> MysteryEvent {
        let canOfferAltar = context.allowsCorruptionAltar
            && context.hasEligibleCorruptTarget
            && context.corruptionAltarCooldownRemaining == 0
        let altarRoll = Int.random(
            in: 1 ... 100,
            using: &randomNumberGenerator,
        )
        if canOfferAltar,
           altarRoll <= MysteryEventPickContext.corruptionAltarReadyChancePercent {
            return corruptionAltar
        }
        guard let event = nonAltarEvents.randomElement(using: &randomNumberGenerator) else {
            preconditionFailure("MysteryEventPool must contain non-altar events")
        }
        return event
    }
}
