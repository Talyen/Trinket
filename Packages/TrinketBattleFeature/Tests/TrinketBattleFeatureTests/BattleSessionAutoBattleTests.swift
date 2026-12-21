import Foundation
import SwiftUI
import Testing
import TrinketContent
import TrinketContentTestSupport
import TrinketCore
import TrinketFeatureContracts
import TrinketFeatureSupport
@testable import BattleEngine
@testable import TrinketBattleFeature

@MainActor
extension BattleSessionAutoBattleTests {
    @Test func `stalled auto battle pauses without ending combat or changing remembered preference`() async throws {
        let probe = AutoBattleProbe(remember: true, stored: true)
        let session = BattleSessionTestSupport.makeConfiguredSession(
            presentationEnvironment: autoBattleEnvironment(probe: probe),
        )
        defer { session.endBattle() }
        let configuration = try #require(session.activeBattle)
        let context = try #require(session.presentationContext)
        var plays = 0
        await session.driveAutoBattle(
            input: BattleViewInput(session: session, presentation: session.presentation),
            isCardCastPacingBlocked: { false },
            isManualInteractionActive: { false },
            playCard: { _ in
                plays += 1
                guard var state = session.engineState else { return false }
                state.turnCount += 1
                session.engineState = state
                // Bound the old missing-guard failure instead of hanging the suite.
                if plays >= 40 {
                    session.isAutoBattleEnabled = false
                }
                return true
            },
        )
        #expect(plays == 30)
        #expect(!session.isAutoBattleEnabled)
        #expect(session.isShowingAutoBattlePauseNotice)
        #expect(session.outcome == nil)
        #expect(session.canAcceptBattleCommands)
        #expect(!session.hasPendingAutoEnd)
        #expect(probe.persistedValues.isEmpty)
        #expect(probe.stored)

        let card = try #require(session.hand.first(where: { session.isCardPlayable($0) }))
        #expect(session.playCard(cardID: card.id).didCommit)
        #expect(!session.isShowingAutoBattlePauseNotice)
        #expect(probe.persistedValues.isEmpty)

        session.endBattle()
        #expect(session.activate(configuration, presentation: context))
        #expect(!session.isShowingAutoBattlePauseNotice)
        #expect(session.isAutoBattleEnabled)
    }

    @Test func `retiring auto driver stops after replacement without waiting for view cancellation`() async throws {
        let session = BattleSessionTestSupport.makeConfiguredSession()
        defer { session.endBattle() }
        let configuration = try #require(session.activeBattle)
        let context = try #require(session.presentationContext)
        let input = BattleViewInput(session: session, presentation: session.presentation)
        var blocked = true
        var checkedGate = false
        var played = false
        var finished = false
        session.isAutoBattleEnabled = true
        // Let the observing task run while the driver waits on the main actor.
        session.autoBattleRetryDelay = .milliseconds(5)
        let driver = Task { @MainActor in
            await session.driveAutoBattle(
                input: input,
                isCardCastPacingBlocked: {
                    checkedGate = true
                    return blocked
                },
                isManualInteractionActive: { false },
                playCard: { _ in
                    played = true
                    session.isAutoBattleEnabled = false
                    return true
                },
            )
            finished = true
        }
        defer { driver.cancel() }
        try #require(try await BattleSessionTestSupport.waitUntil { checkedGate })

        session.endBattle()
        #expect(session.activate(configuration, presentation: context))
        session.isAutoBattleEnabled = true
        blocked = false
        try #require(try await BattleSessionTestSupport.waitUntil { finished })
        await driver.value
        #expect(!played)
        #expect(session.isAutoBattleEnabled)
    }

    @Test func `auto battle rotates equally ranked cards instead of repeatedly choosing the leftmost`() async throws {
        let session = BattleSessionTestSupport.makeConfiguredSession()
        defer { session.endBattle() }
        var state = try #require(session.engineState)
        state.hand = BattleHand()
        let ability = Ability(id: "equal", name: "Equal", tier: .basic, directDamage: 1)
        let first = BattleCardCombatEngine.deal(ability, owner: .hero, context: &state)
        _ = BattleCardCombatEngine.deal(ability, owner: .hero, context: &state)
        let third = BattleCardCombatEngine.deal(ability, owner: .hero, context: &state)
        session.engineState = state
        session.installSimulationPresentation()
        session.isAutoBattleEnabled = true
        var played: [Int] = []
        await session.driveAutoBattle(
            input: BattleViewInput(session: session, presentation: session.presentation),
            isCardCastPacingBlocked: { false },
            isManualInteractionActive: { false },
            playCard: { card in
                let result = session.playCard(cardID: card.id)
                guard result.didCommit else {
                    session.isAutoBattleEnabled = false
                    return false
                }
                played.append(card.id)
                if played.count == 2 {
                    session.isAutoBattleEnabled = false
                }
                return true
            },
        )
        #expect(played == [first.id, third.id])
    }

