import Foundation
import Testing
import TrinketContent
import TrinketContentTestSupport
import TrinketCore
@testable import BattleEngine

struct EncounterModifierCombatTests {
    @Test func `battle log localizes encounter modifier names`() throws {
        let ids = ["shieldedArrival", "sunderedGuard", "unbindingStrike"]
        let definitions = try ids.map { try #require(NodeModifierCatalog.modifier(id: NodeModifierID($0))) }
        let modifiers = NodeModifierEffects.combining(definitions).combatModifiers
        var battle = BattleStateTestFactory.makeBattle(
            enemy: CombatantFixtures.passiveEnemy(),
            enemyModifiers: CombatModifierProfile(modifiers: modifiers),
            dealOpeningHand: false,
        )
        var events = battle.events
        DefensePoolEngine.set(6, on: battle.hero, in: &battle)
        events += battle.recordingEvents { context in
            _ = await context.resolveDamage(DamageRequest(
                amount: 1, target: context.hero, keyword: .physical, sourceActorID: context.enemy.id,
                options: .attack(scaling: .flat, accuracy: .unavoidable),
            ))
        }
        let german = Locale(identifier: "de")
        let lines = BattleLogProjection.entries(from: events).map { $0.localizedText(locale: german) }
        for definition in definitions {
            let translated = ContentCopy.localized(definition.title, locale: german)
            #expect(translated != definition.title)
            #expect(lines.contains { $0.contains(translated) })
        }
    }

    @Test func `shielded arrival grants enemy block before play`() {
        let battle = BattleStateTestFactory.makeBattle(
            enemy: CombatantFixtures.passiveEnemy(),
            enemyModifiers: CombatModifierProfile(modifiers: [.startBattleBlock(6)]),
            dealOpeningHand: false,
        )
        #expect(DefensePoolEngine.blockPoints(in: battle.activeEffects(of: battle.enemy)) == 6)
        #expect(battle.events.contains { $0.effectKind == .shieldApplied && $0.abilityName == "Shielded Arrival" })
    }

    @Test func `enemy attack leeches health damage but effects do not`() {
        var enemy = CombatModifierProfile(modifiers: [.attackLeechPercent(0.5)])
        enemy.triggers.criticalChanceBonus = -1
        let hero = CombatModifierProfile.withTriggers { $0.dodgeChanceBonus = -1 }
        var battle = BattleTestFixtures.makePipelineContext(heroModifiers: hero, enemyModifiers: enemy, appliesFightPacing: false)
        _ = battle.resolveTestDamage(10, options: .attack(scaling: .flat))
        let enemyBefore = battle.health(of: battle.enemy)

        let attack = battle.resolveTestDamage(8, from: .enemy, to: .hero, options: .attack(scaling: .flat))
        #expect(attack.healthLost > 0)
        #expect(battle.health(of: battle.enemy) == enemyBefore + CombatRounding.scaled(attack.healthLost, multiplier: 0.5))

        let afterAttack = battle.health(of: battle.enemy)
        _ = battle.resolveTestDamage(4, from: .enemy, to: .hero, options: .effect(scaling: .flat))
        #expect(battle.health(of: battle.enemy) == afterAttack)
    }

    @Test func `landed enemy attacks strip block before damage`() {
        let hero = CombatModifierProfile.withTriggers { $0.dodgeChanceBonus = -1 }
        let enemy = CombatModifierProfile(modifiers: [.attackBlockRemoval(2)])
        var battle = BattleTestFixtures.makePipelineContext(heroModifiers: hero, enemyModifiers: enemy, appliesFightPacing: false)
        DefensePoolEngine.set(6, on: battle.hero, in: &battle)
        let outcome = battle.recordingResult { context in context.resolveTestDamage(
            5,
            from: .enemy,
            to: .hero,
            options: .attack(scaling: .flat),
        ) }
        #expect(outcome.value.healthLost == 1)
        #expect(DefensePoolEngine.blockPoints(in: battle.activeEffects(of: battle.hero)) == 0)
        #expect(outcome.events.contains { $0.effectKind == .blockStripped && $0.amount == 2 })
    }

    @Test func `landed enemy attacks purge one surviving buff`() {
        let hero = CombatModifierProfile.withTriggers { $0.dodgeChanceBonus = -1 }
        let enemy = CombatModifierProfile(modifiers: [.attackPurgeCount(1)])
        var battle = BattleTestFixtures.makePipelineContext(heroModifiers: hero, enemyModifiers: enemy, appliesFightPacing: false)
        DefensePoolEngine.set(10, on: battle.hero, in: &battle)
        let outcome = battle.recordingResult { context in context.resolveTestDamage(
            2,
            from: .enemy,
            to: .hero,
            options: .attack(scaling: .flat),
        ) }
        #expect(outcome.value.healthLost == 0)
        #expect(DefensePoolEngine.blockPoints(in: battle.activeEffects(of: battle.hero)) == 0)
        #expect(outcome.events.contains { $0.effectKind == .purgeApplied && $0.abilityName == "Unbinding Strike" })
    }

    @Test func `landed enemy attack still purges when retaliation defeats its source`() {
        var companion = CombatantTalentCatalog.profile(for: ["frost_whelp_freeze_t1_2"])
        companion.triggers.onDamageFreezeRetaliationChancePercent = 1
        var battle = BattleTestFixtures.makePipelineContext(
            targetMaxHealth: 4,
            companionModifiers: companion,
            enemyModifiers: CombatModifierProfile(modifiers: [.attackPurgeCount(1)]), appliesFightPacing: false,
        )
        battle.seedActiveEffects([ActiveEffect(id: 1, effect: .thorns(3), remainingTurns: 2)], for: battle.companion)
        let outcome = battle.recordingResult { context in context.resolveTestDamage(
            4,
            from: .enemy,
            to: .companion,
            options: .attack(scaling: .flat, accuracy: .unavoidable),
        ) }
        #expect(battle.health(of: battle.enemy) == 0)
        #expect(outcome.events.contains { $0.effectKind == .purgeApplied && $0.abilityName == "Unbinding Strike" })
        #expect(!battle.activeEffects(of: battle.companion).contains { $0.effect == .thorns(3) })
    }

    @Test(arguments: Keyword.damageTypes)
    func `typed ward halves damage`(keyword: Keyword) {
        var hero = CombatModifierProfile()
        hero.triggers.criticalChanceBonus = -1
        var battle = BattleTestFixtures.makePipelineContext(
            heroModifiers: hero,
            enemyModifiers: CombatModifierProfile(modifiers: [.damageTakenPercent(keyword, 0.5)]), appliesFightPacing: false,
        )
        let outcome = battle.resolveTestDamage(8, keyword: keyword, options: .attack(scaling: .flat))
        #expect(outcome.healthLost == 4)
    }

    @Test(arguments: [Keyword.burn, .poison, .bleed])
    func `typed ward halves periodic damage`(keyword: Keyword) {
        var battle = BattleTestFixtures.makePipelineContext(
            enemyModifiers: CombatModifierProfile(modifiers: [.damageTakenPercent(keyword, 0.5)]), appliesFightPacing: false,
        )
        let outcome = battle.resolveTestDamage(8, keyword: keyword, options: .periodic)
        #expect(outcome.healthLost == 4)
    }
}
