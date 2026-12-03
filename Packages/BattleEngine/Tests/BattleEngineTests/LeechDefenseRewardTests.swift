import Testing
import TrinketContent
import TrinketCore
@testable import BattleEngine

struct LeechDefenseRewardTests {
    @Test(arguments: [false, true])
    func `Hollow Frame prevents Vitality Infusion on a Leech Critical Hit`(immune: Bool) throws {
        let skeleton = try #require(GameContent.enemy(matching: "skeleton"))
        var enemy = CombatBuildResolver.build(enemy: skeleton).modifiers
        enemy.triggers.cannotBeLeeched = immune
        var battle = BattleTestFixtures.makePipelineContext(
            companionModifiers: CombatantTalentCatalog.profile(for: ["panther_leech_t2_1"]),
            enemyModifiers: enemy, appliesFightPacing: false,
        )

        let result = battle.resolveTestDamage(
            4,
            from: .companion,
            options: .attack(accuracy: .unavoidable, guaranteedCritical: true, abilityHasLeech: true),
        )

        #expect(result.healthLost > 0)
        #expect(DefensePoolEngine.blockPoints(in: battle.activeEffects(of: battle.hero)) == (immune ? 0 : 4))
    }

    @Test func `Armor Pierce recognizes Emberdrinker Leech before Block absorption`() {
        var profile = CombatantTalentCatalog.profile(for: ["warlock_leech_t1_2", "warlock_leech_t4_1"])
        profile.triggers.criticalChanceBonus = -1
        var battle = BattleTestFixtures.makePipelineContext(
            targetEffects: [ActiveEffect(id: 1, effect: .shield(.block, 8), remainingTurns: 0)],
            heroModifiers: profile, appliesFightPacing: false,
        )
        battle.roster.hero.currentHealth = 1
        let ability = Ability(
            id: "burn-strike", name: "Burn Strike", tier: .basic,
            damageComponents: [DamageComponent(8, keyword: .burn)],
            criticalChanceBonus: -1,
        )
        let events = battle.performTestAction(ability)
        let hit = events.first { $0.kind == .abilityDamage && $0.targetID == battle.enemy.id }
        #expect(hit?.amount == 4)
        #expect(DefensePoolEngine.blockPoints(in: battle.activeEffects(of: battle.enemy)) == 4)
    }

    @Test func `Vitality Infusion recognizes Scarfeast even when healing is prevented`() {
        var profile = CombatantTalentCatalog.profile(for: ["panther_leech_t2_1"])
        profile.triggers.physicalAttackLeechBelowHalfHealth = true
        var battle = BattleTestFixtures.makePipelineContext(companionModifiers: profile, appliesFightPacing: false)
        battle.roster.companion.currentHealth = 5
        battle.insertEffect(.healingReductionPercent(1, 2), to: battle.companion, sourceID: battle.enemy.id, remainingTurns: 2)
        let result = battle.resolveTestDamage(4, from: .companion, options: .attack(accuracy: .unavoidable, guaranteedCritical: true))
        #expect(result.healthLost == 8)
        #expect(battle.health(of: battle.companion) == 5)
        #expect(DefensePoolEngine.blockPoints(in: battle.activeEffects(of: battle.hero)) == 4)
    }

    @Test func `Vitality Infusion does not reward a fully blocked Leech Critical Hit`() {
        var battle = BattleTestFixtures.makePipelineContext(
            targetEffects: [ActiveEffect(id: 1, effect: .shield(.block, 20), remainingTurns: 0)],
            companionModifiers: CombatantTalentCatalog.profile(for: ["panther_leech_t2_1"]), appliesFightPacing: false,
        )
        let result = battle.resolveTestDamage(
            4,
            from: .companion,
            options: .attack(accuracy: .unavoidable, guaranteedCritical: true, abilityHasLeech: true),
        )
        #expect(result.healthLost == 0)
        #expect(DefensePoolEngine.blockPoints(in: battle.activeEffects(of: battle.hero)) == 0)
    }
}