    @Test func `auto battle waits until the preceding tap cast completes`() async throws {
        let session = BattleSessionTestSupport.makeConfiguredSession()
        defer { session.endBattle() }
        let casts = BattleCastPresentationState()
        defer { casts.reset() }
        // Both driver waits can outlast the real stuck-cast timer on a busy runner.
        // Keep cleanup outside the test window so only the synthetic clock opens the gate.
        casts.stuckResetDelayOverride = 120
        let start = Date.now
        let card = try #require(session.hand.first)
        casts.append(CardActivationRequest.restingRequest(
            for: card, index: 0, cardCount: session.hand.count,
            handFrame: BattleHandLayout.frame(in: CGSize(width: 375, height: 667)),
            startedAt: start,
        ))
        var clock = start.addingTimeInterval(BattleMotion.autoBattleCardInterval - 0.01)
        var gateChecked = false
        var didCommit = false
        session.isAutoBattleEnabled = true
        session.autoBattleRetryDelay = .milliseconds(5)
        let driver = Task { @MainActor in
            await session.driveAutoBattle(
                input: BattleViewInput(session: session, presentation: session.presentation),
                isCardCastPacingBlocked: {
                    gateChecked = true
                    return casts.blocksAutoBattle(at: clock)
                },
                isManualInteractionActive: { false },
                playCard: { card in
                    didCommit = session.playCard(cardID: card.id).didCommit
                    session.isAutoBattleEnabled = false
                    return didCommit
                },
            )
        }
        defer { driver.cancel() }
        try #require(try await BattleSessionTestSupport.waitUntil { gateChecked })
        #expect(!didCommit)
        clock = start.addingTimeInterval(BattleMotion.autoBattleCardInterval + 0.01)
        try #require(try await BattleSessionTestSupport.waitUntil { didCommit })
        await driver.value
        #expect(casts.request != nil)
    }

    @Test func `fast Auto halves only its own departure and pacing interval`() {
        let casts = BattleCastPresentationState()
        defer { casts.reset() }
        let start = Date.now
        var request = CardActivationRequest(
            startedAt: start, artworkName: nil, center: .zero, size: .zero,
            rotation: 0, verticalTilt: 0, scale: 1, keywords: [.physical],
        )
        let halfway = start.addingTimeInterval(0.5)
        #expect(request.progress(at: halfway) == 0.5)
        request.isFastAutoPlay = true
        casts.append(request)
        #expect(request.progress(at: halfway) == 1)
        #expect(casts.blocksAutoBattle(at: start.addingTimeInterval(0.49)))
        #expect(!casts.blocksAutoBattle(at: halfway))
    }

    @Test func `suspending a cast preserves its remaining autoplay pacing wait`() {
        let casts = BattleCastPresentationState()
        defer { casts.reset() }
        let start = Date.now
        casts.append(CardActivationRequest(
            startedAt: start, artworkName: nil, center: .zero, size: .zero,
            rotation: 0, verticalTilt: 0, scale: 1, keywords: [.physical],
        ))
        casts.setSuspended(true, at: start.addingTimeInterval(0.4))
        #expect(casts.blocksAutoBattle(at: start.addingTimeInterval(10)))
        casts.setSuspended(false, at: start.addingTimeInterval(10))
        #expect(casts.blocksAutoBattle(at: start.addingTimeInterval(10 + BattleMotion.autoBattleCardInterval - 0.41)))
        #expect(!casts.blocksAutoBattle(at: start.addingTimeInterval(10 + BattleMotion.autoBattleCardInterval - 0.39)))
        #expect(casts.request != nil)
    }
}

