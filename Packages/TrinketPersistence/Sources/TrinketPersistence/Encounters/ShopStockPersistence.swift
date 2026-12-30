import Foundation
import TrinketContent
import TrinketCore

public struct ShopStock: Equatable, Sendable {
    public let offers: [ShopOffer]
    public internal(set) var purchasedOfferIDs: Set<String> = []
}

public enum ShopStockPersistence {
    public static func prepare(
        encounter: EncounterIdentity,
        save: inout PlayerSave,
    ) -> Result<ShopStock, ShopPurchaseFailure> {
        guard encounter.isPlayable(in: save), isShop(encounter: encounter, save: save) else { return .failure(.invalidOffer) }
        do {
            if let stock = try stock(encounter: encounter, save: save) {
                return .success(stock)
            }
            guard let rewardLevel = encounter.rewardLevel(in: save) else { return .failure(.invalidOffer) }
            let effects = encounter.modifierEffects(in: save)
            var rng = SeededRandomNumberGenerator(seed: ShopOfferGenerator.seed(
                worldSeed: encounter.worldSeed,
                forStageID: encounter.stageID,
            ))
            let stock = ShopStock(offers: ShopOfferGenerator.generateOffers(
                stageID: encounter.stageID, rewardLevel: rewardLevel, ownedTrinketIDs: save.inventory.ownedTrinketIDs,
                astralChanceBonusPercent: save.homestead.effects.astralChanceBonusPercent,
                partyBias: PartyLootBias(roster: save.roster),
                allAstral: effects.astralShopOffers, priceDiscountPercent: effects.shopDiscountPercent, using: &rng,
            ))
            let payload = try encode(stock, encounter: encounter)
            setPayload(payload, encounter: encounter, save: &save)
            return .success(stock)
        } catch {
            return .failure(.invalidOffer)
        }
    }

    static func isShop(encounter: EncounterIdentity, save: PlayerSave) -> Bool {
        switch encounter.location {
        case let .journey(stageID):
            guard let stage = GameContent.stage(id: stageID), case .shop = stage.encounter else { return false }
            return true
        case let .labyrinth(nodeID): return save.labyrinth.nodes[nodeID]?.type == .shop
        case let .voyage(runID, nodeID): return save.voyage.node(runID: runID, nodeID: nodeID)?.type == .shop
        }
    }

    public static func stock(encounter: EncounterIdentity, save: PlayerSave) throws -> ShopStock? {
        guard encounter.isCurrent(in: save), isShop(encounter: encounter, save: save) else { throw ShopPurchaseFailure.invalidOffer }
        let data: Data? = switch encounter.location {
        case let .journey(stageID): save.journey.shopPayloads[stageID]
        case let .labyrinth(nodeID): save.labyrinth.nodes[nodeID]?.shopPayload
        case let .voyage(runID, nodeID): save.voyage.node(runID: runID, nodeID: nodeID)?.shopPayload
        }
        guard let data else { return nil }
        let resolved = try ResolvedStock(data: data)
        guard resolved.matches(encounter) else { throw ShopPurchaseFailure.invalidOffer }
        return resolved.stock
    }

