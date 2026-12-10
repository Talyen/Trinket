import Foundation
import Testing
import TrinketContent
import TrinketCore
import TrinketPersistenceTestSupport
@testable import TrinketPersistence

struct SlicesReloadTests {
    @Test @MainActor func `retired bandits arrow selection migrates and survives reload`() throws {
        let context = try PersistenceTestContext()
        var save = PlayerSave.testSeed
        save.roster.abilityLoadouts["ranger"] = AbilityLoadout(
            basic: .fireArrow,
            skill: Ability(id: "sap-arrow", name: "Bandit's Arrow", tier: .skill),
            ultimate: .packTactics,
        )
        let store = try context.seedAndReload(save)
        let expected = AbilityLoadout(basic: .fireArrow, skill: .bountyShot, ultimate: .packTactics)
        #expect(store.roster.abilityLoadouts["ranger"] == expected)
        let reloaded = try context.makeReloadedStore()
        #expect(reloaded.roster.abilityLoadouts["ranger"] == expected)
    }

    @Test @MainActor func `Rogue Venom Fangs migrates to Feint locally and through cloud reload`() throws {
        let context = try PersistenceTestContext()
        var save = PlayerSave.testSeed
        save.roster.abilityLoadouts["rogue"] = AbilityLoadout(basic: .stab, skill: .venomFangs, ultimate: .shadowstep)
        save.roster.abilityLoadouts["wolf"] = AbilityLoadout(basic: .fangs, skill: .venomFangs, ultimate: .shadowstep)
        let snapshot = StoredRosterSnapshot(save.roster)
        let restored = snapshot.restored()
        #expect(restored.abilityLoadouts["rogue"]?.skill?.id == "feint")
        #expect(restored.abilityLoadouts["wolf"]?.skill == .venomFangs)
        let store = try context.seedAndReload(save)
        #expect(store.roster.abilityLoadouts["rogue"]?.skill?.id == "feint")
        #expect(store.roster.abilityLoadouts["wolf"]?.skill == .venomFangs)
        let reloaded = try context.makeReloadedStore()
        #expect(reloaded.roster.abilityLoadouts["rogue"] == AbilityLoadout(
            basic: .stab, skill: AbilityCatalog.feint, ultimate: .shadowstep,
        ))
        #expect(reloaded.roster.abilityLoadouts["wolf"]?.skill == .venomFangs)
    }

    @Test @MainActor func `Risen Skeleton Block migrates to Shield Bash through cloud and disk reload`() throws {
        let context = try PersistenceTestContext()
        var save = PlayerSave.testSeed
        save.roster.abilityLoadouts["risen_skeleton"] = AbilityLoadout(basic: .block, skill: .darkPact, ultimate: .shadowstep)
        save.roster.abilityLoadouts["knight"] = AbilityLoadout(basic: .block, skill: .sunder, ultimate: .earthquake)
        let cloud = StoredRosterSnapshot(save.roster).restored()
        #expect(cloud.abilityLoadouts["risen_skeleton"]?.basic == .shieldBash)
        #expect(cloud.abilityLoadouts["knight"]?.basic == .block)
        let store = try context.seedAndReload(save)
        #expect(store.roster.abilityLoadouts["risen_skeleton"]?.basic == .shieldBash)
        let reloaded = try context.makeReloadedStore()
        #expect(reloaded.roster.abilityLoadouts["risen_skeleton"] == AbilityLoadout(
            basic: .shieldBash, skill: .darkPact, ultimate: .shadowstep,
        ))
        #expect(reloaded.roster.abilityLoadouts["knight"]?.basic == .block)
    }

    @Test(arguments: RetiredLoadoutMigration.allCases)
    @MainActor private func `retired loadout migrates through cloud and disk reload`(
        migration: RetiredLoadoutMigration,
    ) throws {
        let context = try PersistenceTestContext()
        var save = PlayerSave.testSeed
        save.roster.abilityLoadouts[migration.combatantID] = migration.retired
        save.roster.abilityLoadouts[migration.controlID] = migration.control
        let cloud = StoredRosterSnapshot(save.roster).restored()
        let store = try context.seedAndReload(save)
        let reloaded = try context.makeReloadedStore()
        for loadouts in [cloud.abilityLoadouts, store.roster.abilityLoadouts, reloaded.roster.abilityLoadouts] {
            #expect(loadouts[migration.combatantID] == migration.migrated)
            #expect(migration.controlSlot(loadouts[migration.controlID]) == migration.controlSlot(migration.control))
        }
    }

    @Test @MainActor func `sanitize clamps survive reload`() throws {
        let context = try PersistenceTestContext()
        let firstStore = try context.makeSaveStore()
        let spire = try #require(GameContent.spires.first)
        var spires = firstStore.spires
        spires.highestClearedFloorBySpireID[spire.id.rawValue] = 9999
        #expect(firstStore.persistFixtureBatch(logging: "Test setup") { $0.spires = spires })

        let knight = try #require(GameContent.heroes.first { $0.id == "knight" })
        var loadout = knight.abilityLoadout
        let thirdChoiceBasic = try #require(knight.abilityChoices.abilities(for: .basic).dropFirst(2).first)
        let fourthChoiceSkill = try #require(knight.abilityChoices.abilities(for: .skill).dropFirst(3).first)
        let thirdChoiceUltimate = try #require(knight.abilityChoices.abilities(for: .ultimate).dropFirst(2).first)
        loadout = loadout.selecting(thirdChoiceBasic)
        loadout = loadout.selecting(fourthChoiceSkill)
        loadout = loadout.selecting(thirdChoiceUltimate)
        var roster = firstStore.roster
        roster.abilityLoadouts["knight"] = loadout
        #expect(firstStore.persistFixtureBatch(logging: "Test setup") { $0.roster = roster })

        let reloaded = try context.makeReloadedStore()

        try #expect(reloaded.spires.highestClearedFloor(for: spire.id.rawValue) == spire.floorCount)
        let persistedLoadout = try #require(reloaded.roster.abilityLoadouts["knight"])
        try #expect(persistedLoadout == loadout)
    }

    @Test @MainActor func `companion armor from old save unequips on reload and item survives`() throws {
        let context = try PersistenceTestContext()
        let bear = try #require(GameContent.companions.first { $0.id == "bear" })
        let leatherBase = try #require(GameContent.itemBaseType(matching: "leather_armor"))
        let armor = InventoryItem(
            id: "companion-armor",
            baseType: leatherBase,
            rarity: .basic,
            displayName: "Leather Armor",
            affixes: [],
        )
        var oldSave = PlayerSave.testSeed
        oldSave.inventory.appendUniqueItem(armor)
        oldSave.roster.equipmentLoadouts[bear.id] = EquipmentLoadout(itemIDsBySlot: [.armor: armor.id])

        let reloaded = try context.seedAndReload(oldSave)

        let companionLoadout = try #require(reloaded.roster.equipmentLoadouts[bear.id])
        try #expect(companionLoadout.itemID(for: .armor) == nil, "removed companion slot must not survive reload")
        try #expect(
            reloaded.inventory.item(matching: armor.id) != nil,
            "unequipped gear returns to inventory rather than being dropped",
        )
    }

    @Test @MainActor func `completion XP survives reload`() throws {
        let context = try PersistenceTestContext()
        let spire = try #require(GameContent.spire(id: .ironVein))
        let floor = try #require(GameContent.spireFloor(spireID: .ironVein, floor: 1))
        let chapter = try #require(GameContent.chapters.first)
        let stage = try #require(chapter.stages.first)
        let save = SaveTestSupport.makeSave(worldSeed: PlayerSave.testWorldSeed)
        let firstStore = try context.seedAndReload(save)
        var draft = firstStore.currentSave
        SpireCompletion.complete(
            floor: floor,
            hero: draft.roster.activeHero,
            companion: draft.roster.activeCompanion,
            save: &draft,
        )
        StageCompletion.complete(
            stage,
            hero: draft.roster.activeHero,
            companion: draft.roster.activeCompanion,
            in: GameContent.chapters,
            save: &draft,
        )
        let clearedXP = draft.roster.progression(for: draft.roster.activeHero).currentXP
        try firstStore.performFixtureMutation { $0 = draft }

        let reloaded = try context.makeReloadedStore()

        try #expect(reloaded.spires.isFloorCleared(1, spireID: spire.id.rawValue))
        try #expect(reloaded.journey.hasClaimedRewards(for: stage))
        try #expect(reloaded.roster.progression(for: reloaded.roster.activeHero).currentXP == clearedXP)
        try #expect(clearedXP > 0)
    }
}

