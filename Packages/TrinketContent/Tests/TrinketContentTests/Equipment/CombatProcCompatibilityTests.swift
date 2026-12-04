import Testing
import TrinketContentTestSupport
import TrinketCore
@testable import TrinketContent

struct CombatProcCompatibilityTests {
    @Test(arguments: [
        ("arcane", Rarity.basic, "When you Stun with no Mana, restore 1 Mana"),
        ("arcane", .astral, "When you Stun with no Mana, restore 2 Mana"),
        ("packhunters_fletching", .basic, "Your ranged Physical card attacks deal 1 more damage while your ally lives"),
    ])
    func `existing party equipment rolls use the current rule text`(id: String, rarity: Rarity, oldText: String) throws {
        let definition = try #require(GameContent.itemAffixDefinition(matching: id))
        let current = definition.power(for: rarity)
        let saved = ItemAffixPower(
            description: oldText, modifiers: current.modifiers, triggers: current.triggers, triggerRollRanges: current.triggerRollRanges,
        )
        #expect(InventoryItem.normalizedPower(saved, affixID: id) == current)
    }

    @Test(arguments: [(Rarity.basic, 1), (.astral, 1), (.astral, 2), (.astral, 3)])
    func `stored Arcane gains two Mana exactly once including improved rolls`(rarity: Rarity, roll: Int) throws {
        let oldRange: ClosedRange<Double> = rarity == .basic ? 1 ... 1 : 1 ... 2
        for range in [nil, oldRange] {
            let old = ItemAffixPower(
                description: "When you Stun with no Mana, restore \(roll) Mana",
                triggers: CombatTraitTriggers { $0.stunManaIfNone = roll },
                triggerRollRanges: range.map { [.stunManaIfNone: $0] } ?? [:],
            )
            let power = InventoryItem.migratedStoredPower(old, affixID: "arcane", rarity: rarity)
            #expect(power.triggers.stunManaIfNone == roll + 2)
            #expect(power.triggerRollRanges[.stunManaIfNone] == (rarity == .basic ? 3 ... 3 : 3 ... 4))
            #expect(power.description == "Your Stuns restore \(roll + 2) Mana to the ally missing the most")
            let reloaded = try #require(ItemAffixPowerCoding.decode(ItemAffixPowerCoding.encode([power])).first)
            #expect(InventoryItem.migratedStoredPower(reloaded, affixID: "arcane", rarity: rarity) == power)
        }
    }

    @Test(arguments: ["keen", "beacon", "beastbond", "the_returning_gale", "red_harvest", "blood_price", "infected", "denouncing"])
    func `compatibility transforms retain unrelated saved roll ranges`(id: String) throws {
        let original = ItemAffixPower(
            description: "Start combat with 3 Block.", modifiers: [.companionDamageDealt(2)],
            triggers: CombatTraitTriggers {
                $0.startBattleBlock = 3
                $0.holyDamageHealFlat = 2
            },
            triggerRollRanges: [.startBattleBlock: 3 ... 5],
        )
        let normalized = InventoryItem.normalizedPower(original, affixID: id)
        let restored = try #require(ItemAffixPowerCoding.decode(ItemAffixPowerCoding.encode([normalized])).first)
        #expect(restored.triggerRollRanges == original.triggerRollRanges)
        #expect(restored.triggers.startBattleBlock == 3)
        #expect(restored.rolledMax().triggers.startBattleBlock == 5)
    }

