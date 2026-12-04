import Testing
import TrinketContent
import TrinketContentTestSupport
import TrinketCore
@testable import BattleEngine

struct BattleConditionEvaluatorTests {
    @Test(arguments: [
        (5, 2, true, false),
        (6, 3, false, false),
        (Int.max, Int.max / 2, true, false),
        (Int.max, Int.max / 2 + 1, false, true),
    ])
    func `half Health conditions preserve odd and saturated boundaries`(
        maximum: Int, health: Int, below: Bool, above: Bool,
    ) {
        var battle = BattleStateTestFactory.makeBattleWithAbilities(heroMaxHealth: maximum, appliesFightPacing: true)
        battle.roster.mutateRuntime(for: battle.hero) { $0.currentHealth = health }
        #expect(BattleConditionEvaluator.isMet(.allyBelowHalfHealth, actor: battle.hero, in: battle) == below)
        #expect(HealthThreshold.isAboveHalf(health, maximum: maximum) == above)
    }

    @Test(arguments: [Effect.nextBurnBonus(1), .onHitDamage(.burn, 3)])
    func `burn buffs do not satisfy burning conditions`(buff: Effect) {
        var battle = BattleStateTestFactory.makeBattleWithAbilities(appliesFightPacing: true)
        battle.seedActiveEffects([
            ActiveEffect(id: 1, effect: buff, remainingTurns: 0),
        ], for: battle.enemy)
        #expect(!BattleConditionEvaluator.isMet(.enemyBurning, actor: battle.hero, in: battle))
        #expect(BattleConditionEvaluator.isMet(.enemyNotBurning, actor: battle.hero, in: battle))
        #expect(!battle.roster.hasAffliction(.burn, on: battle.enemy))
        #expect(!DamageTargetStatus(for: battle.enemy, in: battle).isBurning)
        battle.insertEffect(.burn(1), to: battle.enemy, sourceID: battle.hero.id, remainingTurns: 0)
        #expect(BattleConditionEvaluator.isMet(.enemyBurning, actor: battle.hero, in: battle))
    }

    @Test(arguments: [BattleParticipant.hero, .companion])
    func `most debuffed ally skips defeated member`(defeated: BattleParticipant) throws {
        var battle = BattleStateTestFactory.makeBattle()
        let fallen = battle.roster[defeated].combatant
        let survivor = defeated == .hero ? battle.companion : battle.hero
        battle.roster.mutateRuntime(for: fallen) { $0.currentHealth = 0 }
        battle.seedActiveEffects([
            ActiveEffect(id: 1, effect: .poison(4), remainingTurns: 0),
            ActiveEffect(id: 2, effect: .burn(4), remainingTurns: 0),
        ], for: fallen)
        battle.seedActiveEffects([
            ActiveEffect(id: 3, effect: .poison(2), remainingTurns: 0),
        ], for: survivor)

        _ = battle.applyTestEffect(.panacea(baseHeal: 3, healPerDebuff: 2), source: survivor, target: survivor)

        try #expect(!battle.activeEffects(of: survivor).contains(where: \.effect.isRemovableDebuff))
        #expect(battle.activeEffects(of: fallen).count == 2)
    }

    @Test func `lowest health ally prefers living combatant when hero is defeated`() {
        let hero = CombatantFixtures.combatant(id: "hero", role: .hero, maxHealth: 20)
        let companion = CombatantFixtures.combatant(id: "companion", role: .companion, maxHealth: 20)
        let enemy = CombatantFixtures.combatant(id: "enemy", role: .enemy, maxHealth: 30)
        var context = BattleStateTestFactory.makeMinimalBattle(
            hero: hero,
            companion: companion,
            enemy: enemy,
            rngSeed: 0,
            appliesFightPacing: true,
        )
        context.roster.mutateRuntime(for: hero) { $0.currentHealth = 0 }
        context.roster.mutateRuntime(for: companion) { $0.currentHealth = 8 }

        let target = BattleActionContext(actor: hero, in: context).target(.lowestHealthAlly, in: context)

        #expect(target.id == companion.id)
    }

    @Test func `enemy bleeding requires active bleed stack`() {
        let hero = CombatantFixtures.combatant(id: "hero", role: .hero)
        let companion = CombatantFixtures.combatant(id: "companion", role: .companion)
        let enemy = CombatantFixtures.combatant(id: "enemy", role: .enemy)
        let expiredBleed = ActiveEffect(id: 1, effect: .bleed(2), remainingTurns: 0, sourceActorID: hero.id)
        let context = BattleStateTestFactory.makeMinimalBattle(
            hero: hero,
            companion: companion,
            enemy: enemy,
            enemyEffects: [expiredBleed],
            rngSeed: 0,
            appliesFightPacing: true,
        )

        #expect(!BattleConditionEvaluator.isMet(
            .enemyBleeding,
            actor: hero,
            in: context,
        ))
    }
}
