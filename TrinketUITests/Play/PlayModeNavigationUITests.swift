import TrinketContent
import TrinketFeatureSupport
import XCTest

final class PlayModeNavigationUITests: TrinketUITestCase {
    func testCompletedCampaignOpensAllFourExploreModesDirectly() throws {
        let finalChapter = try XCTUnwrap(GameContent.chapters.last)
        launchApp(arguments: TestLaunchArg.allForMidBattle()
            + TestLaunchArg.completedStages(GameContent.chapters.flatMap(\.stages).map(\.id)))
        play.openCampaign(number: finalChapter.number)
        let completionTitle = AccessibilityID.Play.chapterTitle(number: finalChapter.number)
        assertExists(completionTitle)
        retainScreenshot(named: "Campaign Complete with Voyage")

        tapButtonAfterScroll(AccessibilityID.Voyage.modeCard)
        assertExists(AccessibilityID.Voyage.screen)
        tapButton("BackButton")

        tapButtonAfterScroll(AccessibilityID.Play.spiresModeCard)
        assertExists(AccessibilityID.Play.spiresHub)
        tapButtonAfterScroll(AccessibilityID.Play.spireRow("cinderSpire"))
        tapButtonAfterScroll(AccessibilityID.Play.spireBeginFloor("cinderSpire", floor: 1))
        battle.assertActive()
        battle.openActions()
        tapButton(AccessibilityID.Battle.retreat)
        assertExists(AccessibilityID.Battle.defeat)
        tapButton(AccessibilityID.Battle.defeatLeaveButton)
        assertExists(AccessibilityID.Play.spireClimb("cinderSpire"))
        tapButton("BackButton")
        assertExists(AccessibilityID.Play.spiresHub)
        tapButton("BackButton")
        assertDoesNotExist(AccessibilityID.Play.exploreHub)

        tapButtonAfterScroll(AccessibilityID.Play.labyrinthModeCard)
        assertExists(AccessibilityID.Play.labyrinthMap)
        tapButton("BackButton")

        tapButtonAfterScroll(AccessibilityID.Play.contractsModeCard)
        assertExists(AccessibilityID.Play.contractsBoard)
        tapButton("BackButton")
        XCTAssertTrue(button(AccessibilityID.Play.contractsModeCard).isHittable, "Back should restore the completion stack at Contracts")

        tapButton("BackButton")
        play.assertLoaded()
        play.openCampaign(number: finalChapter.number)
        assertExists(completionTitle)
    }

    func testCorruptionInspectionDoesNotSelectItem() {
        launchApp(arguments: TestLaunchArg.allForScreen("mystery")
            + TestLaunchArg.completedStages(["chapter-1-stage-1"])
            + TestLaunchArg.mysteryRecruit(eventID: "corruption-altar"))
        tapButtonAfterScroll(AccessibilityID.Mystery.choiceButton(choiceID: "corrupt-item"))
        tapButton(AccessibilityID.Mystery.confirmChoiceButton)
        let itemID = "crossbow-basic"
        let item = button(AccessibilityID.Mystery.corruptItemCard(itemID: itemID))
        reveal(item)
        item.press(forDuration: 0.8)
        let detailID = AccessibilityID.LoadoutPicker.itemDetail(itemID)
        assertExists(detailID)
        retainScreenshot(named: "Corruption item inspection")
        dismissSheet(detailID)
        XCTAssertFalse(button(AccessibilityID.Mystery.corruptConfirmButton).isEnabled)
        tapWhenReady(item)
        XCTAssertTrue(button(AccessibilityID.Mystery.corruptConfirmButton).isEnabled)
    }

    func testRecruitContinueMakesTheCompanionAndNextBattleUsable() {
        launchApp(arguments: TestLaunchArg.allUnseeded()
            + TestLaunchArg.completedStages(["chapter-1-stage-1"])
            + TestLaunchArg.mysteryRecruit(eventID: "recruit-bear") + ["-performance-mystery-map"])
        play.openCampaign()
        tapButton(AccessibilityID.Play.stageAction(chapter: 1, stage: 2))
        assertExists(AccessibilityID.Mystery.unlockCard(name: "Bear"))
        tapButtonAfterScroll(AccessibilityID.Mystery.continueButton)
        play.assertCampaignLoaded()
        tabBar.select(.collection)
        tapButtonAfterScroll(AccessibilityID.CombatantDetail.collectionCard(name: "Bear"))
        combatantDetail.assertLoaded(for: "Bear")
        dismissSheet(AccessibilityID.CombatantDetail.header(name: "Bear"))
        tabBar.select(.play)
        play.startBattle(chapter: 1, stage: 3)
        battle.assertActive()
    }

