import StoreKitTest
import Synchronization
import TrinketFeatureSupport
import XCTest

class FullGameStoreKitUITestCase: TrinketUITestCase {
    private static let registered = Mutex(false)

    private(set) var storeSession: SKTestSession?

    override func tearDownWithError() throws {
        defer {
            storeSession?.clearTransactions()
            storeSession = nil
        }
        try super.tearDownWithError()
    }

    func skipUnavailablePurchaseAutomation() throws {
        if ProcessInfo.processInfo.environment["TRINKET_REQUIRED_PURCHASE"] == "1" {
            XCTAssertFalse(
                ProcessInfo.processInfo.operatingSystemVersion.majorVersion == 26
                    && ProcessInfo.processInfo.operatingSystemVersion.minorVersion == 5,
                "CI requires a runtime supporting the Full Game purchase journey",
            )
            return
        }
        try XCTSkipIf(
            ProcessInfo.processInfo.operatingSystemVersion.majorVersion == 26
                && ProcessInfo.processInfo.operatingSystemVersion.minorVersion == 5,
            "StoreKit purchase UI automation is unavailable under iOS 26.5 xcodebuild tests.",
        )
    }

    func launchOptionsOffer(arguments: [String] = []) throws {
        try startStoreSession()
        // Recruitment is earned separately; the seed isolates paid content access.
        launchApp(arguments: TestLaunchArg.allForTab("options") + arguments)
        openOptionsOffer()
    }

    func closeFullGameOffer() {
        tapButton(AccessibilityID.FullGame.close)
        assertDoesNotExist(AccessibilityID.FullGame.offer)
    }

    func openOptionsOffer() {
        tapButtonAfterScroll(AccessibilityID.FullGame.options)
        assertPurchaseProductLoaded()
    }

    func assertPurchaseCompletes(file: StaticString = #filePath, line: UInt = #line) {
        // StoreKit delivery is asynchronous; ownership is the completion signal.
        assertFullGameAccess(true, timeout: 60, file: file, line: line)
        let windowElement = app.windows.firstMatch
        let dismissed = trinketWaitUntil(timeout: Self.defaultTimeout) {
            trinketOnMainActor {
                guard let window = try? windowElement.snapshot(), !window.frame.isEmpty else { return false }
                // Read one snapshot: the offer can disappear between live exists/frame queries.
                var pending = [window]
                while let element = pending.popLast() {
                    pending.append(contentsOf: element.children)
                    guard element.identifier == AccessibilityID.FullGame.offer else { continue }
                    // SwiftUI may retain a dismissed cover below the window in AX.
                    let visible = element.frame.intersection(window.frame)
                    if !visible.isNull, visible.width > 0, visible.height > 0 {
                        return false
                    }
                }
                return true
            }
        }
        XCTAssertTrue(dismissed, "Full Game offer must leave the window after ownership is granted", file: file, line: line)
    }

    func assertFullGameAccess(
        _ expected: Bool, timeout: TimeInterval = defaultTimeout, file: StaticString = #filePath, line: UInt = #line,
    ) {
        let matched = trinketWaitUntil(timeout: timeout) {
            do { return try self.coverageReport()["fullGameAccess"] as? Bool == expected }
            catch { return false }
        }
        guard !matched else { return }
        let transactions = storeSession?.allTransactions().map {
            "id=\($0.identifier) product=\($0.productIdentifier) state=\($0.state.rawValue) pending=\($0.pendingAskToBuyConfirmation) cancelled=\($0.cancelDate != nil)"
        } ?? []
        XCTFail(
            "Full Game access must become \(expected); diagnostics: \((try? coverageReport()) ?? [:]); transactions: \(transactions)",
            file: file,
            line: line,
        )
    }

    func assertWarlockAccessible() {
        assertFullGameAccess(true)
        revealWarlock()
        tapButton(AccessibilityID.CombatantDetail.collectionCard(name: "Warlock"))
        combatantDetail.assertLoaded(for: "Warlock")
        dismissSheet(AccessibilityID.CombatantDetail.header(name: "Warlock"))
    }

    func revealWarlock() {
        let tab = tabBar.button(for: .collection)
        if !tab.isSelected {
            tapWhenReady(tab)
        }
        let card = AccessibilityID.CombatantDetail.collectionCard(name: "Warlock")
        if !button(card).exists {
            tapButton(AccessibilityID.Collection.heroesCategory)
        }
        reveal(button(card))
    }

    func assertPurchaseProductLoaded() {
        // Product lookup after a refund/relaunch uses the StoreKit service, just
        // like purchase delivery; return promptly when pricing becomes available.
        XCTAssertTrue(waitForProductLoaded(timeout: 60), "Full Game purchase product did not load")
    }

    func startStoreSession() throws {
        // Registration belongs to this runner process; sessions and transactions remain per-test.
        let needsRegistration = Self.registered.withLock { !$0 }
        if needsRegistration {
            launchApp(arguments: TestLaunchArg.allForTab("options"), waitForPreparation: false)
            app.terminate()
        }
        let session = try SKTestSession(configurationFileNamed: "Trinket")
        Self.registered.withLock { $0 = true }
        session.resetToDefaultState()
        session.disableDialogs = true
        session.askToBuyEnabled = false
        session.clearTransactions()
        storeSession = session
    }

    private func waitForProductLoaded(timeout: TimeInterval) -> Bool {
        let purchase = button(AccessibilityID.FullGame.purchase)
        let retry = button(AccessibilityID.FullGame.retry)
        let deadline = Date().addingTimeInterval(timeout)
        while Date() < deadline {
            guard trinketWaitUntil(timeout: max(0, deadline.timeIntervalSinceNow), condition: {
                purchase.exists || retry.exists
            }) else { return false }
            if purchase.exists {
                return true
            }
            tapWhenReady(retry)
        }
        return false
    }
}
