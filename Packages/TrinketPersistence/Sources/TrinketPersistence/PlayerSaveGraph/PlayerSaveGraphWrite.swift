import Foundation
import TrinketContent

/// Prepares every fallible payload before any SwiftData mutation. Applying or
/// compensating a prepared write performs no serialization.
struct PlayerSaveGraphWrite {
    enum LabyrinthPayload {
        case preserve
        case replace(Data?)
    }

    let save: PlayerSave
    let slices: PlayerSaveSlice
    let labyrinthPayload: LabyrinthPayload
    let contractsPayload: Data?
    let voyagePayload: Data?
    let libraryPayload: Data?
    let unchangedItemIDs: Set<String>
    let itemPowerPayloads: [String: Data]

    init(save: PlayerSave, slices: PlayerSaveSlice, previousInventory: PlayerInventoryState? = nil) throws {
        self.save = save
        self.slices = slices
        if slices.contains(.labyrinth), !save.labyrinth.isMapPayloadUnreadable {
            labyrinthPayload = try .replace(JSONEncoder().encode(LabyrinthMapPayload(
                clusters: save.labyrinth.clusters,
                nodes: save.labyrinth.nodes.values.sorted { $0.id < $1.id },
            )))
        } else {
            labyrinthPayload = .preserve
        }
        let encoder = JSONEncoder()
        encoder.outputFormatting = .sortedKeys
        contractsPayload = slices.contains(.contracts) ? try encoder.encode(save.contracts) : nil
        if slices.contains(.voyage) {
            voyagePayload = try save.voyage.unreadablePayload ?? encoder.encode(save.voyage)
        } else {
            voyagePayload = nil
        }
        libraryPayload = slices.contains(.library) ? try save.library.encodedPayload() : nil
        if slices.contains(.inventory), let previousInventory {
            let previous = Dictionary(previousInventory.items.lazy.map { ($0.id, $0) }, uniquingKeysWith: { first, _ in first })
            unchangedItemIDs = Set(save.inventory.items.lazy.filter { previous[$0.id] == $0 }.map(\.id))
        } else {
            unchangedItemIDs = []
        }
        var powers: [String: Data] = [:]
        if slices.contains(.inventory) {
            for item in save.inventory.items where !unchangedItemIDs.contains(item.id) {
                if let affixPowers = item.affixPowers {
                    powers[item.id] = try ItemAffixPowerCoding.encode(affixPowers)
                }
            }
        }
        itemPowerPayloads = powers
    }

    /// Capture original bytes, including unreadable payloads, so a refused
    /// write cannot lose them or fail while serializing compensation.
    init(restoring save: PlayerSave, slices: PlayerSaveSlice, root: PlayerSaveRoot, unchangedItemIDs: Set<String> = []) {
        self.unchangedItemIDs = unchangedItemIDs
        self.save = save
        self.slices = slices
        labyrinthPayload = slices.contains(.labyrinth) ? .replace(root.labyrinth?.mapPayload) : .preserve
        contractsPayload = slices.contains(.contracts) ? root.contractsPayload : nil
        voyagePayload = slices.contains(.voyage) ? root.voyagePayload : nil
        libraryPayload = slices.contains(.library) ? root.libraryPayload : nil
        var powers: [String: Data] = [:]
        if slices.contains(.inventory) {
            for item in root.inventory?.items ?? [] where !unchangedItemIDs.contains(item.id) {
                powers[item.id] = item.affixPowersJSON
            }
        }
        itemPowerPayloads = powers
    }
}