    func testLabyrinthBossContinueOpensAUsableNextFloor() throws {
        // The hosted journey has completed both floor selections after the default five-minute allowance.
        executionTimeAllowance = 420
        launchApp(arguments: TestLaunchArg.replacingBattleTickInterval("0.01", in: TestLaunchArg.allForTab("play"))
            + ["-performance-labyrinth-node", "boss", "-performance-strong-party"])
        play.openExplore()
        tapButtonAfterScroll(AccessibilityID.Play.labyrinthModeCard)
        if button(AccessibilityID.Play.labyrinthEnter).exists {
            tapButton(AccessibilityID.Play.labyrinthEnter)
        }
        assertExists(AccessibilityID.Play.labyrinthMap)
        let boss = app.descendants(matching: .any).matching(NSPredicate(
            format: "identifier BEGINSWITH %@ AND label == %@",
            AccessibilityID.Play.labyrinthNode(""), "Boss",
        )).firstMatch
        reveal(boss)
        tapWhenReady(boss)
        let action = app.descendants(matching: .any)
            .matching(NSPredicate(format: "identifier BEGINSWITH %@", AccessibilityID.Play.labyrinthInspectorAction(""))).firstMatch
        tapWhenReady(action)
        battle.autoBattleToggle.trinketTapWhenReady(timeout: Self.deepLinkTimeout)
        assertExists(AccessibilityID.Battle.victory, timeout: 60)
        tapButtonAfterScroll(AccessibilityID.Battle.continueButton)
        assertExists(AccessibilityID.Play.labyrinthMap)
        let floorMenu = button(AccessibilityID.Play.labyrinthFloorMenu)
        // Switch away first: Continue can already select floor 2 automatically.
        tapWhenReady(floorMenu)
        tapButton(AccessibilityID.Play.labyrinthFloor(1))
        XCTAssertEqual(try integer(in: floorMenu), 1)
        tapWhenReady(floorMenu)
        tapButton(AccessibilityID.Play.labyrinthFloor(2))
        XCTAssertEqual(try integer(in: floorMenu), 2, "The floor picker must change the displayed floor")
        assertExists(AccessibilityID.Play.labyrinthMap)
    }

    func testVoyageDestinationInspectionAndEmbark() {
        launchApp(arguments: TestLaunchArg.allForTab("play"))
        play.openExplore()
        tapButtonAfterScroll(AccessibilityID.Voyage.modeCard)
        assertExists(AccessibilityID.Voyage.screen)
        tapButtonAfterScroll(AccessibilityID.Voyage.artwork(VoyageDifficulty.hard.rawValue))
        assertExists(AccessibilityID.Voyage.destinationSheet)
        let stage = app.buttons.matching(NSPredicate(
            format: "identifier BEGINSWITH %@ AND identifier CONTAINS %@",
            AccessibilityID.Voyage.row(""), "-node-",
        )).firstMatch
        reveal(stage)
        let stageID = String(stage.identifier.dropFirst(AccessibilityID.Voyage.row("").count))
        retainScreenshot(named: "Voyage destination route preview")
        tapWhenReady(stage)
        let detailHeader = app.staticTexts.matching(NSPredicate(
            format: "identifier ENDSWITH %@", AccessibilityID.CombatantDetail.header(name: ""),
        )).firstMatch
        XCTAssertTrue(detailHeader.waitForExistence(timeout: 12), "The combat stage should open enemy details")
        let health = app.staticTexts.matching(NSPredicate(
            format: "identifier == %@ AND label BEGINSWITH %@",
            AccessibilityID.CombatantDetail.vitalBarsSection, "Health,",
        )).firstMatch
        XCTAssertTrue(health.waitForExistence(timeout: 12))
        let previewHealth = health.label
        XCTAssertTrue(previewHealth.contains(where: \.isNumber), "The preview should expose its numeric Health")
        let back = app.buttons.matching(NSPredicate(format: "identifier == %@", "BackButton")).allElementsBoundByIndex.last
        if let back {
            back.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        } else {
            XCTFail("The enemy detail must provide a native Back control")
            return
        }
        assertExists(AccessibilityID.Voyage.destinationSheet)
        XCTAssertTrue(stage.isHittable, "Returning from enemy details should preserve the route position")
        let grabber = app.buttons.matching(NSPredicate(format: "label == %@", "Sheet Grabber")).firstMatch
        if grabber.exists, grabber.frame.minY < 10, app.frame.width > 430 {
            // On the Duo the sheet is inset, while its grabber overlaps the top system edge.
            app.coordinate(withNormalizedOffset: CGVector(dx: 0.005, dy: 0.5)).tap()
            assertDoesNotExist(AccessibilityID.Voyage.destinationSheet)
        } else {
            dismissSheet(AccessibilityID.Voyage.destinationSheet)
        }
        tapButtonAfterScroll(AccessibilityID.Voyage.action(VoyageDifficulty.hard.rawValue))
        assertExists(AccessibilityID.Voyage.artwork(stageID))
        tapButtonAfterScroll(AccessibilityID.Voyage.artwork(stageID))
        XCTAssertTrue(health.waitForExistence(timeout: 12))
        XCTAssertEqual(health.label, previewHealth, "The offer and active Voyage should show the same enemy Health")
        dismissSheet(AccessibilityID.CombatantDetail.vitalBarsSection)
        tapButton(AccessibilityID.Voyage.options)
        tapButton(AccessibilityID.Voyage.abandon)
        tapButton(AccessibilityID.Voyage.confirmAbandon)
        assertExists(AccessibilityID.Voyage.refresh)
        assertDoesNotExist(AccessibilityID.Voyage.options)
    }

