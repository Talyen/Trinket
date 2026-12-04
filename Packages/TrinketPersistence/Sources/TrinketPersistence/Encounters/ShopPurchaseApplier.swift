import TrinketContent
import TrinketCore

public enum ShopPurchaseFailure: Error, Equatable, Sendable {
    case insufficientGold
    case soldOut
    case alreadyOwned
    case invalidOffer
}

public enum ShopOfferAvailability: Equatable, Sendable {
    case available
    case unavailable(ShopPurchaseFailure)

    public var canPurchase: Bool {
        self == .available
    }
}

public enum ShopPurchaseApplier {
    public static func availability(
        offerID: String,
        encounter: EncounterIdentity,
        save: PlayerSave,
    ) -> ShopOfferAvailability {
        guard let stock = playableStock(encounter: encounter, save: save),
              let offer = stock.offers.first(where: { $0.id == offerID }) else { return .unavailable(.invalidOffer) }
        return availability(of: offer, stock: stock, save: save)
    }

    public static func availabilityByOfferID(encounter: EncounterIdentity, save: PlayerSave) -> [String: ShopOfferAvailability] {
        guard let stock = playableStock(encounter: encounter, save: save) else { return [:] }
        return Dictionary(uniqueKeysWithValues: stock.offers.map { offer in
            (offer.id, availability(of: offer, stock: stock, save: save))
        })
    }

    private static func playableStock(encounter: EncounterIdentity, save: PlayerSave) -> ShopStock? {
        guard encounter.isPlayable(in: save) else { return nil }
        do {
            return try ShopStockPersistence.stock(encounter: encounter, save: save)
        } catch {
            return nil
        }
    }

    static func purchase(
        offerID: String,
        encounter: EncounterIdentity,
        save: inout PlayerSave,
    ) -> Result<InventoryItem, ShopPurchaseFailure> {
        guard encounter.isPlayable(in: save) else { return .failure(.invalidOffer) }
        do {
            guard var stock = try ShopStockPersistence.stock(encounter: encounter, save: save) else { return .failure(.invalidOffer) }
            guard let offer = stock.offers.first(where: { $0.id == offerID }) else { return .failure(.invalidOffer) }
            if case let .unavailable(reason) = availability(of: offer, stock: stock, save: save) {
                return .failure(reason)
            }
            stock.purchasedOfferIDs.insert(offerID)
            let payload = try ShopStockPersistence.encode(stock, encounter: encounter)
            // Publish money, item and sold stock together only after admission succeeds.
            var candidate = save
            _ = candidate.applyGoldDelta(-offer.price)
            candidate.inventory.appendUniqueItem(offer.item)
            ShopStockPersistence.setPayload(payload, encounter: encounter, save: &candidate)
            save = candidate
            return .success(offer.item)
        } catch let failure as ShopPurchaseFailure {
            return .failure(failure)
        } catch {
            return .failure(.invalidOffer)
        }
    }

    private static func availability(of offer: ShopOffer, stock: ShopStock, save: PlayerSave) -> ShopOfferAvailability {
        guard offer.price >= 0 else { return .unavailable(.invalidOffer) }
        guard !stock.purchasedOfferIDs.contains(offer.id) else { return .unavailable(.soldOut) }
        guard !InventoryDuplicatePolicy.containsDuplicate(of: offer.item, in: save.inventory.items)
        else { return .unavailable(.alreadyOwned) }
        guard save.roster.gold >= offer.price else { return .unavailable(.insufficientGold) }
        return .available
    }
}
