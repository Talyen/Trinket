import Testing
import TrinketContentTestSupport
import TrinketCore
@testable import BattleEngine
@testable import TrinketContent

extension BattleTurnEngineTests {
    @Test(arguments: [false, true])
    func `ice wraith reduces damage from frozen party members`(frozen: Bool) throws {
        var context = try enemyTraitContext("ice_wraith")
        let actor = context.hero
        if frozen {
            context.insertEffect(.controlMeter(.freeze, 10, 10), to: actor, sourceID: context.enemy.id, remainingTurns: 1)
        }

        let outcome = context.resolveTestDamage(5, keyword: .poison, options: .periodic)

        #expect(outcome.healthLost == (frozen ? 4 : 5))
    }

    @Test(arguments: [Keyword.burn, .physical])
    func `unquenchable flame bypasses flat and percentage defenses only with burn`(keyword: Keyword) throws {
        var defenses = CombatModifierProfile(damageTakenReduction: [.burn: 0.5, .physical: 0.5], damageTakenFlat: [.burn: 2, .physical: 2])
        defenses.triggers.passiveMitigationFlat = 2
        let enemyProfile = CombatModifierProfile.withTriggers { $0.burnIgnoresBlockAndMitigation = true }
        var context = try enemyTraitContext("pyromancer", heroModifiers: defenses, enemyModifiers: enemyProfile)

        let outcome = context.resolveTestDamage(
            10,
            from: .enemy,
            to: .hero,
            keyword: keyword,
            options: .attack(accuracy: .unavoidable, abilityCriticalChanceBonus: -1),
        )

        #expect(outcome.healthLost == (keyword == .burn ? 10 : 2))
    }

