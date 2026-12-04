import Foundation
import Testing
import TrinketContent
import TrinketCore
import TrinketDesignSystem
import TrinketFeatureContracts
import TrinketFeatureSupport
@testable import BattleEngine
@testable import TrinketBattleFeature

struct BattleFeedbackLaneTests {
    @Test(arguments: Keyword.damageTypes)
    @MainActor func `direct damage keywords always react`(keyword: Keyword) {
        let lane = BattleFeedbackLane()
        defer { lane.release() }
        lane.record([ActionEvent.fixture(1, .abilityDamage, amount: 5, keyword: keyword)])
        #expect(lane.hitReactionsByTargetID["enemy"]?.kind == .damage)
    }

    @Test @MainActor func `block and critical damage cannot be hidden by other results`() {
        let lane = BattleFeedbackLane()
        defer { lane.release() }
        let blocked = ActionEvent(
            id: 1, actionID: 1, kind: .effect(.shieldAbsorbed),
            actorName: "Hero", abilityName: "Slash", targetID: "enemy", targetName: "Enemy",
            amount: 5, keyword: .block, isFullyBlocked: true,
        )
        lane.record([blocked])
        #expect(lane.hitReactionsByTargetID["enemy"]?.kind == .block)
        lane.clear()
        lane.record([
            ActionEvent.fixture(2, .effect(.instantHeal), amount: 3, keyword: .health, actionID: 1),
            ActionEvent.fixture(3, .effect(.dodgeApplied), amount: 0, keyword: .dodge, actionID: 1),
            ActionEvent.fixture(4, .abilityDamage, amount: 3, keyword: .burn, actionID: 1),
            ActionEvent.fixture(5, .abilityDamage, amount: 9, keyword: .holy, isCritical: true, actionID: 1),
            ActionEvent.fixture(6, .effect(.thornsTriggered), amount: 2, keyword: .thorns, targetID: "hero", actionID: 1),
        ])
        #expect(lane.hitReactionsByTargetID["enemy"]?.kind == .critical)
        #expect(lane.hitReactionsByTargetID["hero"]?.kind == .damage)
    }

    @Test @MainActor func `periodic results stay quiet without suppressing matching direct damage`() {
        let lane = BattleFeedbackLane()
        defer { lane.release() }
        lane.record([ActionEvent.fixture(1, .status, amount: 2, keyword: .burn)])
        #expect(lane.hitReactionsByTargetID.isEmpty)
        lane.clear()
        lane.record([
            ActionEvent.fixture(2, .status, amount: 2, keyword: .burn, actionID: 1),
            ActionEvent.fixture(3, .abilityDamage, amount: 3, keyword: .burn, actionID: 1),
        ])
        #expect(lane.hitReactionsByTargetID["enemy"]?.kind == .damage)
        #expect(lane.activeItems.count == 2)
        #expect(lane.activeItems.contains { $0.sourceEventIDs == [2] && $0.label == .amount(-2) })
        #expect(lane.activeItems.contains { $0.sourceEventIDs == [3] && $0.label == .amount(-3) })
    }

    @Test @MainActor func `periodic critical emphasis does not upgrade an ordinary direct hit`() {
        let lane = BattleFeedbackLane()
        defer { lane.release() }
        lane.record([
            ActionEvent.fixture(1, .status, amount: 5, keyword: .burn, isCritical: true),
            ActionEvent.fixture(2, .abilityDamage, amount: 3, keyword: .burn, actionID: 1),
        ], damage: [BattleResolvedDamage(
            targetID: "enemy", keyword: .burn, impact: .landed(blocked: 0, healthLost: 3), isCritical: false,
        )])
        #expect(lane.hitReactionsByTargetID["enemy"]?.kind == .damage)
        #expect(lane.activeItems.contains { $0.sourceEventIDs == [1] && $0.isCritical })
        #expect(lane.activeItems.contains { $0.sourceEventIDs == [2] && !$0.isCritical })
    }