/// A retired ability that must migrate in both the cloud snapshot and the disk
/// store, beside a control combatant whose same legacy ability stays legal.
private struct RetiredLoadoutMigration: Sendable, CustomTestStringConvertible {
    let combatantID: String
    let retired: AbilityLoadout
    let migrated: AbilityLoadout
    let controlID: String
    let control: AbilityLoadout
    let controlSlot: @Sendable (AbilityLoadout?) -> Ability?

    var testDescription: String {
        combatantID
    }

    static let allCases = [
        Self(
            combatantID: "library_owl",
            retired: AbilityLoadout(basic: .block, skill: .cleanse, ultimate: .sunburst),
            migrated: AbilityLoadout(basic: .rayOfFrost, skill: .cleanse, ultimate: .sunburst),
            controlID: "knight",
            control: AbilityLoadout(basic: .block, skill: .sunder, ultimate: .earthquake),
            controlSlot: { $0?.basic },
        ),
        Self(
            combatantID: "alchemist",
            retired: AbilityLoadout(basic: .kindling, skill: .manaPotion, ultimate: .combustion),
            migrated: AbilityLoadout(basic: .kindling, skill: .cinderbloom, ultimate: .combustion),
            controlID: "pixie",
            control: AbilityLoadout(basic: .pixieDust, skill: .manaPotion, ultimate: .sunburst),
            controlSlot: { $0?.skill },
        ),
        Self(
            combatantID: "pixie",
            retired: AbilityLoadout(basic: .apple, skill: .heal, ultimate: .panaceaPotion),
            migrated: AbilityLoadout(basic: .apple, skill: .cinderbloom, ultimate: .panaceaPotion),
            controlID: "druid",
            control: AbilityLoadout(basic: .maul, skill: .heal, ultimate: .earthquake),
            controlSlot: { $0?.skill },
        ),
    ]
}
