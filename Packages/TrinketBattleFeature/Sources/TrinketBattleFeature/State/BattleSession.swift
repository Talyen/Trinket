import BattleEngine
import Foundation
import Observation
import TrinketContent
import TrinketCore
import TrinketDesignSystem
import TrinketFeatureContracts
import TrinketFeatureSupport

enum AutoBattleMode {
    case off, normal, fast

    var next: Self {
        switch self {
        case .off: .normal
        case .normal: .fast
        case .fast: .off
        }
    }
}

enum BattleCardPlayResolution: Equatable {
    case rejected
    case committed

    var didCommit: Bool {
        self == .committed
    }
}

@MainActor
final class CancellableGeneration {
    var generation = 0
    var task: Task<Void, Never>?

    deinit {
        task?.cancel()
    }

    var hasPendingTask: Bool {
        task != nil
    }

    func invalidate() {
        generation &+= 1
        task?.cancel()
        task = nil
    }

    func claim() -> Int {
        invalidate()
        return generation
    }

    func finish(generation: Int) {
        if self.generation == generation {
            task = nil
        }
    }

    func isCurrent(_ generation: Int) -> Bool {
        self.generation == generation
    }
}

/// Configuration, reward context and simulation are installed and retired together.
/// Engine commands mutate the owned state without publishing a new run identity.
@MainActor
final class ActiveBattleSimulation {
    let configuration: BattleRunConfiguration
    let presentation: BattlePresentationContext?
    var state: BattleState

    init(configuration: BattleRunConfiguration, presentation: BattlePresentationContext?, state: BattleState) {
        self.configuration = configuration
        self.presentation = presentation
        self.state = state
    }
}

@MainActor
@Observable
public final class BattleSession: BattleRuntime {
    let feedback = BattleFeedbackLane()
    let cardCues = BattleCardCueState()
    var cardPlayback: BattleCardPlaybackState {
        presentation.cardPlayback
    }

    // State whose last change nothing later corrects stores before notifying. iOS 27 SwiftUI
    // can redraw synchronously inside a will-change notification and keep the old value.
    @ObservationIgnored private var storedSpectacle: BattleSpectacleState = .init()
    public internal(set) var spectacle: BattleSpectacleState {
        get {
            access(keyPath: \.spectacle)
            return storedSpectacle
        }
        set {
            storedSpectacle = newValue
            withMutation(keyPath: \.spectacle) {}
        }
    }

    @ObservationIgnored
    let dependencies: BattlePresentationDependencies
    public var isAutoBattleEnabled: Bool {
        get { autoBattleMode != .off }
        set {
            if newValue != isAutoBattleEnabled {
                autoBattleMode = newValue ? .normal : .off
            }
        }
    }

    var autoBattleMode: AutoBattleMode {
        didSet {
            guard oldValue != autoBattleMode else { return }
            if isAutoBattleEnabled {
                isShowingAutoBattlePauseNotice = false
            }
            guard !isShowingAutoBattlePauseNotice else { return }
            guard dependencies.rememberAutoBattlePreference() else { return }
            dependencies.setAutoBattleEnabled(isAutoBattleEnabled)
            dependencies.setFastAutoBattle(autoBattleMode == .fast)
        }
    }

    var isShowingAutoBattlePauseNotice = false

    public var overlayCombatantDetail: CombatantCardDetail? {
        didSet {
            overlayPresentationChanged(wasPresented: oldValue != nil, isPresented: overlayCombatantDetail != nil)
        }
    }

    public var overlayAbilityDetail: Ability? {
        didSet {
            overlayPresentationChanged(wasPresented: oldValue != nil, isPresented: overlayAbilityDetail != nil)
        }
    }

    public var isShowingBattleLog = false {
        didSet {
            overlayPresentationChanged(wasPresented: oldValue, isPresented: isShowingBattleLog)
        }
    }

    @ObservationIgnored private var storedSimulation: ActiveBattleSimulation?
    var activeSimulation: ActiveBattleSimulation? {
        get {
            access(keyPath: \.activeSimulation)
            return storedSimulation
        }
        set {
            storedSimulation = newValue
            withMutation(keyPath: \.activeSimulation) {}
        }
    }

    public var activeBattle: BattleRunConfiguration? {
        activeSimulation?.configuration
    }

    public var presentationContext: BattlePresentationContext? {
        activeSimulation?.presentation
    }

    public var lifecyclePhase: BattleLifecyclePhase {
        if activeBattle != nil {
            return .active
        }
        return preparedPreview.configurations.isEmpty ? .idle : .prepared
    }

    var engineState: BattleState? {
        get { activeSimulation?.state }
        set {
            if let newValue {
                activeSimulation?.state = newValue
            }
        }
    }