@MainActor
struct BattleSessionAutoBattleTests {
    @Test func `auto battle waits for manual interaction started during cast`() async throws {
        let session = BattleSessionTestSupport.makeConfiguredSession()
        defer { session.endBattle() }
        var isInteracting = false
        var castChecks = 0
        var playedDuringInteraction = false
        var didPlay = false
        session.isAutoBattleEnabled = true
        session.autoBattleRetryDelay = .milliseconds(5)
        let driver = Task { @MainActor in
            await session.driveAutoBattle(
                input: BattleViewInput(session: session, presentation: session.presentation),
                isCardCastPacingBlocked: {
                    castChecks += 1
                    if castChecks == 1 {
                        isInteracting = true
                        return true
                    }
                    return false
                },
                isManualInteractionActive: { isInteracting },
                playCard: { _ in
                    playedDuringInteraction = isInteracting
                    didPlay = true
                    session.isAutoBattleEnabled = false
                    return true
                },
            )
        }
        defer { driver.cancel() }
        try #require(try await BattleSessionTestSupport.waitUntil { castChecks >= 2 || didPlay })
        #expect(!didPlay)
        isInteracting = false
        try #require(try await BattleSessionTestSupport.waitUntil { didPlay })
        await driver.value
        #expect(!playedDuringInteraction)
    }

    @Test func `auto battle plays cards in greedy order until disabled`() async throws {
        let session = BattleSessionTestSupport.makeConfiguredSession()
        let expectedCardIDs = try BattleSessionTestSupport.greedyPlaySequence(from: session)
        var playedCardIDs: [Int] = []

        await BattleSessionTestSupport.driveAutoBattleUntilStopped(session: session) { card in
            let resolution = session.playCard(cardID: card.id)
            guard resolution.didCommit else { return false }
            playedCardIDs.append(card.id)
            if playedCardIDs.count == expectedCardIDs.count {
                session.isAutoBattleEnabled = false
            }
            return true
        }

        #expect(playedCardIDs == expectedCardIDs)
    }

    @Test func `auto battle retries after A rejected play instead of stopping`() async throws {
        let session = BattleSessionTestSupport.makeConfiguredSession()
        let expectedCardIDs = try BattleSessionTestSupport.greedyPlaySequence(from: session)
        var playAttempts = 0
        var playedCardIDs: [Int] = []

        await BattleSessionTestSupport.driveAutoBattleUntilStopped(session: session) { card in
            playAttempts += 1
            if playAttempts == 1 {
                return false
            }
            let resolution = session.playCard(cardID: card.id)
            guard resolution.didCommit else { return false }
            playedCardIDs.append(card.id)
            if playedCardIDs.count == expectedCardIDs.count {
                session.isAutoBattleEnabled = false
            }
            return true
        }

        #expect(playAttempts > expectedCardIDs.count)
        #expect(playedCardIDs == expectedCardIDs)
    }

    private enum ResumeGate {
        case manualInteraction
        case cardCast
    }

    @Test(arguments: [ResumeGate.manualInteraction, .cardCast])
    private func `auto battle resumes after gate clears`(gate: ResumeGate) async {
        let session = BattleSessionTestSupport.makeConfiguredSession()
        var remainingBlocks = 3
        var playedCardIDs: [Int] = []

        let playCard: @MainActor (BattleCard) async -> Bool = { card in
            let resolution = session.playCard(cardID: card.id)
            guard resolution.didCommit else { return false }
            playedCardIDs.append(card.id)
            session.isAutoBattleEnabled = false
            return true
        }

        switch gate {
        case .manualInteraction:
            await BattleSessionTestSupport.driveAutoBattleUntilStopped(
                session: session,
                isManualInteractionActive: {
                    guard remainingBlocks > 0 else { return false }
                    remainingBlocks -= 1
                    return true
                },
                playCard: playCard,
            )
        case .cardCast:
            await BattleSessionTestSupport.driveAutoBattleUntilStopped(
                session: session,
                isCardCastPacingBlocked: {
                    guard remainingBlocks > 0 else { return false }
                    remainingBlocks -= 1
                    return true
                },
                playCard: playCard,
            )
        }

        #expect(!playedCardIDs.isEmpty)
        #expect(remainingBlocks == 0)
    }

