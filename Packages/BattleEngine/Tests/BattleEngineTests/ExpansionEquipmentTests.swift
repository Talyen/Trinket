import Testing
import TrinketContent
import TrinketContentTestSupport
import TrinketCore
@testable import BattleEngine

struct ExpansionEquipmentTests {
    @Test(arguments: [(2, 3), (6, 6)])
    func `Mana Shield includes Mana restored by Frostscript damage`(startingMana: Int, expectedBlock: Int) throws {
        var battle = try UniqueCollectionTests().battle(["frostscript", "threefold_grace"], extra: .withTriggers {
            $0.unspentManaConvertsToBlock = true
            $0.threefoldElementalDamageManaChancePercent = 0.90
        })
        battle.roster.hero.currentMana = startingMana

        let events = battle.recordingEvents { battle in await CombatTriggerEngine.atPlayerEndTurn(in: &battle) }

        #expect(battle.mana(of: battle.hero) == startingMana + 1)
        #expect(events.contains { $0.abilityName == "Threefold Grace" && $0.amount == 1 })
        #expect(events.first { $0.abilityName == "Mana Shield" }?.amount == expectedBlock)
        #expect(DefensePoolEngine.blockPoints(in: battle.activeEffects(of: battle.hero)) == expectedBlock)
    }

    @Test func `Cold Kiln can Freeze through Block without claiming Burn damage twice`() {
        var battle = BattleTestFixtures.makeAffixBattle(
            enemyEffects: [
                ActiveEffect(id: 1, effect: .burn(8), remainingTurns: 0),
                ActiveEffect(id: 2, effect: .shield(.block, 30), remainingTurns: 0),
            ],
            modifiers: .withTriggers {
                $0.blockedFreezeAgainstBurningPercent = 0.5
                $0.burnTickOnFreeze = true
            },
        )
        let outcome = battle.resolveTestDamage(16, keyword: .freeze, options: .attack(
            tier: .basic, scaling: .flat, accuracy: .unavoidable, abilityCriticalChanceBonus: -1,
        ))
        #expect(outcome.healthLost == 0)
        #expect(battle.roster.hasControlStatus(for: battle.enemy, keyword: .freeze))
        #expect(battle.roster.enemy.activeEffects.first { $0.keyword == .burn }?.effect.potency == 4)
    }

    @Test func `a crossbow breaks Block while Thorns measure only the damage absorbed`() {
        var battle = BattleTestFixtures.makeAffixBattle(
            enemyEffects: [ActiveEffect(id: 1, effect: .shield(.block, 5), remainingTurns: 0)],
            modifiers: .withTriggers {
                $0.partnerPhysicalBlockBreakMultiplier = 2
                $0.blockedPhysicalGrantsThornsPercent = 0.5
            },
        )
        let outcome = battle.resolveTestDamage(7, keyword: .physical, options: .attack(
            tier: .basic, origin: .ordinaryCard, scaling: .flat, accuracy: .unavoidable, abilityCriticalChanceBonus: -1,
        ))
        #expect(outcome.healthLost == 4)
        #expect(BattleTestFixtures.thorns(on: battle.hero, in: battle) == 2)
    }

    @Test func `Shatterbell spends only the buildup used on the triggering hit`() {
        var battle = BattleTestFixtures.makeAffixBattle(
            enemyEffects: [ActiveEffect(id: 1, effect: .controlMeter(.freeze, 5, 8), remainingTurns: 0)],
            modifiers: .withTriggers { $0.stunConvertsFreezeBuildup = true },
        )
        let hit = battle.resolveTestDamage(2, keyword: .stun, options: .attack(
            tier: .basic, origin: .ordinaryCard, scaling: .flat, accuracy: .unavoidable, abilityCriticalChanceBonus: -1,
        ))
        #expect(hit.healthLost == 5)
        #expect(battle.roster.enemy.activeEffects.first { $0.keyword == .freeze }?.effect.controlMeterValues?.amount == 2)
    }
}