    var preparedPreview = BattlePreparedPreview.empty
    public internal(set) var preparedBattlePresentationRevision = 0
    @ObservationIgnored
    var preparationGeneration = 0

    @ObservationIgnored private var storedPresentation: BattlePresentationState = .init()
    var presentation: BattlePresentationState {
        get {
            access(keyPath: \.presentation)
            return storedPresentation
        }
        set {
            storedPresentation = newValue
            withMutation(keyPath: \.presentation) {}
        }
    }

    @ObservationIgnored
    weak var progression: (any BattleProgressionDelegate)?
    @ObservationIgnored
    var hasConnectedProgression = false
    enum RuntimeTransition: Equatable {
        case idle, installing(endRequested: Bool), ending
    }

    @ObservationIgnored private var storedRuntimeTransition: RuntimeTransition = .idle
    /// Observed so a redraw during installation is followed by one that sees commands enabled.
    var runtimeTransition: RuntimeTransition {
        get {
            access(keyPath: \.runtimeTransition)
            return storedRuntimeTransition
        }
        set {
            storedRuntimeTransition = newValue
            withMutation(keyPath: \.runtimeTransition) {}
        }
    }

    var isInstallingBattle: Bool {
        if case .installing = runtimeTransition {
            true
        } else {
            false
        }
    }

    @ObservationIgnored
    var deliveredClaimedVictoryConfigurationID: UUID?

    var autoBattleRetryDelay: Duration = .milliseconds(50)
    let autoEndTurnDelay: Duration
    @ObservationIgnored
    var autoEnd = CancellableGeneration()
    @ObservationIgnored
    var transitionTask = CancellableGeneration()
    @ObservationIgnored private var storedCommandState: BattleCommandState = .init()
    var commandState: BattleCommandState {
        get {
            access(keyPath: \.commandState)
            return storedCommandState
        }
        set {
            storedCommandState = newValue
            withMutation(keyPath: \.commandState) {}
        }
    }

    @ObservationIgnored
    var artworkPreparation = BattleArtworkPreparation()

    public var isDealingOpeningHand: Bool {
        commandState.phase == .opening
    }

    var hasPendingAutoEnd: Bool {
        autoEnd.hasPendingTask
    }

    public var isSuspendedForScenePhase: Bool {
        commandState.isSuspended
    }

    @ObservationIgnored
    var outcomePresentationDelayOverride: Duration?

    @ObservationIgnored
    var partyCelebrateDelayOverride: Duration?

    public init(
        autoEndTurnDelay: TimeInterval = 0.4,

        outcomePresentationDelayOverride: TimeInterval? = nil,
        partyCelebrateDelayOverride: TimeInterval? = nil,
        presentationEnvironment: BattlePresentationDependencies = .silent,
    ) {
        self.autoEndTurnDelay = .seconds(autoEndTurnDelay)
        self.outcomePresentationDelayOverride = outcomePresentationDelayOverride.map { .seconds($0) }
        self.partyCelebrateDelayOverride = partyCelebrateDelayOverride.map { .seconds($0) }
        dependencies = presentationEnvironment
        autoBattleMode = Self.preferredAutoBattleMode(
            from: presentationEnvironment,
        )
    }

    static func preferredAutoBattleMode(
        from dependencies: BattlePresentationDependencies,
    ) -> AutoBattleMode {
        guard dependencies.rememberAutoBattlePreference(), dependencies.autoBattleEnabled() else { return .off }
        return dependencies.fastAutoBattle() ? .fast : .normal
    }

    var retreatProgress: BattleDefeatProgress?

    var outcome: BattleSimulationOutcome? {
        if retreatProgress != nil {
            return .defeat
        }
        guard let engineState else { return nil }
        return BattleSimulationOutcome.resolve(
            isPartyDefeated: engineState.isPartyDefeated,
            isEnemyDefeated: engineState.isEnemyDefeated,
        )
    }

    var hand: [BattleCard] {
        presentation.hand
    }

    var hasBlockingOverlay: Bool {
        isShowingBattleLog || overlayCombatantDetail != nil || overlayAbilityDetail != nil
    }

    private func overlayPresentationChanged(wasPresented: Bool, isPresented: Bool) {
        guard wasPresented != isPresented else { return }
        guard !hasBlockingOverlay else {
            cancelPendingAutoEnd()
            return
        }
        scheduleAutoEndIfNeeded()
    }

    var canAcceptBattleCommands: Bool {
        runtimeTransition == .idle && commandState.acceptsCommands && activeBattle != nil
            && engineState?.phase == .playerTurn && !(engineState?.isBattleOver ?? true)
            && spectacle.outcomePresentation == .battle
            && !hasBlockingOverlay
    }

    var canInteractWithHand: Bool {
        activeBattle != nil && !isSuspendedForScenePhase
            && !spectacle.outcomePresentation.isOutcomePresented
            && !hasBlockingOverlay
            && (canAcceptBattleCommands || commandState.phase == .outcome)
    }

