import TrinketFeatureSupport
import XCTest

final class CriticalAccessibilityUITests: FullGameStoreKitUITestCase {
    private struct NativeSettingsFailure: Error, CustomStringConvertible {
        let description: String
    }

    func testCriticalControlsWithRequestedAccessibilityEnvironment() throws {
        try skipUnavailablePurchaseAutomation()
        try startStoreSession()
        let args = TestLaunchArg.productionTiming() + ["-coverage-diagnostics"]
        launchApp(arguments: args)
        try assertRequestedEnvironment()
        play.openCampaign()
        play.startBattle(chapter: 1, stage: 1)
        let card = battle.frontmostHandCard
        assertExists(card)
        card.press(forDuration: 0.7)
        assertExists(AccessibilityID.Battle.abilityDetail)
        try auditProductAccessibility(screen: "card-inspection")
        retainScreenshot(named: "card-inspection")
        dismissSheet(AccessibilityID.Battle.abilityDetail)
        let playedCard = battle.frontmostHandCard
        let playedID = playedCard.identifier
        XCTAssertFalse(playedID.isEmpty, "The card-play check must target an actual hand card")
        tapWhenReady(playedCard)
        waitUntil("Card play must remain usable under the requested settings") {
            !self.battle.handCards.matching(identifier: playedID).firstMatch.exists
        }
        battle.openActions()
        tapButton(AccessibilityID.Battle.retreat)
        assertExists(AccessibilityID.Battle.defeat)
        reveal(button(AccessibilityID.Battle.defeatLeaveButton))
        try auditProductAccessibility(screen: "defeat-leave")
        // Native Dynamic Type audits can change the scroll position while exercising sizes.
        reveal(button(AccessibilityID.Battle.defeatLeaveButton))
        retainScreenshot(named: "defeat-leave")
        tapButton(AccessibilityID.Battle.defeatLeaveButton)
        play.assertCampaignLoaded()
        tabBar.select(.homestead)
        homestead.assertLoaded()
        homestead.openFarmingCategoryAndRevealWheatFieldNode()
        tapWhenReady(any(AccessibilityID.Homestead.node(title: "Wheat Field")))
        homestead.assertNodeDetail(named: "Wheat Field")
        tapButton(AccessibilityID.Homestead.improveButton)
        assertExists(AccessibilityID.Homestead.upgradeSheet)
        try auditProductAccessibility(screen: "homestead-upgrade")
        retainScreenshot(named: "reachable-upgrade-controls")
        tapButton(AccessibilityID.Homestead.upgradeButton)
        assertDoesNotExist(AccessibilityID.Homestead.upgradeSheet)
        assertExists(AccessibilityID.Homestead.progress(tier: 2))
        tapButton(AccessibilityID.Homestead.backButton)
        tabBar.select(.options)
        tapButtonAfterScroll(AccessibilityID.FullGame.restore)
        waitUntil("Restore must leave a usable control") { self.button(AccessibilityID.FullGame.restore).isEnabled }
        tapButton(AccessibilityID.FullGame.options)
        assertPurchaseProductLoaded()
        try auditProductAccessibility(screen: "purchase-entry")
        retainScreenshot(named: "purchase-entry")
        closeFullGameOffer()
    }

    func testRewardClaimRemainsReachableAndReturnsUnderRequestedSettings() throws {
        launchRewardReturnFixture()
        try assertRequestedEnvironment()
        assertExists(AccessibilityID.Battle.victory)
        reveal(button(AccessibilityID.Battle.continueButton))
        let rewards = any(AccessibilityID.Battle.rewards)
        let viewport = app.scrollViews.containing(.other, identifier: AccessibilityID.Battle.rewards).firstMatch
        assertExists(rewards)
        assertExists(viewport)
        // Keep clipped reward descendants out of the native audit snapshot.
        for _ in 0 ..< 8 {
            if rewards.frame.maxY <= viewport.frame.maxY {
                break
            }
            viewport.swipeUp()
        }
        XCTAssertGreaterThan(rewards.frame.maxY, viewport.frame.minY)
        XCTAssertLessThanOrEqual(rewards.frame.maxY, viewport.frame.maxY, "Wallet rewards must be visible for the native audit")
        try auditProductAccessibility(screen: "reward-claim")
        reveal(button(AccessibilityID.Battle.continueButton))
        retainScreenshot(named: "reward-claim")
        try claimRewardAndEnterNextStage()
    }

    private func assertRequestedEnvironment() throws {
        let large = ProcessInfo.processInfo.environment["TRINKET_PROFILE_LARGE_TEXT"] == "1"
        let reduced = ProcessInfo.processInfo.environment["TRINKET_PROFILE_REDUCE_MOTION"] == "1"
        var environment = try coverageReport()
        guard trinketWaitUntil(timeout: Self.defaultTimeout, condition: {
            if let current = try? self.coverageReport() {
                environment = current
            }
            return environment["largeText"] as? Bool == large
                && environment["largestText"] as? Bool == large
                && environment["reduceMotion"] as? Bool == reduced
        }) else {
            throw NativeSettingsFailure(description: "[coverage prerequisite] Native settings did not reach SwiftUI: \(environment)")
        }
    }
}
