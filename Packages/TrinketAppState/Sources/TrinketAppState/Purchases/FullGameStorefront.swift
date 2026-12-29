import StoreKit

/// Only verified Full Game deliveries carry permission to acknowledge StoreKit.
/// Ownership is resolved separately from the current entitlement set.
struct FullGameTransaction: Sendable {
    let finish: (@Sendable () async -> Void)?
}

/// StoreKit I/O capabilities; FullGameStore owns ordering and access publication.
@MainActor
struct FullGameStorefront {
    typealias Receive = @MainActor (FullGameTransaction) async -> Void

    var startAttribution: @MainActor () -> Void = {}
    var currentOwnership: @Sendable () async -> FullGameStore.Ownership
    var observeUpdates: (@escaping Receive) async -> Void
    var recoverUnfinished: (@escaping Receive) async -> Void
    var loadProduct: () async throws -> Product?
    var sync: () async throws -> Void

    static let system = Self(
        startAttribution: { AcquisitionConversion.shared.start() },
        currentOwnership: resolveCurrentOwnership,
        observeUpdates: { receive in
            await receiveDeliveries(from: Transaction.updates, receive: receive)
        },
        recoverUnfinished: { receive in
            await receiveDeliveries(from: Transaction.unfinished, receive: receive)
        },
        loadProduct: {
            try await Product.products(for: [FullGameStore.productID]).first { $0.id == FullGameStore.productID }
        },
        sync: { try await AppStore.sync() },
    )

    private static func receiveDeliveries(from transactions: Transaction.Transactions, receive: Receive) async {
        for await result in transactions {
            guard !Task.isCancelled else { return }
            if let transaction = delivery(result) {
                await receive(transaction)
            }
        }
    }

    static func delivery(_ result: VerificationResult<Transaction>) -> FullGameTransaction? {
        switch result {
        case let .verified(transaction) where transaction.productID == FullGameStore.productID:
            FullGameTransaction(finish: {
                await AcquisitionConversion.shared.verifiedUnlock(transaction)
                await transaction.finish()
            })
        case let .unverified(transaction, _) where transaction.productID == FullGameStore.productID:
            FullGameTransaction(finish: nil)
        default:
            nil
        }
    }

    @concurrent
    private nonisolated static func resolveCurrentOwnership() async -> FullGameStore.Ownership {
        var resolved = FullGameStore.Ownership.free
        for await result in Transaction.currentEntitlements {
            switch result {
            case let .verified(transaction) where transaction.productID == FullGameStore.productID && transaction.revocationDate == nil:
                // A verified entitlement can outlive its delivery task. Recover
                // the signal without finishing a transaction or changing access.
                await AcquisitionConversion.shared.verifiedUnlock(transaction)
                resolved = transaction.ownershipType == .familyShared ? .familyShared : .purchased
            case let .unverified(transaction, _) where transaction.productID == FullGameStore.productID:
                if resolved == .free {
                    resolved = .unverified
                }
            default:
                break
            }
        }
        return resolved
    }
}
