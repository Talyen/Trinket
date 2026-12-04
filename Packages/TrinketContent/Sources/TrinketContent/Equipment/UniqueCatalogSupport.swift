import TrinketCore

extension UniqueCatalog {
    enum Support: ExpressibleByStringLiteral {
        case catalog(String)
        case pinned(String)

        init(stringLiteral value: String) {
            self = .catalog(value)
        }
    }

    static func unique(
        id: String,
        name: String,
        base: String,
        signatureID: String? = nil,
        keywords: Set<Keyword>,
        supports: [Support],
        description: String,
        triggers: (inout CombatTraitTriggers.Fields) -> Void,
    ) -> UniqueItemDefinition {
        guard let baseType = GameContent.itemBaseType(matching: base) else {
            preconditionFailure("Missing Unique item base: \(base)")
        }
        let power = ItemAffixPower(description: description, modifiers: [], triggers: CombatTraitTriggers(triggers))
        let signature = ItemAffixDefinition(
            id: signatureID ?? id,
            title: name,
            slot: baseType.slot,
            keywords: keywords,
            weight: 0,
            basic: power,
            astral: power,
        )
        let supporting: [UniqueAffixSource] = supports.map { support in
            switch support {
            case let .catalog(id): return .catalog(id: id)
            case let .pinned(supportID):
                guard let definition = GameContent.itemAffixDefinition(matching: supportID) else {
                    preconditionFailure("Missing Unique supporting affix: \(supportID)")
                }
                return .bespoke(ItemAffixDefinition(
                    id: supportID == "manabound" ? "manabound_pinned" : "\(id)_\(supportID)_pinned",
                    title: definition.title,
                    slot: baseType.slot,
                    keywords: supportID == "manabound" ? [.mana] : definition.keywords,
                    weight: 0,
                    basic: definition.astral,
                    astral: definition.astral,
                ))
            }
        }
        return UniqueItemDefinition(
            id: id,
            displayName: name,
            baseTypeID: base,
            affixes: [.bespoke(signature)] + supporting,
        )
    }
}