extension ExpansionEquipmentTests {
    @Test func `the Pennant moves an existing guaranteed Block card into scheduled draws`() {
        var deck = CombatDeck(abilities: [.slash, .spikedShield, .luckPotion, .heal])
        deck.prioritizeOpeningBlock(in: 2)
        #expect(deck.abilities.map(\.id) == [Ability.slash.id, Ability.luckPotion.id, Ability.spikedShield.id, Ability.heal.id])
        deck.prioritizeOpeningBlock(in: 2)
        #expect(deck.abilities.count == 4)
    }

    @Test func `Stillwater chooses the stronger retention without creating Block`() throws {
        var battle = try UniqueCollectionTests().battle(["stillwater_bastion"], extra: .withTriggers {
            $0.fullManaBlockRetentionPercent = 0.70
            $0.blockGainThornsPercent = 1
        })
        let hero = battle.hero
        for (mana, expected) in [(0, 10), (3, 13), (12, 20)] {
            battle.roster.hero.currentMana = mana
            DefensePoolEngine.set(20, on: hero, in: &battle)
            DefensePoolEngine.decayBlock(on: hero, in: &battle)
            #expect(DefensePoolEngine.blockPoints(in: battle.roster.hero.activeEffects) == expected)
            #expect(BattleTestFixtures.thorns(on: hero, in: battle) == 0)
        }
    }

    @Test func `a Gold theft readies one Holy Critical and restores Mana only for theft`() throws {
        let fixtures = UniqueCollectionTests()
        var battle = try fixtures.battle(["paid_in_full", "the_gilded_seal"])
        battle.grantGoldEvent(3, to: battle.hero, abilityName: "Gold")
        #expect(battle.roster.hero.currentMana == 0)
        battle.grantGoldEvent(3, to: battle.hero, abilityName: "Gold", isTheft: true)
        #expect(battle.roster.hero.currentMana == 1)
        #expect(battle.roster.hero.uniques.holyCriticalReady)
        let holy = Ability(id: "test-holy", name: "Holy", tier: .basic, directDamage: 4, damageKeyword: .holy)
        fixtures.block(100, owner: .enemy, in: &battle)
        _ = try fixtures.play(holy, in: &battle)
        #expect(battle.roster.hero.uniques.holyCriticalReady)
        fixtures.block(0, owner: .enemy, in: &battle)
        let events = try fixtures.play(holy, in: &battle)
        #expect(events.contains { $0.kind == .abilityDamage && $0.keyword == .holy && $0.isCritical })
        #expect(!battle.roster.hero.uniques.holyCriticalReady)
    }

    @Test(arguments: [
        (true, 0, false, 2),
        (false, 0, false, 0),
        (true, 4, false, 1),
        (true, 8, false, 0),
        (true, 4, true, 4),
        (true, 8, true, 4),
    ])
    func `the Reaper Leeches from natural Health loss while stronger Leech keeps its own rules`(
        natural: Bool, block: Int, grantsBleedLeech: Bool, expectedHeal: Int,
    ) {
        var battle = BattleTestFixtures.makeAffixBattle(heroHealth: 10, modifiers: .withTriggers {
            $0.naturalBleedLeechPercent = 0.25
            $0.leechOnBlockDamage = true
            $0.bleedDamageLeech = grantsBleedLeech
        })
        DefensePoolEngine.set(block, on: battle.enemy, in: &battle)
        let hit = battle.resolveTestDamage(8, keyword: .bleed, options: .statusTick(scaling: .resolved, natural: natural))
        #expect(hit.healthLost == 8 - block)
        #expect(battle.health(of: battle.hero) - 10 == expectedHeal)
    }

    @Test func `Last Word considers only the wearer's remaining Physical cards`() throws {
        let fixtures = UniqueCollectionTests()
        func strike(otherCardOwner: BattleParticipant) throws -> Int {
            var battle = try fixtures.battle(["last_word"])
            _ = BattleCardCombatEngine.deal(.slash, owner: otherCardOwner, context: &battle)
            let before = battle.roster.enemy.currentHealth
            _ = try fixtures.play(.slash, in: &battle)
            return before - battle.roster.enemy.currentHealth
        }
        let alongsideOwn = try strike(otherCardOwner: .hero)
        let alongsidePartner = try strike(otherCardOwner: .companion)
        #expect(alongsidePartner > alongsideOwn)
    }

