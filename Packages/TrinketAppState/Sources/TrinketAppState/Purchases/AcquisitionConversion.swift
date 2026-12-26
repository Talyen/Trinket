import Foundation
import StoreKit

/// The only writer of Apple's conversion value. iOS decides whether a signed ad
/// qualifies and forwards the update to AdAttributionKit. No ad or player ID.
@MainActor
final class AcquisitionConversion {
    enum Milestone: Int {
        case opened = 0
        case paid = 1
    }

    static let shared = AcquisitionConversion(defaults: .standard) { milestone in
        try await SKAdNetwork.updatePostbackConversionValue(
            milestone.rawValue,
            coarseValue: milestone == .paid ? .high : .low,
            lockWindow: false,
        )
    }

    private let defaults: UserDefaults
    private let report: (Milestone) async throws -> Void
    private let firstOpenKey = "acquisition.firstOpen"
    private let reportedKey = "acquisition.reported"
    private let paidKey = "acquisition.paidPending"
    private(set) var update: Task<Void, Never>?

    init(defaults: UserDefaults, report: @escaping (Milestone) async throws -> Void) {
        self.defaults = defaults
        self.report = report
    }

    func start() {
        if defaults.object(forKey: firstOpenKey) == nil {
            defaults.set(Date.now, forKey: firstOpenKey)
        }
        schedule()
    }

    func verifiedUnlock(_ transaction: Transaction) {
        guard transaction.environment == .production,
              transaction.ownershipType == .purchased,
              transaction.revocationDate == nil,
              transaction.id == transaction.originalID,
              transaction.offer == nil,
              let price = transaction.price, price > 0 else { return }
        paidUnlock(on: transaction.purchaseDate)
    }

    func paidUnlock(on purchaseDate: Date) {
        guard let opened = defaults.object(forKey: firstOpenKey) as? Date,
              purchaseDate >= opened else { return }
        guard defaults.object(forKey: reportedKey) as? Int != Milestone.paid.rawValue else { return }
        defaults.set(true, forKey: paidKey)
        schedule()
    }

    private func schedule() {
        guard update == nil else { return }
        guard defaults.bool(forKey: paidKey) || defaults.object(forKey: reportedKey) == nil else { return }
        update = Task {
            defer { update = nil }
            // A purchase can arrive while the open is in flight. Never lower its
            // value or block StoreKit. Retry failures on the next ownership refresh.
            if !defaults.bool(forKey: paidKey) {
                await submit(.opened)
            }
            if defaults.bool(forKey: paidKey) {
                await submit(.paid)
            }
        }
    }

    private func submit(_ milestone: Milestone) async {
        do {
            try await report(milestone)
            defaults.set(milestone.rawValue, forKey: reportedKey)
            if milestone == .paid {
                defaults.removeObject(forKey: paidKey)
            }
        } catch {
            // No change to entitlement or transaction acknowledgement.
        }
    }
}