    func testVoyageEmbarkAndAbandonReturnsToOffers() {
        launchApp(arguments: TestLaunchArg.allForTab("play"))
        play.openExplore()
        tapButtonAfterScroll(AccessibilityID.Voyage.modeCard)
        assertExists(AccessibilityID.Voyage.screen)
        let embark = app.buttons.matching(NSPredicate(
            format: "identifier BEGINSWITH %@", AccessibilityID.Voyage.action(""),
        )).firstMatch
        tapWhenReady(embark)
        tapButton(AccessibilityID.Voyage.options)
        tapButton(AccessibilityID.Voyage.abandon)
        tapButton(AccessibilityID.Voyage.confirmAbandon)
        assertExists(AccessibilityID.Voyage.refresh)
        assertDoesNotExist(AccessibilityID.Voyage.options)
    }

    func testLockedSpireFloorStaysInertAndUnlockedFloorStartsBattle() {
        launchApp(arguments: TestLaunchArg.allForTab("play"))
        play.openExplore()
        tapButton(AccessibilityID.Play.spiresModeCard)
        tapButtonAfterScroll(AccessibilityID.Play.spireRow("cinderSpire"))
        assertExists(AccessibilityID.Play.spireClimb("cinderSpire"))
        let locked = any(AccessibilityID.Play.spireFloor("cinderSpire", floor: 2)).firstMatch
        reveal(locked)
        locked.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        XCTAssertFalse(button(AccessibilityID.Play.spireBeginFloor("cinderSpire", floor: 2)).exists)
        let begin = button(AccessibilityID.Play.spireBeginFloor("cinderSpire", floor: 1))
        XCTAssertTrue(app.scrollUntilVisible(begin, swipingUp: false, requireHittable: true), "The unlocked floor must be reachable")
        tapWhenReady(begin)
        battle.assertActive()
    }

    func testLabyrinthLockedTapPreservesSelectionAndBackgroundDismissesInspector() {
        launchApp(arguments: TestLaunchArg.allForScreen("labyrinth-map") + ["-coverage-diagnostics"])
        if button(AccessibilityID.Play.labyrinthEnter).exists {
            tapButton(AccessibilityID.Play.labyrinthEnter)
        }
        let entryNode = any(AccessibilityID.Play.labyrinthFloor1EntryNode)
        let hasEntry = entryNode.trinketWaitForExistence(timeout: Self.defaultTimeout)
        XCTAssertTrue(hasEntry, "Labyrinth entry must appear; diagnostics: \((try? coverageReport()) ?? [:])")
        tapWhenReady(entryNode)
        assertExists(AccessibilityID.Play.labyrinthNodeInspector)
        let action = app.buttons.matching(NSPredicate(
            format: "identifier BEGINSWITH %@", AccessibilityID.Play.labyrinthInspectorAction(""),
        )).firstMatch
        assertExists(action)
        let selected = action.identifier
        let locked = any(AccessibilityID.Play.labyrinthFloor1LockedNode)
        reveal(locked)
        locked.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        assertExists(selected)
        let entry = any(AccessibilityID.Play.labyrinthFloor1EntryNode)
        XCTAssertTrue(app.scrollUntilVisible(entry, swipingUp: false, requireHittable: true), "The entry node must be reachable")
        // Tap the map background beside a visible node, outside its seal.
        entry.coordinate(withNormalizedOffset: CGVector(dx: 0, dy: 0.5))
            .withOffset(CGVector(dx: -12, dy: 0)).tap()
        assertDoesNotExist(AccessibilityID.Play.labyrinthNodeInspector)
        reveal(entry)
        tapWhenReady(entry)
        tapButton(selected)
        // The entry is a battle in the unmodified initial map.
        battle.assertActive()
    }
}