    @Test func `the Lancet and Fang change stored stacks once per qualifying payment or hit`() throws {
        let fixtures = UniqueCollectionTests()
        var battle = try fixtures.battle([], extra: .withTriggers {
            $0.bleedOnPaidCardHealth = 1
            $0.cardPoisonPotencyAgainstBleed = 1
        })
        let pay = Ability(
            id: "test-health-cost", name: "Payment", tier: .basic,
            damageComponents: [DamageComponent(2, keyword: .physical, target: .actor)],
        )
        _ = try fixtures.play(pay, in: &battle)
        #expect(battle.roster.enemy.activeEffects.filter { $0.effect.kind == .bleed }.compactMap(\.effect.potency) == [1])
        let before = battle.roster.enemy.currentHealth
        let poison = Ability(id: "test-poison", name: "Poison", tier: .basic, directDamage: 4, damageKeyword: .poison)
        _ = try fixtures.play(poison, in: &battle)
        let lost = before - battle.roster.enemy.currentHealth
        #expect(lost > 0)
        #expect(battle.roster.enemy.activeEffects.first { $0.effect.kind == .poison }?.effect.potency == lost + 1)
    }
}

extension ExpansionEquipmentTests {
    @Test(arguments: [5, 40], [false, true])
    func `paired early and late fights finish with ranged or elemental equipment`(level: Int, elemental: Bool) throws {
        let build = try equippedBuild(level: level, elemental: elemental)
        var baseline = build.modifiers
        if elemental {
            #expect(baseline.triggers.burnTickOnFreeze && baseline.triggers.endTurnManaFreezePercent > 0)
            baseline.triggers.blockedFreezeAgainstBurningPercent = 0
            baseline.triggers.burnTickOnFreeze = false
            baseline.triggers.endTurnManaFreezePercent = 0
        } else {
            #expect(baseline.triggers.rangedPartnerAttackBonus > 0 && baseline.triggers.solePhysicalCardBonusPercent > 0)
            baseline.triggers.partnerPhysicalBlockBreakMultiplier = 0
            baseline.triggers.solePhysicalCardBonusPercent = 0
            baseline.triggers.rangedPartnerAttackBonus = 0
        }
        let companion = try CombatantLevelScaler.scale(combatant: #require(GameContent.companions.first), level: level)
        let foe = try #require(GameContent.enemies.first)
        let enemy = CombatBuildResolver.build(enemy: foe, level: level)
        for seed: UInt64 in [7, 91] {
            for profile in [baseline, build.modifiers] {
                var battle = BattleState(
                    hero: build.combatant, companion: companion, enemy: enemy.combatant, heroModifiers: profile,
                    enemyModifiers: enemy.modifiers, enemyFaction: foe.faction, rngSeed: seed,
                )
                var progress = AutoBattleProgress(in: battle)
                for _ in 0 ..< 500 where !battle.isBattleOver {
                    if progress.shouldPause(in: battle) || battle.turnCount >= 100 {
                        break
                    }
                    let result: BattleCommandResult = if let card = PlayPolicy.setupAware.preferredPlayableCard(in: battle) {
                        try battle.playCard(cardID: card.id, rebuildLog: false)
                    } else {
                        battle.endTurn(rebuildLog: false)
                    }
                }
                #expect(battle.isBattleOver, "level \(level), seed \(seed), elemental \(elemental)")
            }
        }
    }

    private func equippedBuild(level: Int, elemental: Bool) throws -> CombatBuild {
        let items = try elemental
            ? [
                #require(GameContent.unique(matching: "cold_kiln")),
                #require(GameContent.unique(matching: "frostscript")),
                #require(GameContent.itemTemplate(matching: "quench_tongs")),
            ]
            : [
                #require(GameContent.unique(matching: "breachcall")),
                #require(GameContent.unique(matching: "last_word")),
                #require(GameContent.itemTemplate(matching: "packhunters_fletching")),
            ]
        let slots: [ItemSlot] = elemental ? [.weapon, .armor, .trinket] : [.weapon, .secondaryWeapon, .trinket]
        let hero = try #require(GameContent.hero(matching: elemental ? "wizard" : "knight"))
        let loadout = elemental ? AbilityLoadout(basic: .rayOfFrost, skill: .fireball, ultimate: .blizzard) : AbilityLoadout(
            basic: .slash,
            skill: .sunder,
            ultimate: .earthquake,
        )
        let scaled = CombatantLevelScaler.scale(combatant: hero.withAbilityLoadout(loadout, fillsMissingSelections: false), level: level)
        var equipment = EquipmentLoadout()
        for (item, slot) in zip(items, slots) {
            equipment.equip(item, in: slot, inventory: items)
        }
        let accepted = equipment.sanitized(for: scaled, inventory: items)
        #expect(Set(accepted.itemIDsBySlot.values) == Set(items.map(\.id)))
        return CombatBuildResolver.build(combatant: scaled, equipmentLoadout: accepted, inventory: items)
    }
}

extension ExpansionEquipmentTests {
    @Test func `a prepared Frostfire spends exactly the same Burn with or without Quench Tongs`() {
        func resolve(tongs: Bool) -> (Int, [CombatReaction], Int?) {
            var battle = BattleTestFixtures.makePipelineContext(
                targetMaxHealth: 100,
                heroModifiers: .withTriggers { $0.burnTickOnFreeze = tongs },
            )
            battle.insertEffect(.burn(32), to: battle.enemy, sourceID: battle.hero.id, remainingTurns: 0)
            CombatExecutor.run { await EffectTurnEngine.advanceEffects(on: battle.enemy, context: &battle) }
            let recorded = battle.recordingResult { state in
                state.resolveTestDamage(
                    20,
                    keyword: .freeze,
                    options: .attack(scaling: .flat, accuracy: .unavoidable, abilityCriticalChanceBonus: -1),
                )
            }
            let reactions: [CombatReaction] = recorded.events.compactMap { event in
                if case let .reaction(reaction) = event.kind {
                    return reaction
                }
                return nil
            }
            return (battle.roster.enemy.currentHealth, reactions, battle.roster.enemy.activeEffects.first { $0.keyword == .burn }?.id)
        }
        let baseline = resolve(tongs: false)
        let equipped = resolve(tongs: true)
        #expect(equipped.0 == baseline.0)
        #expect(equipped.1 == [.frostfire])
        #expect(equipped.2 == nil)
    }