    @Test(arguments: [
        "spitebloom",
        "ashen_wake",
        "cauterize",
        "mortar_and_pestle",
        "beacon",
        "infected",
        "brass_censer",
        "heartshock",
        "whiplash",
        "denouncing",
    ])
    func `saved proc rolls migrate once and remain inspectable and corruptible`(id: String) throws {
        let definition = try #require(GameContent.itemAffixDefinition(matching: id))
        let old = legacyPower(for: id)
        let decoded = try ItemAffixPowerCoding.decode(ItemAffixPowerCoding.encode([old]))
        let item = try ItemFixtures.makeBareItem("ruby_ring", affixes: [definition.resolved(for: .basic)], affixPowers: decoded)
        let current = try #require(item.resolvedPower(at: 0))
        #expect(current.modifiers == old.modifiers)
        #expect(current.triggers.poisonOnThornsDamage == 0)
        #expect(current.triggers.onBurnApplyPoison == 0)
        #expect(current.triggers.onBleedDealBurnDamage == 0)
        #expect(current.triggers.healthRestoredPoisonPercent == 0)
        #expect(current.triggers.holyDamageHealFlat == 0)
        #expect(current.triggers.onBurnDealPoisonChancePercent == 0)
        #expect(current.triggers.onBleedDealBurnChancePercent == 0)
        #expect(current.triggers.onBleedApplyPoison == 0 && current.triggers.onBleedDealPoisonChancePercent == 0)
        #expect(!current.triggers.bleedPoisonOncePerTurn)
        #expect(current.triggers.dodgeDealStunFlat == 0 && current.triggers.onPurgeDealHolyDamage == 0)
        #expect(current.triggers.holyDamagePoisonFlat == 0 && current.triggers.leechStunBelowHalfHealth == 0)
        let magnitude: Double = switch id {
        case "spitebloom": Double(current.triggers.thornsDamageVsPoisonedFlat)
        case "ashen_wake": Double(current.triggers.burnDamageVsPoisonedFlat)
        case "cauterize": Double(current.triggers.bleedDamageVsBurningFlat)
        case "mortar_and_pestle": current.triggers.healthRestoredNextPoisonDamagePercent
        case "infected": Double(current.triggers.bleedDamageVsPoisonedFlat)
        case "brass_censer": Double(current.triggers.holyAttackDamageVsPoisonedFlat)
        case "heartshock": Double(current.triggers.leechHealVsStunnedBelowHalfFlat)
        case "whiplash": Double(current.triggers.dodgeNextStunAttackBonus)
        case "denouncing": Double(current.triggers.purgeNextHolyAttackBonus)
        default: Double(current.triggers.firstHolyAttackHealPerTurn)
        }
        #expect(magnitude == (id == "beacon" ? 34 : id == "mortar_and_pestle" ? 0.6 : 17))
        let migrated = try ItemFixtures.makeBareItem("ruby_ring", affixes: item.affixes, affixPowers: [current])
        #expect(migrated.resolvedPower(at: 0) == current)
        #expect(item.affixPowers == decoded)
        #expect(item.isPerfectAffix(at: 0))
        var rng = SeededRandomNumberGenerator(seed: 3)
        let corrupted = try #require(ItemCorruption.apply(kinds: [.bumpUp], to: item, using: &rng))
        let stored = try #require(corrupted.item.affixPowers?.first)
        #expect(stored != current)
        #expect(stored.triggers == current.triggers || stored.modifiers == current.modifiers)
        #expect(stored.triggers.poisonOnThornsDamage == 0 && stored.triggers.holyDamageHealFlat == 0)
        #expect(stored.triggers.healthRestoredPoisonPercent == 0 && stored.triggers.onBurnApplyPoison == 0)
        #expect(stored.triggers.onBleedDealBurnDamage == 0)
        #expect(stored.triggers.dodgeDealStunFlat == 0 && stored.triggers.onPurgeDealHolyDamage == 0)
        #expect(stored.triggers.onBleedApplyPoison == 0 && stored.triggers.onBleedDealPoisonChancePercent == 0)
        #expect(stored.triggers.holyDamagePoisonFlat == 0 && stored.triggers.leechStunBelowHalfHealth == 0)
    }

    @Test(arguments: [false, true])
    func `migration keeps the stronger legacy or current magnitude`(legacyIsStronger: Bool) {
        let old = legacyIsStronger ? 7 : 3
        let current = legacyIsStronger ? 3 : 7
        let power = ItemAffixPower(
            description: "Saved power",
            triggers: CombatTraitTriggers {
                $0.poisonOnThornsDamage = old
                $0.thornsDamageVsPoisonedFlat = current
                $0.healthRestoredPoisonPercent = Double(old) / 10
                $0.healthRestoredNextPoisonDamagePercent = Double(current) / 10
            },
        )
        let thorns = InventoryItem.normalizedPower(power, affixID: "spitebloom")
        #expect(thorns.triggers.thornsDamageVsPoisonedFlat == 7)
        #expect(thorns.triggers.poisonOnThornsDamage == 0)
        #expect(thorns.triggers.healthRestoredPoisonPercent == Double(old) / 10)
        let poison = InventoryItem.normalizedPower(power, affixID: "mortar_and_pestle")
        #expect(poison.triggers.healthRestoredNextPoisonDamagePercent == 0.7)
        #expect(poison.triggers.healthRestoredPoisonPercent == 0)
        #expect(poison.triggers.poisonOnThornsDamage == old)
    }

    @Test(arguments: ["ruby_ring", "double_axe"])
    func `Toxic Remedy describes its effective fraction after equipment scaling`(baseID: String) throws {
        let definition = try #require(GameContent.itemAffixDefinition(matching: "mortar_and_pestle"))
        let item = try ItemFixtures.makeBareItem(baseID, affixes: [definition.resolved(for: .basic)])
        let power = try #require(item.resolvedPower(at: 0))
        #expect(power.triggers.healthRestoredNextPoisonDamagePercent == 0.5 * Double(item.baseType.affixPowerMultiplier))
        #expect(power.description == (baseID == "ruby_ring"
                ? "Your next Poison attack gains bonus damage equal to half your latest healing received"
                : "Your next Poison attack gains bonus damage equal to 100% of your latest healing received"))
    }

    private func legacyPower(for id: String) -> ItemAffixPower {
        var legacy = CombatTraitTriggers()
        switch id {
        case "spitebloom": legacy.poisonOnThornsDamage = 17
        case "ashen_wake":
            legacy.onBurnApplyPoison = 17
            legacy.onBurnDealPoisonChancePercent = 0.35
        case "cauterize":
            legacy.onBleedDealBurnDamage = 17
            legacy.onBleedDealBurnChancePercent = 0.35
        case "mortar_and_pestle": legacy.healthRestoredPoisonPercent = 0.6
        case "infected":
            legacy.onBleedApplyPoison = 17
            legacy.onBleedDealPoisonChancePercent = 0.35
            legacy.bleedPoisonOncePerTurn = true
        case "brass_censer": legacy.holyDamagePoisonFlat = 17
        case "heartshock": legacy.leechStunBelowHalfHealth = 17
        case "whiplash": legacy.dodgeDealStunFlat = 17
        case "denouncing": legacy.onPurgeDealHolyDamage = 17
        default: legacy.holyDamageHealFlat = 17
        }
        return ItemAffixPower(description: "Old proc", modifiers: [.maximumHealth(7)], triggers: legacy)
    }
}