    var canEndTurn: Bool {
        canAcceptBattleCommands
    }

    var hasActiveSimulation: Bool {
        engineState != nil
    }

    var canRetreat: Bool {
        canAcceptBattleCommands
    }

    var hapticsEnabled: Bool {
        dependencies.hapticsEnabled()
    }

    func playPresentationSFX(_ id: String) {
        dependencies.playSFX([id])
    }

    var hasPlayableCard: Bool {
        hand.contains { isCardPlayable($0) }
    }

    func makeVictorySummary(
        for configuration: BattleRunConfiguration,
        presentation: BattlePresentationContext,
    ) -> BattleVictorySummary? {
        guard let input = victoryInput else { return nil }
        let settlement = progression?.settleBattleRewards(configuration, battleGold: input.goldFlow, materialRewards: nil, at: nil)
            ?? presentation.rewardPlan.settle(
                battleGold: input.goldFlow,
                inputs: presentation.rewardInputs ?? Self.fallbackRewardInputs(for: configuration),
            )
        return BattleVictorySummary.make(
            configuration: configuration,
            settlement: settlement,
            heroName: input.heroName,
            companionName: input.companionName,
        )
    }

    static func fallbackRewardInputs(for configuration: BattleRunConfiguration) -> RewardSettlementInputs {
        RewardSettlementInputs(
            gold: 0, reservedGold: 0, goldLimit: Int.max,
            heroProgression: configuration.hero.progression, companionProgression: configuration.companion.progression,
            productionDate: .distantPast,
        )
    }

    func presentVictory(_ summary: BattleVictorySummary) {
        spectacle.outcomePresentation = .victory(summary)
    }

    public func presentLaunchVictory() {
        guard let configuration = activeBattle,
              let context = presentationContext,
              let summary = makeVictorySummary(for: configuration, presentation: context)
        else { return }
        presentVictory(summary)
    }

    func effectSummaries(for combatant: Combatant) -> [EffectSummary]? {
        engineState?.effectSummaries(of: combatant)
    }

    #if DEBUG
    func performEngineCardForPerformance(cardID: Int) -> Bool {
        do {
            _ = try playEngineCard(cardID: cardID)
            installSimulationPresentation()
            return true
        } catch {
            return false
        }
    }

    #endif

    public func presentBattleLog() {
        clearCardCues()
        syncEngineLog()
        isShowingBattleLog = true
    }

    public var logEntries: [LogEntry] {
        engineState?.log ?? []
    }

    func clearBattleLog() {
        isShowingBattleLog = false
    }

    func installActiveBattle(
        _ configuration: BattleRunConfiguration,
        state: BattleState,
        presentation: BattlePresentationContext? = nil,
    ) -> Bool {
        guard !hasConnectedProgression || presentation != nil else { return false }
        if activeBattle != nil {
            // Retry retires the outgoing display just like exit; preparation may suspend.
            clearRunState()
        }
        clearCardCues()
        activeSimulation = ActiveBattleSimulation(configuration: configuration, presentation: presentation, state: state)
        resetRun(from: configuration)
        #if DEBUG
        if configuration.runKey != nil,
           ProcessInfo.processInfo.arguments.contains("-performance-outcome-victory")
           || ProcessInfo.processInfo.arguments.contains("-performance-outcome-defeat")
           || ProcessInfo.processInfo.arguments.contains("-performance-log") {
            commandState.transition(to: .ready)
        }
        #endif
        return true
    }

    func clearOutcomePresentation() {
        spectacle.outcomeTask.invalidate()
        spectacle.outcomePresentation = .battle
    }

    func trimPresentationMemory() {
        let date = Date.now
        feedback.pruneExpired(at: date)
        CombatFeedbackRasterPool.shared.removeAll()
        CombatFeedbackRasterPool.shared.resetDiagnostics()
        CombatFeedbackGlyphAtlas.shared.removeAll()
        CardDissolveTexture.clearCache()
    }

    func resetFeedbackRasterDiagnostics() {
        CombatFeedbackRasterPool.shared.resetDiagnostics()
    }

    func isCardPlayable(_ card: BattleCard) -> Bool {
        canAcceptBattleCommands && presentation.playableCardIDs.contains(card.id)
    }

    /// Single play-intent gate for tap, drag, and accessibility activation.
    /// Outside a finished battle it is the session's own eligibility, so a
    /// refused-command window never advertises a play it would reject; once
    /// the battle is over, the visual-only finishing taps stay available while
    /// the hand is still interactable.
    func isHandCardPlayable(_ card: BattleCard) -> Bool {
        isCardPlayable(card) || (presentation.isBattleOver && canInteractWithHand)
    }
}