    @Test func `auto battle does not play while ability overlay is open after cast wait`() async throws {
        let session = BattleSessionTestSupport.makeConfiguredSession()
        defer { session.endBattle() }
        var remainingCastBlocks = 2
        var castCleared = false
        var playedCardIDs: [Int] = []

        session.isAutoBattleEnabled = true
        session.autoBattleRetryDelay = .milliseconds(5)
        let driver = Task { @MainActor in
            await session.driveAutoBattle(
                input: BattleViewInput(session: session, presentation: session.presentation),
                isCardCastPacingBlocked: {
                    guard remainingCastBlocks > 0 else {
                        castCleared = true
                        return false
                    }
                    remainingCastBlocks -= 1
                    session.overlayAbilityDetail = .slash
                    return true
                },
                isManualInteractionActive: { false },
                playCard: { card in
                    let resolution = session.playCard(cardID: card.id)
                    guard resolution.didCommit else { return false }
                    playedCardIDs.append(card.id)
                    session.isAutoBattleEnabled = false
                    return true
                },
            )
        }
        defer { driver.cancel() }

        try #require(try await BattleSessionTestSupport.waitUntil {
            castCleared && session.overlayAbilityDetail != nil
        })
        #expect(playedCardIDs.isEmpty)

        session.overlayAbilityDetail = nil
        try #require(try await BattleSessionTestSupport.waitUntil { !playedCardIDs.isEmpty })
        _ = await driver.result
    }

    @Test func `auto battle does not play during sustained manual interaction`() async throws {
        let session = BattleSessionTestSupport.makeConfiguredSession()
        defer { session.endBattle() }
        var interacting = true
        var interactionChecks = 0
        var playedCardIDs: [Int] = []

        session.isAutoBattleEnabled = true
        session.autoBattleRetryDelay = .milliseconds(5)
        let driver = Task { @MainActor in
            await session.driveAutoBattle(
                input: BattleViewInput(session: session, presentation: session.presentation),
                isCardCastPacingBlocked: { false },
                isManualInteractionActive: {
                    interactionChecks += 1
                    return interacting
                },
                playCard: { card in
                    let resolution = session.playCard(cardID: card.id)
                    guard resolution.didCommit else { return false }
                    playedCardIDs.append(card.id)
                    session.isAutoBattleEnabled = false
                    return true
                },
            )
        }
        defer { driver.cancel() }

        try #require(try await BattleSessionTestSupport.waitUntil { interactionChecks > 0 })
        #expect(playedCardIDs.isEmpty)

        interacting = false
        try #require(try await BattleSessionTestSupport.waitUntil { !playedCardIDs.isEmpty })
        _ = await driver.result
    }

    @Test func `resizing hides stale cast geometry without releasing auto pacing`() {
        let casts = BattleCastPresentationState()
        let startedAt = Date.now
        casts.append(CardActivationRequest(
            startedAt: startedAt,
            artworkName: nil,
            center: CGPoint(x: 200, y: 600),
            size: CGSize(width: 168, height: 224),
            rotation: 0,
            verticalTilt: 0,
            scale: 1,
            keywords: [.physical],
        ))
        let requestID = casts.request?.id

        casts.hideStaleGeometry()

        #expect(casts.request?.id == requestID)
        #expect(casts.request?.isVisible == false)
        #expect(casts.blocksAutoBattle(at: startedAt))
        #expect(!casts.blocksAutoBattle(at: startedAt.addingTimeInterval(BattleMotion.autoBattleCardInterval)))
        casts.reset()
    }

    @Test func `auto battle resumes after stuck cast request clears`() async {
        let session = BattleSessionTestSupport.makeConfiguredSession()
        let castPresentation = BattleCastPresentationState()
        castPresentation.stuckResetDelayOverride = 0.02
        castPresentation.append(
            CardActivationRequest(
                artworkName: nil,
                center: .zero,
                size: .zero,
                rotation: 0,
                verticalTilt: 0,
                scale: 1,
                keywords: [.physical],
            ),
        )
        var playedCardIDs: [Int] = []

        session.isAutoBattleEnabled = true
        await session.driveAutoBattle(
            input: BattleViewInput(session: session, presentation: session.presentation),
            isCardCastPacingBlocked: { castPresentation.request != nil },
            isManualInteractionActive: { false },
            playCard: { card in
                let resolution = session.playCard(cardID: card.id)
                guard resolution.didCommit else { return false }
                playedCardIDs.append(card.id)
                session.isAutoBattleEnabled = false
                return true
            },
        )

        #expect(castPresentation.request == nil)
        #expect(!playedCardIDs.isEmpty)
    }

    @Test func `auto battle continues after an ultimate`() async throws {
        let session = BattleSessionTestSupport.makeConfiguredSession(
            hero: CombatantFixtures.combatant(
                id: "knight",
                role: .hero,
                abilities: [.slash, .fireball, .avatarOfJustice],
            ),
            enemy: CombatantFixtures.combatant(
                id: "enemy",
                role: .enemy,
                maxHealth: 500,
                actionIntervalTurns: CombatantFixtures.passiveTurnInterval,
                abilities: [],
            ),
        )
        let now = Date()
        let ultimate = try #require(
            BattleSessionTestSupport.drawUntilPlayable(
                Ability.avatarOfJustice.id,
                on: session,
                at: now,
            ),
        )
        _ = session.playCard(cardID: ultimate.id, at: now)
        #expect(session.canEndTurn)

        defer { session.endBattle() }
        var playedAfterUltimate = 0
        session.isAutoBattleEnabled = true
        session.autoBattleRetryDelay = .milliseconds(5)
        let driver = Task { @MainActor in
            await session.driveAutoBattle(
                input: BattleViewInput(session: session, presentation: session.presentation),
                isCardCastPacingBlocked: { false },
                isManualInteractionActive: { false },
                playCard: { card in
                    let resolution = session.playCard(cardID: card.id)
                    guard resolution.didCommit else { return false }
                    playedAfterUltimate += 1
                    session.isAutoBattleEnabled = false
                    return true
                },
            )
        }
        defer { driver.cancel() }

        try #require(try await BattleSessionTestSupport.waitUntil(timeout: .milliseconds(300)) {
            playedAfterUltimate > 0
        })
        _ = await driver.result
    }

    @Test func `auto battle resets off on new battle when remember is off`() throws {
        let probe = AutoBattleProbe(remember: false, stored: false)
        let session = BattleSessionTestSupport.makeConfiguredSession(
            presentationEnvironment: autoBattleEnvironment(probe: probe),
        )
        let firstConfiguration = try #require(session.activeBattle)

        session.isAutoBattleEnabled = true
        #expect(session.isAutoBattleEnabled)
        #expect(probe.persistedValues.isEmpty)

        session.endBattle()
        let (nextConfiguration, _) = BattleRunConfigurationTestSupport.make(
            rngSeed: CombatantFixtures.deterministicBattleSeedVariant(1),
            party: (firstConfiguration.hero.combatant, firstConfiguration.companion.combatant, firstConfiguration.enemy),
        )
        #expect(session.activate(nextConfiguration))

        #expect(!session.isAutoBattleEnabled)
        #expect(probe.persistedValues.isEmpty)
    }

    @Test func `cycling Auto remembers fast mode and then turns off`() {
        let probe = AutoBattleProbe(remember: true, stored: false)
        let environment = autoBattleEnvironment(probe: probe)
        let session = BattleSessionTestSupport.makeConfiguredSession(presentationEnvironment: environment)
        defer { session.endBattle() }
        session.autoBattleMode = session.autoBattleMode.next
        #expect(session.autoBattleMode == .normal)
        session.autoBattleMode = session.autoBattleMode.next
        #expect(BattleSession.preferredAutoBattleMode(from: environment) == .fast)
        session.autoBattleMode = session.autoBattleMode.next
        #expect(!session.isAutoBattleEnabled)
        #expect(BattleSession.preferredAutoBattleMode(from: environment) == .off)
    }

    @Test func `auto battle restores and persists when remember is on`() {
        let probe = AutoBattleProbe(remember: true, stored: true)
        let session = BattleSessionTestSupport.makeConfiguredSession(
            presentationEnvironment: autoBattleEnvironment(probe: probe),
        )
        #expect(session.isAutoBattleEnabled)

        session.isAutoBattleEnabled = false
        #expect(probe.persistedValues == [false])
        #expect(!probe.stored)

        session.isAutoBattleEnabled = true
        #expect(probe.persistedValues == [false, true])

        session.endBattle()
        let party = BattlePartyFixtures.quickWinParty(enemyMaxHealth: 100)
        let (nextConfiguration, _) = BattleRunConfigurationTestSupport.make(
            rngSeed: CombatantFixtures.deterministicBattleSeedVariant(2),
            party: party,
        )
        #expect(session.activate(nextConfiguration))
        #expect(session.isAutoBattleEnabled)
    }
}

@MainActor
private final class AutoBattleProbe {
    var remember: Bool
    var fast = false
    var stored: Bool
    var persistedValues: [Bool] = []

    init(remember: Bool, stored: Bool) {
        self.remember = remember
        self.stored = stored
    }
}

@MainActor
private func autoBattleEnvironment(probe: AutoBattleProbe) -> BattlePresentationDependencies {
    BattlePresentationDependencies(
        playSFX: { _ in },
        warmSFX: { _, _ in },
        hapticsEnabled: { false },
        rememberAutoBattlePreference: { probe.remember },
        fastAutoBattle: { probe.fast },
        setFastAutoBattle: { probe.fast = $0 },
        autoBattleEnabled: { probe.stored },
        setAutoBattleEnabled: { value in
            probe.stored = value
            probe.persistedValues.append(value)
        },
    )
}
