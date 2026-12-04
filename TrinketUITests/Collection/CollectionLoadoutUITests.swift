import TrinketContent
import TrinketCore
import TrinketFeatureSupport
import XCTest

final class CollectionLoadoutUITests: TrinketUITestCase {
    func testHeroDetailShowsLeveledAndHomesteadAdjustedVitals() throws {
        try assertSeededVitals(screen: "hero:wizard", combatantID: "wizard")
    }

    func testCompanionDetailShowsLeveledAndHomesteadAdjustedHealth() throws {
        try assertSeededVitals(screen: "companion:wolf", combatantID: "wolf")
    }

    func testWeaponPickerEquipsAndUnequipsAnOwnedWeapon() {
        launchApp(arguments: TestLaunchArg.allForScreen("hero:knight") + ["-equipment-picker-fixture"])
        openWeaponPicker()
        let candidate = AccessibilityID.LoadoutPicker.itemCandidate("longsword-astral")
        tapButtonAfterScroll(candidate)
        tapButton(AccessibilityID.LoadoutPicker.equipItem("longsword-astral"))
        assertDoesNotExist(AccessibilityID.LoadoutPicker.itemGrid("Weapon"))
        openWeaponPicker()
        tapButtonAfterScroll(candidate)
        tapButton(AccessibilityID.LoadoutPicker.unequipItem)
        assertDoesNotExist(AccessibilityID.LoadoutPicker.itemGrid("Weapon"))
        openWeaponPicker()
        tapButtonAfterScroll(candidate)
        assertExists(AccessibilityID.LoadoutPicker.equipItem("longsword-astral"))
        assertDoesNotExist(AccessibilityID.LoadoutPicker.unequipItem)
    }

    private func openWeaponPicker() {
        let slot = ItemSlot.weapon.accessibilityIdentifier
        tapButtonAfterScroll(slot)
    }

    private func assertSeededVitals(screen: String, combatantID: String) throws {
        let roster = PlayerRosterState.testSeed
        let combatant = try XCTUnwrap(GameContent.combatant(matching: combatantID))
        let progression = roster.progression(for: combatant)
        let effects = PlayerHomesteadState.testSeed.effects
        let build = CombatBuildResolver.build(
            combatant: CombatantLevelScaler.scale(combatant: combatant, level: progression.level),
            equipmentLoadout: roster.equipmentLoadout(for: combatant),
            inventory: GameContent.sampleInventoryItems,
            unlockedTalents: roster.unlockedTalents(for: combatant.id),
            additionalModifiers: combatant.role == .hero ? effects.heroModifiers : effects.companionModifiers,
        )
        launchApp(arguments: TestLaunchArg.allForScreen(screen))
        let health = vitalRow(named: "Health")
        XCTAssertTrue(health.trinketWaitForExistence(timeout: 12))
        XCTAssertEqual(try integer(in: health), build.effectiveMaxHealth)
        XCTAssertEqual(health.label, "Health, \(build.effectiveMaxHealth) of \(build.effectiveMaxHealth)")
        if build.effectiveMaxMana > 0 {
            let mana = vitalRow(named: "Mana")
            XCTAssertTrue(mana.trinketWaitForExistence(timeout: 12))
            XCTAssertEqual(try integer(in: mana), build.effectiveMaxMana)
            XCTAssertEqual(mana.label, "Mana, \(build.effectiveMaxMana) of \(build.effectiveMaxMana)")
        }
    }

    private func vitalRow(named name: String) -> XCUIElement {
        app.staticTexts.matching(NSPredicate(
            format: "identifier == %@ AND label BEGINSWITH %@",
            AccessibilityID.CombatantDetail.vitalBarsSection, "\(name),",
        )).firstMatch
    }
}
