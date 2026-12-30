import AdAttributionKit
import Foundation
import StoreKit

/// The only writer of Apple's conversion values, in SKAdNetwork and AdAttributionKit.
/// iOS decides whether a signed ad qualifies. No ad or player ID.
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
        // Apple's bridge mirrors only the fine value. Small campaigns and later
        // windows report the coarse one. A failure here keeps the bridged value.
        try? await Postback.updateConversionValue(
            milestone.rawValue,
            coarseConversionValue: milestone == .paid ? .high : .low,
            lockPostback: false,
        )
    }

    private let defaults: UserDefaults
    private let report: (Milestone) async throws -> Void
    private let firstOpenKey = "acquisition.firstOpen"
    private let reportedKey = "acquisition.reported"
    private let paidKey = "acquisition.paidPending"
    private let retryDelay: Duration
    private(set) var retry: Task<Void, Never>?
    private(set) var update: Task<Void, Never>?

    init(defaults: UserDefaults, retryDelay: Duration = .seconds(5), report: @escaping (Milestone) async throws -> Void) {
        self.defaults = defaults
        self.retryDelay = retryDelay
        self.report = report
    }

    func start() {
        if defaults.object(forKey: firstOpenKey) == nil {
            defaults.set(Date.now, forKey: firstOpenKey)
        }
        schedule()
    }

    func verifiedUnlock(_ transaction: Transaction) {
        guard transaction.productID == FullGameStore.productID,
              transaction.environment == .production,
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
        guard !defaults.bool(forKey: paidKey), defaults.object(forKey: reportedKey) as? Int != Milestone.paid.rawValue else { return }
        defaults.set(true, forKey: paidKey)
        schedule()
    }

    private func schedule(retrying: Milestone? = nil) {
        guard update == nil, defaults.object(forKey: reportedKey) as? Int != Milestone.paid.rawValue else { return }
        guard defaults.bool(forKey: paidKey) || defaults.object(forKey: reportedKey) == nil else { return }
        retry?.cancel()
        retry = nil
        update = Task {
            defer { update = nil }
            // A purchase can arrive while the open is in flight. Never lower its
            // value or block StoreKit.
            if !defaults.bool(forKey: paidKey) {
                await submit(.opened, allowRetry: retrying != .opened)
            }
            if defaults.bool(forKey: paidKey) {
                await submit(.paid, allowRetry: retrying != .paid)
            }
        }
    }

    private func submit(_ milestone: Milestone, allowRetry: Bool) async {
        do {
            try await report(milestone)
            defaults.set(milestone.rawValue, forKey: reportedKey)
            if milestone == .paid {
                defaults.removeObject(forKey: paidKey)
            }
        } catch {
            // A player may never foreground the game again before the window
            // closes. Retry once in-session. Always re-read the pending milestone.
            guard allowRetry, !(error is CancellationError) else { return }
            if let failure = error as? SKANError, failure.code != .unknown {
                return
            }
            if milestone == .opened, defaults.bool(forKey: paidKey) {
                return
            }
            retry = Task { [weak self, retryDelay] in
                try? await Task.sleep(for: retryDelay)
                guard !Task.isCancelled else { return }
                self?.schedule(retrying: milestone)
            }
        }
    }
}
