import Foundation
import TrinketCore

public extension CombatantTraitDefinition {
    var nameResource: LocalizedStringResource {
        ContentLabel(rawValue: "traits.\(id).name")?.resource ?? ContentCopy.resource(name)
    }
}

public extension TalentNode {
    var nameResource: LocalizedStringResource {
        ContentLabel(rawValue: "talents.\(id).name")?.resource ?? ContentCopy.resource(name)
    }
}
