import Testing
import TrinketCore
@testable import TrinketContent

struct KeywordCohesionTests {
    @Test func `mechanics name their keywords or attack scope`() throws {
        var missing: [String] = []
        for ability in AbilityCatalog.all where Keyword.referenced(in: ability.summary).isEmpty {
            missing.append("ability:\(ability.id)")
        }
        for (nodeID, talent) in CombatantTalentCatalog.signatureTalents
            where Keyword.referenced(in: talent.description).isEmpty
            && !talent.description.lowercased().contains("attack") {
            missing.append("talent:\(nodeID)")
        }
        for trait in GameContent.traits where Keyword.referenced(in: trait.description).isEmpty {
            // Ambush doubles any attack damage; its former Holy weakness is now a separate trait.
            if trait.id == "ambush" {
                #expect(trait.modifiers.isEmpty)
                #expect(trait.triggers == CombatTraitTriggers { $0.firstHitDoubleDamage = true })
            } else {
                missing.append("trait:\(trait.id)")
            }
        }
        for definition in GameContent.itemAffixDefinitions {
            for rarity in [Rarity.basic, .astral] {
                let power = definition.power(for: rarity)
                let label = "affix-\(rarity.rawValue):\(definition.id)"
                if definition.id == "packhunters_fletching" {
                    #expect(power.triggers.rangedPartnerAttackBonus > 0, "\(label)")
                    #expect(power.description.contains("Archery cards"), "\(label)")
                } else if Keyword.referenced(in: power.description).isEmpty,
                          !power.description.lowercased().contains("attack") {
                    missing.append(label)
                }
            }
        }
        for item in GameContent.uniqueItems {
            for affix in item.affixes where affix.id == item.id && Keyword.referenced(in: affix.description).isEmpty {
                missing.append("unique:\(item.id)")
            }
        }
        try #expect(missing.isEmpty, "Missing keywords: \(missing.sorted())")
    }
}