    @Test func `Borrowed Time credits the actual skipped Freeze to the living wearer once`() throws {
        var battle = try UniqueCollectionTests().battle(["borrowed_time"], owner: .companion)
        CombatExecutor.run {
            await ControlMeterEngine.applyMeterCharge(400, keyword: .freeze, to: battle.enemy, sourceActorID: battle.hero.id, in: &battle)
        }
        #expect(battle.roster.companion.uniques.frozenSkipMana == 0)
        CombatExecutor.run { await BattleTurnEngine.consumeActionSkip(for: battle.enemy, context: &battle) }
        #expect(battle.roster.companion.uniques.frozenSkipMana == 1)
        #expect(battle.roster.hero.uniques.frozenSkipMana == 0)
        CombatExecutor.run { await BattleCardCombatEngine.restoreManaAtPlayerTurnStart(context: &battle) }
        #expect(battle.roster.companion.currentMana == 2)
        #expect(battle.roster.companion.uniques.frozenSkipMana == 0)
    }

    @Test func `Bobbin grants a single point across multiple direct card heals`() throws {
        let fixtures = UniqueCollectionTests()
        let spell = Ability(id: "two-heals", name: "Two Heals", tier: .basic, targetedEffects: [
            TargetedEffect(.instantHeal(.health, 2), target: .actor),
            TargetedEffect(.instantHeal(.health, 2), target: .actor),
        ])
        func healed(bonus: Int) throws -> Int {
            var battle = try fixtures.battle([], extra: .withTriggers { $0.directCardHealBonus = bonus })
            battle.roster.hero.currentHealth = 50
            _ = try fixtures.play(spell, in: &battle)
            return battle.roster.hero.currentHealth - 50
        }
        let normal = try healed(bonus: 0)
        let withBobbin = try healed(bonus: 1)
        #expect(withBobbin == normal + 1)
    }