    @Test(arguments: [Ability.sunder, .smite])
    func `enemy offensive effects affect the selected party member`(ability: Ability) throws {
        var context = try enemyTraitContext("skeleton")
        let enemy = context.enemy
        let target = context.hero
        DefensePoolEngine.set(20, on: target, in: &context)
        DefensePoolEngine.set(8, on: enemy, in: &context)

        let events = context.recordingEvents { context in await BattleTurnEngine.performAction(
            ability: ability, actor: enemy, abilityTarget: target, context: &context,
        ) }

        #expect(DefensePoolEngine.blockPoints(in: context.roster.enemy.activeEffects) == 8)
        #expect(events.contains {
            ($0.effectKind == .shieldHalved || $0.effectKind == .purgeApplied) && $0.targetID == target.id
        })
    }

    @Test func `enemy poison dagger resolves one poison hit on its original target`() throws {
        var context = try enemyTraitContext("plague_doctor")
        let enemy = context.enemy
        context.roster.mutateRuntime(for: context.companion) { $0.currentHealth = 39 }
        let target = BattleActionContext(actor: enemy, in: context).selectedTarget

        let events = context.recordingEvents { context in await BattleTurnEngine.performAction(
            ability: .poisonDagger, actor: enemy, abilityTarget: target, context: &context,
        ) }

        let hits = events.filter { $0.kind == .abilityDamage }
        #expect(hits.map(\.keyword) == [.poison])
        #expect(hits.allSatisfy { $0.targetID == target.id })
        #expect(context.roster.companion.currentHealth == 39)
        #expect(!context.roster.hasAffliction(.poison, on: enemy))
    }

    @Test func `cleric holy damage restores its own health`() throws {
        var context = try enemyTraitContext("cleric")
        let enemy = context.enemy
        context.roster.mutateRuntime(for: enemy) { $0.currentHealth = 5 }

        _ = context.resolveTestDamage(
            2,
            from: .enemy,
            to: .hero,
            keyword: .holy,
            options: DamageOperation.attack(accuracy: .unavoidable, abilityCriticalChanceBonus: -1),
        )

        #expect(context.roster.enemy.currentHealth == 6)
        #expect(context.roster.hero.currentHealth == 38)
        #expect(context.roster.companion.currentHealth == 30)
    }

    @Test(arguments: [Keyword.holy, .stun])
    func `paladin gains block from its damage`(keyword: Keyword) throws {
        var context = try enemyTraitContext("paladin")
        _ = context.resolveTestDamage(
            2,
            from: .enemy,
            to: .hero,
            keyword: keyword,
            options: DamageOperation.attack(accuracy: .unavoidable, abilityCriticalChanceBonus: -1),
        )

        #expect(DefensePoolEngine.blockPoints(in: context.roster.enemy.activeEffects) == 1)
    }

    @Test func `zealot holy damage strengthens its next attack`() throws {
        var context = try enemyTraitContext("zealot")
        let target = context.hero
        let options = DamageOperation.attack(accuracy: .unavoidable, abilityCriticalChanceBonus: -1)
        _ = context.resolveTestDamage(2, from: .enemy, to: .hero, keyword: .holy, options: options)

        let healthBefore = context.roster.health(for: target)
        _ = context.resolveTestDamage(2, from: .enemy, to: .hero, options: options)

        #expect(healthBefore - context.roster.health(for: target) == 3)
        #expect(context.roster.enemy.talents.pending.nextAttackHolyBonus == 0)
    }

    @Test func `yeti gains block for each party member frozen`() throws {
        var context = try enemyTraitContext("yeti")
        for target in [context.hero, context.companion] {
            _ = context.chargeTestControl(100, keyword: .freeze, to: target, sourceActorID: context.enemy.id, applyFightPacing: false)
        }

        #expect(DefensePoolEngine.blockPoints(in: context.roster.enemy.activeEffects) == 2)
        #expect(context.roster.hasPendingActionSkip(for: context.hero, keyword: .freeze))
        #expect(context.roster.hasPendingActionSkip(for: context.companion, keyword: .freeze))
    }

    @Test func `banshee deals bonus damage to A stunned party member`() throws {
        var context = try enemyTraitContext("banshee")
        let target = context.hero
        context.insertEffect(
            .controlMeter(.stun, 10, 10), to: target, sourceID: context.enemy.id, remainingTurns: 1,
        )

        let outcome = context.resolveTestDamage(
            2,
            from: .enemy,
            to: .hero,
            options: DamageOperation.attack(accuracy: .unavoidable, abilityCriticalChanceBonus: -1),
        )

        #expect(outcome.healthLost == 3)
    }

    @Test func `trait thorns skips zero-rounded reflection`() {
        var battle = BattleStateTestFactory.makeBattle(
            enemyModifiers: .withTriggers { $0.thornsPercent = 0.1 },
            dealOpeningHand: false, appliesFightPacing: false,
        )
        let heroHealthBefore = battle.roster.hero.currentHealth
        let outcome = battle.recordingResult { context in context.resolveTestDamage(
            1,
            options: DamageOperation.attack(tier: .basic, scaling: .flat, accuracy: .unavoidable, abilityCriticalChanceBonus: -1),
        ) }
        #expect(outcome.value.healthLost == 1)
        #expect(!outcome.events.contains { $0.effectKind == .thornsTriggered })
        #expect(battle.roster.hero.currentHealth == heroHealthBefore)
    }

    @Test(arguments: [false, true], [0, 1, 2])
    func `trait and stored Thorns report the actual retaliation`(stored: Bool, block: Int) {
        var battle = BattleStateTestFactory.makeBattle(
            enemyModifiers: .withTriggers { $0.thornsPercent = stored ? 0 : 0.5 },
            dealOpeningHand: false, appliesFightPacing: false,
        )
        if stored {
            battle.insertEffect(.thorns(2), to: battle.enemy, sourceID: battle.enemy.id, remainingTurns: 0)
        }
        DefensePoolEngine.set(block, on: battle.hero, in: &battle)
        let heroHealth = battle.roster.hero.currentHealth
        let result = battle.recordingResult { context in context.resolveTestDamage(
            4, options: .attack(tier: .basic, scaling: .flat, accuracy: .unavoidable, abilityCriticalChanceBonus: -1),
        ) }
        let retaliation = result.events.filter { $0.effectKind == .thornsTriggered }
        if block == 2 {
            #expect(retaliation.isEmpty)
        } else {
            #expect(retaliation.count == 1)
            #expect(retaliation.first?.amount == 2 - block)
            #expect(retaliation.first?.actorID == battle.enemy.id)
            #expect(retaliation.first?.targetID == battle.hero.id)
        }
        #expect(heroHealth - battle.roster.hero.currentHealth == 2 - block)
        #expect(battle.roster.enemy.activeEffects.contains { $0.effect.kind == .thorns } == false)
    }

    @Test func `ambush applies only once through a composed build`() throws {
        var context = try enemyTraitContext("bandit")
        let target = context.hero
        let options = DamageOperation.attack(tier: .basic, scaling: .flat, accuracy: .unavoidable, abilityCriticalChanceBonus: -1)
        for expectedDamage in [4, 2] {
            let healthBefore = context.health(of: target)
            _ = context.resolveTestDamage(2, from: .enemy, to: .hero, options: options)
            #expect(healthBefore - context.health(of: target) == expectedDamage)
        }
    }

    @Test func `ambush doubling and hidden fangs bleed each fire on the opening attack`() throws {
        var context = try enemyTraitContext("bandit", enemyModifiers: .withTriggers {
            $0.firstHitDoubleDamage = true
            $0.firstAttackBleedBonus = 2
        })
        let options = DamageOperation.attack(tier: .basic, scaling: .flat, accuracy: .unavoidable, abilityCriticalChanceBonus: -1)
        let healthBefore = context.health(of: context.hero)
        _ = context.resolveTestDamage(2, from: .enemy, to: .hero, options: options)
        // Ambush doubles the 2 damage to 4 and Hidden Fangs adds 2 Bleed damage.
        #expect(healthBefore - context.health(of: context.hero) == 6)
        #expect(context.roster.enemy.hasTriggeredFirstHitBonus)
        #expect(context.roster.enemy.hasTriggeredFirstAttackBleedBonus)
        #expect(context.roster.hasAffliction(.bleed, on: context.hero))
        let healthMid = context.health(of: context.hero)
        _ = context.resolveTestDamage(2, from: .enemy, to: .hero, options: options)
        #expect(healthMid - context.health(of: context.hero) == 2)
    }

    @Test func `searing body retaliates while cold shocked remains a separate weakness`() throws {
        var context = try enemyTraitContext("fire_elemental")
        let hero = context.hero
        _ = context.resolveTestDamage(1, options: .attack(accuracy: .unavoidable, abilityCriticalChanceBonus: -1))
        #expect(context.roster.hasAffliction(.burn, on: hero))
        #expect(context.enemyModifiers.damageTakenVulnerability[.freeze] == 0.30)
    }

    @Test(arguments: [false, true])
    func `searing body responds to attacks rather than ongoing damage`(attack: Bool) throws {
        var context = try enemyTraitContext("fire_elemental")
        _ = context.resolveTestDamage(
            1,
            keyword: .bleed,
            options: attack ? .attack(scaling: .flat, accuracy: .unavoidable, abilityCriticalChanceBonus: -1) : .periodic,
        )
        #expect(context.roster.hasAffliction(.burn, on: context.hero) == attack)
    }

    @Test(arguments: [Keyword.burn, .physical])
    func `unquenchable flame bypasses Verdant Shelter only for Burn`(keyword: Keyword) throws {
        var context = try enemyTraitContext(
            "pyromancer",
            heroModifiers: CombatantTalentCatalog.profile(for: ["druid_health_t4_1"]),
            enemyModifiers: .withTriggers { $0.burnIgnoresBlockAndMitigation = true },
        )
        context.insertEffect(.thorns(2), to: context.hero, sourceID: context.hero.id, remainingTurns: 0)
        let result = context.resolveTestDamage(
            20,
            from: .enemy,
            to: .hero,
            keyword: keyword,
            options: .attack(scaling: .flat, accuracy: .unavoidable, abilityCriticalChanceBonus: -1),
        )
        #expect(result.healthLost == (keyword == .burn ? 20 : 16))
    }

    @Test(arguments: [Keyword.burn, .physical])
    func `unquenchable flame bypasses Aetherial Armor and preserves unused protection`(keyword: Keyword) throws {
        let fixtures = UniqueCollectionTests()
        var context = try fixtures.battle(
            [],
            owner: .companion,
            extra: CombatantTalentCatalog.profile(for: ["frost_whelp_mana_t2_2"]),
            enemyExtra: .init(triggers: CombatTraitTriggers { $0.burnIgnoresBlockAndMitigation = true }),
        )
        context.roster.companion.currentMana = 1
        context.roster.companion.talents.pending.nextIncomingDamageMultiplier = PreparedTalentBonus(value: 0.5)
        let result = context.resolveTestDamage(
            20,
            from: .enemy,
            to: .companion,
            keyword: keyword,
            options: .attack(scaling: .flat, accuracy: .unavoidable, abilityCriticalChanceBonus: -1),
        )
        #expect(result.healthLost == (keyword == .burn ? 20 : 8))
        #expect((context.roster.companion.talents.pending.nextIncomingDamageMultiplier != nil) == (keyword == .burn))
    }

    @Test func `enemy feedback names Watchful Guard and Restoring Light`() throws {
        var guardContext = try enemyTraitContext("living_armor")
        let guardEnemy = guardContext.enemy
        let blockEvents = guardContext.recordingEvents { context in await CombatTriggerEngine.turnBlock(for: guardEnemy, in: &context) }
        #expect(blockEvents.contains { $0.abilityName == "Watchful Guard" && $0.targetID == guardEnemy.id })
        var context = try enemyTraitContext("cleric")
        let enemy = context.enemy
        context.roster.mutateRuntime(for: enemy) { $0.currentHealth = 5 }
        let outcome = context.recordingResult { context in context.resolveTestDamage(
            2,
            from: .enemy,
            to: .hero,
            keyword: .holy,
            options: .attack(accuracy: .unavoidable, abilityCriticalChanceBonus: -1),
        ) }
        #expect(outcome.events.contains { $0.abilityName == "Restoring Light" && $0.targetID == enemy.id })
    }

    @Test(arguments: ["the_frostwarden", "the_iron_bear", "the_blight_treant", "the_forge_golem",
                      "the_blood_countess", "the_seraph", "the_stone_titan"])
    func `split boss auras keep their every other round cadence`(enemyID: String) throws {
        var context = try enemyTraitContext(enemyID)
        let enemy = context.enemy
        let traitName = try #require([
            "the_frostwarden": "Winter’s Grasp", "the_iron_bear": "Thunderous Tremor",
            "the_blight_treant": "Blighted Pulse", "the_forge_golem": "Furnace Pulse",
            "the_blood_countess": "Crimson Pulse", "the_seraph": "Radiant Judgment",
            "the_stone_titan": "Seismic Pulse",
        ][enemyID])
        for turn in 1 ... 4 {
            context.turnCount = turn
            let heroHealth = context.health(of: context.hero)
            let companionHealth = context.health(of: context.companion)
            let events = context.recordingEvents { state in
                await EnemyTraitEngine.turnFreeze(for: enemy, context: &state)
                await EnemyTraitEngine.turnRandomDamageAllEnemies(for: enemy, context: &state)
            }
            let pulseDamage = enemyID == "the_blight_treant" || enemyID == "the_seraph" ? 2 : 1
            let expectedDamage = turn.isMultiple(of: 2) ? pulseDamage : 0
            #expect(heroHealth - context.health(of: context.hero) == expectedDamage)
            #expect(companionHealth - context.health(of: context.companion) == expectedDamage)
            let hits = events.filter { $0.kind == .abilityDamage }
            let targets = expectedDamage > 0 ? [context.hero, context.companion] : []
            #expect(hits.map(\.targetID) == targets.map(\.id))
            #expect(hits.allSatisfy { $0.amount == expectedDamage && $0.actorID == enemy.id && $0.abilityName == traitName })
        }
    }

    @Test(arguments: [0, 1])
    func `crimson pulse leaves ongoing bleed on both party members`(block: Int) throws {
        var context = try enemyTraitContext("the_blood_countess")
        let targets = [context.hero, context.companion]
        let healthBefore = targets.map { context.health(of: $0) }
        for target in targets {
            DefensePoolEngine.set(block, on: target, in: &context)
        }
        context.turnCount = 2

        let pulseEvents = context.recordingEvents { state in
            await EnemyTraitEngine.turnRandomDamageAllEnemies(for: state.enemy, context: &state)
        }
        #expect(pulseEvents.count(where: { $0.kind == .abilityDamage }) == (block == 0 ? 2 : 0))
        if block > 0 {
            #expect(pulseEvents.count(where: { $0.effectKind == .shieldAbsorbed }) == 2)
        }

        for (index, target) in targets.enumerated() {
            #expect(healthBefore[index] - context.health(of: target) == 1 - block)
            let bleed = try #require(context.activeEffects(of: target).first { $0.effect.isBleed })
            #expect(bleed.effect.potency == 1)
            #expect(bleed.sourceActorID == context.enemy.id)
            let beforeTick = context.health(of: target)
            let tickEvents = context.recordingEvents { state in
                await EffectHandlers.advanceTurn(bleed, on: target, in: &state)
            }
            #expect(beforeTick - context.health(of: target) == 1)
            #expect(tickEvents.count(where: { $0.kind == .status && $0.amount == 1 && $0.targetID == target.id }) == 1)
            #expect(!tickEvents.contains { $0.kind == .abilityDamage })
        }
    }

    @Test(arguments: [Keyword.burn, .poison], [0, 2, 4])
    func `decaying pulses attach only their actual health damage`(keyword: Keyword, block: Int) {
        let profile = CombatModifierProfile(
            damageDealtBonus: [keyword: 5],
            triggers: CombatTraitTriggers {
                $0.turnRandomDamageAllEnemiesKeywordA = keyword
                $0.turnRandomDamageAllEnemiesKeywordB = keyword
                $0.turnRandomDamageAllEnemiesAmount = 4
                $0.turnRandomDamageAllEnemiesInterval = 2
            },
        )
        var context = BattleStateTestFactory.makeBattle(enemyModifiers: profile, dealOpeningHand: false, appliesFightPacing: false)
        context.turnCount = 2
        let targets = [context.hero, context.companion]
        let healthBefore = targets.map { context.health(of: $0) }
        for target in targets {
            DefensePoolEngine.set(block, on: target, in: &context)
        }

        CombatExecutor.run { await EnemyTraitEngine.turnRandomDamageAllEnemies(for: context.enemy, context: &context) }

        for (index, target) in targets.enumerated() {
            #expect(healthBefore[index] - context.health(of: target) == 4 - block)
            let active = context.activeEffects(of: target).first { $0.keyword == keyword }
            #expect(active?.effect.potency ?? 0 == 4 - block)
            if block == 4 {
                #expect(active == nil)
            }
        }
    }

    @Test func `giant spider venomous strikes applies poison on skill attack hits`() throws {
        var context = try enemyTraitContext("giant_spider")
        let enemy = context.enemy
        let target = context.hero
        let skillAttack = Ability(id: "spider-skill", name: "Venom Strike", tier: .skill, directDamage: 5, damageKeyword: .physical)
        BattleTurnEngine.performAction(ability: skillAttack, actor: enemy, abilityTarget: target, context: &context)
        #expect(context.roster.hasAffliction(.poison, on: target))
    }

    @Test func `mimic opening bleed reports its actual health damage once`() throws {
        var context = try enemyTraitContext("mimic")
        let initialHealth = context.health(of: context.hero)
        let events = context.performTestAction(.fangs, from: .enemy, to: .hero)
        let direct = events.filter { $0.kind == .abilityDamage && $0.actorID == context.enemy.id }
            .reduce(0) { $0 + $1.amount }
        let bonus = events.filter { $0.kind == .status && $0.abilityName == "Hidden Fangs" }
        #expect(bonus.count == 1)
        #expect(bonus.first?.amount == 2)
        #expect(initialHealth - context.health(of: context.hero) == direct + bonus.reduce(0) { $0 + $1.amount })
        let next = context.performTestAction(.fangs, from: .enemy, to: .hero)
        #expect(!next.contains { $0.abilityName == "Hidden Fangs" })
    }

    @Test(arguments: [false, true])
    func `winter wolf reports Chilling Strikes health damage`(blocked: Bool) throws {
        let modifiers = CombatModifierProfile.withTriggers {
            $0.basicAttackFreezeBuildup = 1
            $0.criticalChanceBonus = -1
        }
        var context = try enemyTraitContext("winter_wolf", enemyModifiers: modifiers)
        if blocked {
            DefensePoolEngine.set(10, on: context.hero, in: &context)
        }
        let initialHealth = context.health(of: context.hero)
        let attack = Ability(id: "wolf-hit", name: "Bite", tier: .basic, directDamage: 1, damageKeyword: .physical)

        let events = context.performTestAction(attack, from: .enemy, to: .hero)

        let freeze = events.filter { $0.kind == .abilityDamage && $0.abilityName == "Chilling Strikes" }
        #expect(freeze.count == (blocked ? 0 : 1))
        if let hit = freeze.first {
            #expect(hit.amount == 1)
            #expect(hit.keyword == .freeze)
            #expect(hit.actorID == context.enemy.id)
            #expect(hit.targetID == context.hero.id)
        }
        let reportedDamage = events.filter { $0.kind == .abilityDamage && $0.targetID == context.hero.id }
            .reduce(0) { $0 + $1.amount }
        #expect(initialHealth - context.health(of: context.hero) == reportedDamage)
    }

    private func enemyTraitContext(
        _ enemyID: String,
        heroModifiers: CombatModifierProfile = .zero,
        enemyModifiers: CombatModifierProfile? = nil,
    ) throws -> BattleState {
        let definition = try #require(GameContent.enemy(matching: enemyID))
        let build = CombatBuildResolver.build(enemy: definition)
        return BattleStateTestFactory.makeMinimalBattle(
            hero: CombatantFixtures.passiveHero(maxHealth: 50),
            companion: CombatantFixtures.passiveCompanion(maxHealth: 50),
            enemy: build.combatant,
            heroHealth: 40,
            companionHealth: 30,
            heroModifiers: heroModifiers,
            enemyModifiers: enemyModifiers ?? build.modifiers, appliesFightPacing: false,
        )
    }
}