    static func encode(_ stock: ShopStock, encounter: EncounterIdentity) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = .sortedKeys
        return try encoder.encode(ShopStockSnapshot(stock: stock, encounter: encounter))
    }

    static func mergedPayload(preferred: Data?, other: Data?) -> Data? {
        guard let preferred, let other else { return preferred ?? other }
        guard let first = validStock(preferred) else { return validStock(other) == nil ? preferred : other }
        guard let second = preferred == other ? first : validStock(other), first.matches(second.encounter) else { return preferred }
        do {
            var stock = first.stock
            stock.purchasedOfferIDs.formUnion(first.matchingPurchases(in: second))
            return try encode(stock, encounter: first.encounter)
        } catch {
            return preferred
        }
    }

    private static func validStock(_ data: Data) -> ResolvedStock? {
        do {
            let resolved = try ResolvedStock(data: data)
            return resolved.stock.offers.isEmpty ? nil : resolved
        } catch {
            return nil
        }
    }

    static func hasSharedNewPurchase(base: Data?, incoming: Data?, existing: Data?) -> Bool {
        guard let incoming, let existing, base != incoming, base != existing,
              let first = validStock(incoming),
              let second = incoming == existing ? first : validStock(existing),
              first.matches(second.encounter),
              !first.stock.purchasedOfferIDs.isDisjoint(with: second.stock.purchasedOfferIDs)
        else { return false }
        let priorIDs = base.flatMap { validStock($0)?.stock.purchasedOfferIDs } ?? []
        if incoming == existing {
            return !first.stock.purchasedOfferIDs.isSubset(of: priorIDs)
        }
        return first.matchingPurchases(in: second).contains {
            first.stock.purchasedOfferIDs.contains($0) && !priorIDs.contains($0)
        }
    }

    static func setPayload(_ data: Data, encounter: EncounterIdentity, save: inout PlayerSave) {
        switch encounter.location {
        case let .journey(stageID): save.journey.shopPayloads[stageID] = data
        case let .labyrinth(nodeID): save.labyrinth.nodes[nodeID]?.shopPayload = data
        case let .voyage(runID, nodeID): save.voyage.updateNode(runID: runID, nodeID: nodeID) { $0.shopPayload = data }
        }
    }

    /// Pinned stock belongs to the world that generated it. After a save adopts
    /// another world's progress, foreign stock would lock its Shop forever.
    /// Unreadable payloads are preserved.
    static func discardOtherWorldJourneyStock(in save: inout PlayerSave) {
        let worldSeed = save.worldSeed
        save.journey.shopPayloads = save.journey.shopPayloads.filter { !isFromOtherWorld($0.value, worldSeed: worldSeed) }
    }

    static func discardOtherWorldVoyageStock(in save: inout PlayerSave) {
        guard let run = save.voyage.activeRun else { return }
        for node in run.nodes {
            guard let payload = node.shopPayload, isFromOtherWorld(payload, worldSeed: save.worldSeed) else { continue }
            save.voyage.updateNode(runID: run.id, nodeID: node.id) { $0.shopPayload = nil }
        }
    }

    private static func isFromOtherWorld(_ data: Data, worldSeed: UInt64) -> Bool {
        struct Origin: Decodable {
            let encounter: EncounterIdentity
        }
        do {
            return try JSONDecoder().decode(Origin.self, from: data).encounter.worldSeed != worldSeed
        } catch {
            return false
        }
    }

    private struct ResolvedStock {
        let encounter: EncounterIdentity
        let stock: ShopStock

        init(data: Data) throws {
            let snapshot = try JSONDecoder().decode(ShopStockSnapshot.self, from: data)
            encounter = snapshot.encounter
            stock = try snapshot.resolve()
        }

        func matches(_ other: EncounterIdentity) -> Bool {
            encounter.location == other.location && encounter.worldSeed == other.worldSeed
        }

        /// A purchase transfers only when both peers pinned the same item and price.
        func matchingPurchases(in other: Self) -> Set<String> {
            guard !stock.offers.isEmpty, !other.stock.purchasedOfferIDs.isEmpty else { return [] }
            let offersByID = Dictionary(uniqueKeysWithValues: other.stock.offers.lazy.map { ($0.id, $0) })
            return Set(stock.offers.lazy.filter { offer in
                other.stock.purchasedOfferIDs.contains(offer.id) && offersByID[offer.id] == offer
            }.map(\.id))
        }
    }
}

struct ShopStockSnapshot: Codable {
    let encounter: EncounterIdentity
    let offers: [StoredOffer]
    let purchasedOfferIDs: [String]

    init(stock: ShopStock, encounter: EncounterIdentity) {
        self.encounter = encounter
        offers = stock.offers.map(StoredOffer.init)
        purchasedOfferIDs = stock.purchasedOfferIDs.sorted()
    }

    func resolve() throws -> ShopStock {
        let resolved = offers.compactMap { $0.resolve() }
        let ids = Set(resolved.lazy.map(\.id))
        guard ids.count == resolved.count else { throw ShopPurchaseFailure.invalidOffer }
        let validPurchased = Set(purchasedOfferIDs.lazy.filter(ids.contains))
        return ShopStock(offers: resolved, purchasedOfferIDs: validPurchased)
    }

    struct StoredOffer: Codable {
        let id: String
        let item: StoredInventoryItem
        let price: Int

        init(_ offer: ShopOffer) {
            id = offer.id
            item = StoredInventoryItem(offer.item)
            price = offer.price
        }

        /// Retired item bases and invalid prices drop the offer while preserving surviving stock.
        func resolve() -> ShopOffer? {
            guard price >= 0, let item = item.resolved() else { return nil }
            return ShopOffer(id: id, item: item, price: price)
        }
    }
}