    @Test func `Bobbin preserves its bonus for Sunburst's injured Companion`() throws {
        let fixtures = UniqueCollectionTests()
        var battle = try fixtures.battle([], owner: .companion, extra: .withTriggers { $0.directCardHealBonus = 1 })
        battle.roster.companion.currentHealth = 50

        let events = try fixtures.play(.sunburst, owner: .companion, in: &battle)

        #expect(battle.roster.hero.currentHealth == battle.roster.hero.maxHealth)
        #expect(battle.roster.companion.currentHealth == 54)
        #expect(events.contains { $0.effectKind == .instantHeal && $0.targetID == battle.companion.id && $0.amount == 4 })
    }
}

extension ExpansionEquipmentTests {
    @Test func `stored Bleed and Thorns increase only the matching attack type`() throws {
        let fixtures = UniqueCollectionTests()
        var battle = try fixtures.battle(["blood_channel", "venombriar"])
        battle.insertEffect(.bleed(8), to: battle.enemy, sourceID: battle.hero.id, remainingTurns: 2)
        battle.insertEffect(.thorns(12), to: battle.hero, sourceID: battle.hero.id, remainingTurns: 0)
        let physical = try fixtures.play(fixtures.attack(.physical), in: &battle)
        let poison = try fixtures.play(fixtures.attack(.poison), in: &battle)
        #expect(physical.first { $0.kind == .abilityDamage && $0.keyword == .physical }?.amount == 12)
        #expect(poison.first { $0.kind == .abilityDamage && $0.keyword == .poison }?.amount == 13)
    }

    @Test func `the Slipper's Dodge follows the living wearer's current Mana`() throws {
        var battle = try UniqueCollectionTests().battle([], owner: .companion, extra: .withTriggers {
            $0.manaHeldDodgeChance = 0.10
        })
        let chance = DamagePipeline.dodgeChance(for: battle.companion, attackerID: battle.enemy.id, in: battle)
        battle.roster.companion.currentMana = 1
        let withMana = DamagePipeline.dodgeChance(for: battle.companion, attackerID: battle.enemy.id, in: battle)
        #expect(abs(withMana - chance - 0.10) < 0.00001)
        #expect(DamagePipeline.dodgeChance(for: battle.hero, attackerID: battle.enemy.id, in: battle) == chance)
    }
}

extension ExpansionEquipmentTests {
    @Test func `Hungering Ruby uses pre-hit health and a guaranteed source of Leech`() throws {
        let fixtures = UniqueCollectionTests()
        func strike(health: Int, leech: Bool) throws -> Int {
            var battle = try fixtures.battle(["blood_hunger"])
            battle.roster.hero.currentHealth = health
            return battle.resolveTestDamage(8, keyword: .physical, options: .attack(
                tier: .basic, scaling: .flat, accuracy: .unavoidable, abilityCriticalChanceBonus: -1, abilityHasLeech: leech,
            )).healthLost
        }
        let lowWithLeech = try strike(health: 99, leech: true)
        let halfWithLeech = try strike(health: 100, leech: true)
        let lowWithoutLeech = try strike(health: 99, leech: false)
        #expect(lowWithLeech == 10)
        #expect(halfWithLeech == 8)
        #expect(lowWithoutLeech == 8)
    }

    @Test func `the Pilgrim's Vow cleanses only when a full-health wearer deals Holy damage`() throws {
        let fixtures = UniqueCollectionTests()
        var battle = try fixtures.battle(["the_pilgrims_vow"], owner: .companion)
        let holy = fixtures.attack(.holy)
        battle.insertEffect(.burn(6), to: battle.companion, sourceID: battle.enemy.id, remainingTurns: 0)
        battle.roster.companion.currentHealth -= 1
        _ = try fixtures.play(holy, owner: .companion, in: &battle)
        #expect(battle.roster.hasAffliction(.burn, on: battle.companion))
        battle.roster.companion.currentHealth = battle.roster.companion.maxHealth
        fixtures.block(40, owner: .enemy, in: &battle)
        _ = try fixtures.play(holy, owner: .companion, in: &battle)
        #expect(battle.roster.hasAffliction(.burn, on: battle.companion))
        fixtures.block(0, owner: .enemy, in: &battle)
        _ = try fixtures.play(holy, owner: .companion, in: &battle)
        #expect(!battle.roster.hasAffliction(.burn, on: battle.companion))
    }
}
