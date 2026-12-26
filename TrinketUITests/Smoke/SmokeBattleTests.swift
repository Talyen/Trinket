import TrinketFeatureSupport
import XCTest

final class SmokeBattleTests: TrinketUITestCase {
    func testCampaignVictoryAndClaimUnlockTheNextStage() {
        launchApp(arguments: TestLaunchArg.replacingBattleTickInterval("0.01", in: TestLaunchArg.allForTab("play"))
            + ["-performance-strong-party", TestLaunchArg.rewardCheckpoint])
        play.openCampaign()
        play.startBattle(chapter: 1, stage: 1)
        battle.autoBattleToggle.trinketTapWhenReady(timeout: Self.deepLinkTimeout)
        assertExists(AccessibilityID.Battle.victory, timeout: 60)
        let lootAll = button(AccessibilityID.Battle.continueButton)
        XCTAssertTrue(app.scrollUntilVisible(lootAll, swipingUp: true, requireHittable: true), "The claim must be reachable")
        lootAll.doubleTap()
        assertExists(AccessibilityID.Debug.rewardCollectionCheckpoint)
        backgroundAndActivate()

        play.assertCampaignLoaded()
        tapButton(AccessibilityID.Play.stageAction(chapter: 1, stage: 2))
        assertExists(AccessibilityID.Mystery.encounterTitle)
    }
}