    @Test @MainActor func `successive feedback bursts expire automatically`() async throws {
        let lane = BattleFeedbackLane()
        defer { lane.release() }
        for id in 1 ... 2 {
            lane.record(
                [ActionEvent.fixture(id, .abilityDamage, amount: 1, actionID: 1)],
                at: Date.now.addingTimeInterval(-CombatFeedbackMotionSampler.lifetime + 0.05),
            )
            #expect(try await BattleSessionTestSupport.waitUntil {
                !lane.chipBridge.debugItemIDs.contains(id)
            })
            #expect(lane.activeItems.isEmpty)
            #expect(lane.hitReactionsByTargetID.isEmpty)
        }
        lane.record(
            [ActionEvent.fixture(3, .abilityDamage, amount: 1, actionID: 1)],
            at: Date.now.addingTimeInterval(-CombatFeedbackMotionSampler.lifetime + 0.05),
        )
        let cancelledDeadline = try #require(lane.nextPruneAt)
        lane.release()
        #expect(try await BattleSessionTestSupport.waitUntil {
            Date.now >= cancelledDeadline.addingTimeInterval(0.03)
        })
        #expect(lane.chipBridge.debugItemIDs.isEmpty)
        #expect(lane.activeItems.isEmpty)
    }

    @Test @MainActor func `repeated delivery does not replay sound and expiration preserves celebration`() {
        let lane = BattleFeedbackLane()
        defer { lane.release() }
        let start = Date(timeIntervalSince1970: 1000)
        var sounds = 0
        let environment = BattlePresentationDependencies(
            playSFX: { _ in sounds += 1 }, warmSFX: { _, _ in }, hapticsEnabled: { false },
        )
        let event = ActionEvent.fixture(1, .abilityDamage, amount: 4)
        lane.record([event], at: start, environment: environment)
        lane.record([event], at: start.addingTimeInterval(0.1), environment: environment)
        #expect(sounds == 1)
        #expect(lane.activeItems.first?.label == .amount(-4))
        lane.hitReactionsByTargetID["hero"] = CombatantHitReaction(id: -1, kind: .celebrate)
        lane.celebrateReactionExpiresAt["hero"] = start.addingTimeInterval(1.4)
        lane.pruneExpired(at: start.addingTimeInterval(1.1))
        #expect(lane.hitReactionsByTargetID["enemy"] == nil)
        #expect(lane.hitReactionsByTargetID["hero"]?.kind == .celebrate)
        lane.record([event], at: start.addingTimeInterval(1.2), environment: environment)
        #expect(sounds == 1)
        lane.clear()
        #expect(lane.activeItems.isEmpty)
        #expect(lane.celebrateReactionExpiresAt.isEmpty)
        #expect(lane.nextPruneAt == nil)
    }

    @Test @MainActor func `sound selection precedes hidden chips and separates action beats`() {
        let lane = BattleFeedbackLane()
        defer { lane.release() }
        var sounds: [[String]] = []
        let environment = BattlePresentationDependencies(
            playSFX: { sounds.append($0) }, warmSFX: { _, _ in }, hapticsEnabled: { false },
        )
        let absorbed = ActionEvent.fixture(1, .effect(.shieldAbsorbed), amount: 5, keyword: .block)
        lane.record([absorbed], environment: environment, actionGroupID: 1, damage: [
            .init(targetID: "enemy", keyword: .burn, impact: .landed(blocked: 5, healthLost: 2), isCritical: false),
        ])
        #expect(lane.activeItems.isEmpty)
        lane.record([absorbed], environment: environment, actionGroupID: 1, damage: [
            .init(targetID: "enemy", keyword: .burn, impact: .landed(blocked: 5, healthLost: 2), isCritical: false),
        ])
        lane.record([
            ActionEvent.fixture(2, .abilityDamage, amount: 3, keyword: .poison, actionID: 1),
            ActionEvent.fixture(3, .effect(.cardsDrawn), amount: 1, keyword: .mana, actionID: 1),
        ], environment: environment, actionGroupID: 2)
        lane.record([
            ActionEvent.fixture(4, .effect(.cardsDrawn), amount: 2, keyword: .mana, actionID: 1),
        ], environment: environment, actionGroupID: 3)
        #expect(sounds == [[SFXID.blockAbsorb], [SFXID.hitPiercing]])
    }
}
