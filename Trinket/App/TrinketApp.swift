import BattleEngine
import os
import SwiftUI
import TrinketAppState
import TrinketBattleFeature
import TrinketContent
import TrinketCore
import TrinketDesignSystem
import TrinketFeatureContracts
import TrinketFeatureSupport
import TrinketPersistence

private let trinketAppLogger = Logger(
    subsystem: PlayerSaveDefaults.loggingSubsystem,
    category: "TrinketApp",
)

@main
struct TrinketApp: App {
    @UIApplicationDelegateAdaptor(CloudNotificationDelegate.self) private var cloudNotifications
    @State private var appState: AppState?
    /// Held back until the player chooses it over retrying their saved game.
    @State private var temporaryState: AppState?
    @State private var isRetryingBootstrap = false
    @State private var launchPriorityImageNames: [String]
    private let makeInitialState: () throws -> AppState

    static let battleRuntimeTypeMessage = "AppState battle runtime must be BattleSession"

    init() {
        let environment = AppEnvironment.shared
        let makeBattleRuntime: (BattlePresentationDependencies) -> any BattleRuntime = { dependencies in
            BattleSession(
                autoEndTurnDelay: environment.battleTickInterval ?? 0.4,
                presentationEnvironment: dependencies,
            )
        }
        func makeState() throws -> AppState {
            var captureStore: PlayerSaveStore?
            var captureDefaults: UserDefaults?
            #if DEBUG
            let capture = try BossCaptureFixture.fromArguments(ProcessInfo.processInfo.arguments)
            if capture != nil {
                captureStore = try PlayerSaveStore(inMemoryOnly: true)
                captureDefaults = capture?.captureDefaults()
            }
            #endif
            let state = try AppState(
                environment: environment,
                playerSave: captureStore,
                userDefaults: captureDefaults,
                makeBattleRuntime: makeBattleRuntime,
            )
            if environment.launchScreen == .battleVictory {
                (state.play.battle as? BattleSession)?.presentLaunchVictory()
            }
            #if DEBUG
            try capture?.start(in: state)
            PerformanceFixtures.install(in: state)
            if environment.launchScreen == .battleDefeat || environment.launchScreen == .battleDefeatSaveFailure {
                (state.play.battle as? BattleSession)?.presentLaunchDefeat()
                state.playerSave.forcesNextSaveFailure = environment.launchScreen == .battleDefeatSaveFailure
            }
            #endif
            return state
        }

        // Resolve storage before collecting and pinning the first-screen artwork.
        // A successful bootstrap retry installs its own launch census.
        makeInitialState = makeState
        let state = Self.bootstrapState(makeState: makeState)
        if let state, !state.playerSave.isTemporaryGame {
            let initialNames = Self.priorityArtworkNames(for: state.playerSave.currentSave, in: state)
            _launchPriorityImageNames = State(initialValue: initialNames)
            _appState = State(initialValue: state)
            Self.installCloudArtworkPreparation(in: state, initialNames: initialNames)
            cloudNotifications.store = state.playerSave
        } else {
            _launchPriorityImageNames = State(initialValue: [])
            _appState = State(initialValue: nil)
            _temporaryState = State(initialValue: state)
        }
        MetricKitSubscriber.shared.start()
    }

    private static func priorityArtworkNames(for save: PlayerSave, in state: AppState) -> [String] {
        LaunchArtworkCensus.priorityImageNames(
            for: save,
            contentAccess: state.playerSave.contentAccess,
        ) { stage in
            state.play.journey.previewMysteryEvent(for: stage, save: save)
        }
    }

    private static func installCloudArtworkPreparation(in state: AppState, initialNames: [String]) {
        state.playerSave.prepareExternalProgress = { [weak state] incomingSave in
            guard let state else { return { _ in } }
            let names = priorityArtworkNames(for: incomingSave, in: state)
            let cache = PreparedArtworkCache.shared
            await cache.prepareAll(priorityImageNames: initialNames)
            try Task.checkCancellation()
            let finish = await cache.prepareLaunchPinReplacement(names: names)
            if Task.isCancelled {
                finish(false)
                throw CancellationError()
            }
            return finish
        }
    }

    /// Persistence owns durable recovery and its memory fallback. A refused open
    /// must reach Retry rather than starting another career with a fresh store.
    private static func bootstrapState(
        makeState: () throws -> AppState,
    ) -> AppState? {
        do {
            return try makeState()
        } catch {
            trinketAppLogger.error(
                "AppState bootstrap failed: \(String(describing: error), privacy: .public)",
            )
            return nil
        }
    }

    private func retryBootstrap() {
        guard !isRetryingBootstrap else { return }
        isRetryingBootstrap = true
        Task { @MainActor in
            defer { isRetryingBootstrap = false }
            // Opening can fail at once; keep progress visible long enough to answer the tap.
            try? await Task.sleep(for: .milliseconds(500))
            guard let state = Self.bootstrapState(makeState: makeInitialState) else { return }
            if state.playerSave.isTemporaryGame {
                temporaryState = state
            } else {
                start(state)
            }
        }
    }

    private func start(_ state: AppState) {
        let names = Self.priorityArtworkNames(for: state.playerSave.currentSave, in: state)
        launchPriorityImageNames = names
        Self.installCloudArtworkPreparation(in: state, initialNames: names)
        cloudNotifications.store = state.playerSave
        temporaryState = nil
        appState = state
    }

    var body: some Scene {
        WindowGroup {
            if #available(iOS 27.1, *) {
                gameContent
            } else {
                PortraitAppRoot { gameContent }
                    .ignoresSafeArea()
            }
        }
        // Intentional: game screens manage their own chrome; system overlays
        // stay hidden app-wide unless product approves a scoped exception.
        .persistentSystemOverlays(.hidden)
    }

    private var gameContent: some View {
        Group {
            if let appState {
                PreparedAppRoot(
                    appState: appState,
                    priorityImageNames: launchPriorityImageNames,
                )
                // Intentional: Trinket hides scroll indicators app-wide as an
                // art-forward choice; individual screens must not re-enable
                // them without product approval.
                .scrollIndicators(.never)
            } else {
                AppBootstrapRecoveryView(
                    isRetrying: isRetryingBootstrap,
                    retry: retryBootstrap,
                    playTemporaryGame: temporaryState.map { state in { start(state) } },
                )
            }
        }
        .trinketSoftTopScrollEdge()
        .preferredColorScheme(.dark)
        // App switching must not make available game controls look disabled.
        .environment(\.appearsActive, true)
    }
}

private struct AppBootstrapRecoveryView: View {
    let isRetrying: Bool
    let retry: () -> Void
    /// Present only when the saved game exists but could not be opened.
    let playTemporaryGame: (() -> Void)?

    var body: some View {
        VStack(spacing: TrinketDesign.Spacing.large) {
            Text(L10n.ui_trinketapp_trinket_6faed)
                .trinketTypography(.screenDisplay)
                .foregroundStyle(TrinketDesign.Colors.accent)
            if playTemporaryGame != nil {
                VStack(spacing: TrinketDesign.Spacing.small) {
                    Text(L10n.ui_trinketapp_save_not_opened_title)
                        .trinketTypography(.sectionDisplay)
                    Text(L10n.ui_trinketapp_save_not_opened_message)
                        .trinketTypography(.body)
                }
                .multilineTextAlignment(.center)
                .fixedSize(horizontal: false, vertical: true)
            }
            if isRetrying {
                ProgressView()
            } else {
                Button(String(localized: L10n.ui_trinketapp_retry_94208), action: retry)
                    .trinketPrimaryActionButton(accessibilityIdentifier: AccessibilityID.Screen.bootstrapRetry)
                if let playTemporaryGame {
                    Button(String(localized: L10n.ui_trinketapp_play_temporary_game), action: playTemporaryGame)
                        .trinketSecondaryActionButton(accessibilityIdentifier: AccessibilityID.Screen.bootstrapTemporaryGame)
                }
                Link(String(localized: L10n.ui_trinketapp_support_be919), destination: TrinketPublicPages.support)
                    .trinketSecondaryActionButton(accessibilityIdentifier: AccessibilityID.Screen.bootstrapSupport)
            }
        }
        .padding(TrinketDesign.Layout.contentMargin)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .trinketScreenBackground()
        .accessibilityIdentifier(AccessibilityID.Screen.bootstrapRecovery)
    }
}

private struct PreparedAppRoot: View {
    @Environment(\.displayScale) private var displayScale
    private let artworkCache = PreparedArtworkCache.shared
    @State private var preparation: LaunchPreparation
    @State private var playSFXAction: SFXAction

    let appState: AppState
    let priorityImageNames: [String]

    init(appState: AppState, priorityImageNames: [String]) {
        self.appState = appState
        self.priorityImageNames = priorityImageNames
        _playSFXAction = State(initialValue: SFXAction { id, volume in
            appState.sfxPlayer.play(id, volume: volume)
        })
        _preparation = State(initialValue: LaunchPreparation(
            isPreparationDelayComplete: AppEnvironment.shared.launchPreparationDelay == 0,
        ))
    }

    private var battleSession: BattleSession {
        guard let session = appState.play.battle as? BattleSession else {
            preconditionFailure(TrinketApp.battleRuntimeTypeMessage)
        }
        return session
    }

    private var starterSelectionComplete: Bool {
        appState.playerSave.starterSelection.phase == .complete
    }

    private var shouldWarmHiddenTabs: Bool {
        preparation.shouldMountRoot
            && starterSelectionComplete
            && !preparation.didWarmHiddenTabs
    }

    var body: some View {
        ZStack {
            if preparation.shouldMountRoot {
                ContentView {
                    preparation.acknowledge(.selectedRootLaidOut)
                }
            }
            if shouldWarmHiddenTabs {
                HiddenTabPrewarm {
                    preparation.acknowledge(.hiddenTabsWarmed)
                }
            }
            if !preparation.didCompleteLaunchPreparation || preparation.launchEncounterToken != nil {
                launchCover
                    .allowsHitTesting(true)
                if !preparation.areCastEffectsPrepared {
                    CardCastEffectsPrewarmView(isRenderingEnabled: areRootLayoutsPrepared) {
                        preparation.acknowledge(.castEffectsPrepared)
                    }
                }
            }
        }
        .trinketDecorativeMotion(preparation.didCompleteLaunchPreparation)
        .environment(\.isLaunchPresentationReady, preparation.didCompleteLaunchPreparation)
        .environment(appState)
        .environment(appState.shellSession)
        .environment(appState.play)
        .environment(appState.play.journey)
        .environment(appState.play.labyrinth)
        .environment(appState.play.spires)
        .environment(appState.play.contracts)
        .environment(appState.play.voyage)
        .environment(appState.play.encounters)
        .environment(appState.fullGame)
        .environment(appState.options)
        .environment(appState.playerSave)
        .environment(battleSession)
        .environment(\.playSFX, playSFXAction)
        #if DEBUG
            .coverageTestEnvironment(appState: appState)
        #endif
            .task {
                await runPurchaseSync()
            }
            .onChange(of: appState.fullGame.ownership) { _, _ in
                appState.synchronizePurchaseAccess()
            }
            .task {
                await runPreparationDelay()
            }
            .task {
                await runResourcePreparation()
            }
            .task {
                await loadInitialSave()
            }
            .task {
                await allowLocalSaveAfterCloudDelay()
            }
            .onChange(of: isPreparationComplete, initial: false) { _, isComplete in
                guard isComplete, !preparation.didCompleteLaunchPreparation else { return }
                // Capture the encounter identity once so later encounters cannot
                // reopen the cover; the retained underlay is decorative only.
                preparation.acknowledge(.launchEncounterTokenChanged(
                    appState.shellSession.selectedTab == .play ? activeEncounterID : nil,
                ))
                preparation.acknowledge(.launchPreparationComplete)
            }
            .onChange(of: activeEncounterID) { _, encounterID in
                if preparation.launchEncounterToken != encounterID {
                    preparation.acknowledge(.launchEncounterTokenChanged(nil))
                }
            }
    }

    /// Launch cover with stable view identity: before readiness it carries
    /// the loading identifier UITests wait on; after readiness the retained
    /// underlay becomes decorative, switches identifier, and is hidden from accessibility.
    private var launchCover: some View {
        LaunchWarmupView(
            isMinimumLoadingTimeComplete: preparation.isMinimumLoadingTimeComplete,
        ) {
            preparation.acknowledge(.minimumLoadingTimeComplete)
        }
        .accessibilityIdentifier(
            preparation.didCompleteLaunchPreparation
                ? "Launch Warmup Decorative"
                : AccessibilityID.Screen.launchWarmup,
        )
        .accessibilityHidden(preparation.didCompleteLaunchPreparation)
    }

    private func runPurchaseSync() async {
        await appState.fullGame.start()
        appState.synchronizePurchaseAccess()
    }

    private func loadInitialSave() async {
        guard !preparation.isInitialSaveReady else { return }
        // A failed cloud check leaves the durable local save available for offline play.
        await appState.playerSave.cloudSync?.synchronize()
        guard !Task.isCancelled else { return }
        preparation.acknowledge(.initialSaveReady)
    }

    private func allowLocalSaveAfterCloudDelay() async {
        guard appState.playerSave.cloudSync != nil, !preparation.isInitialSaveReady else { return }
        try? await Task.sleep(for: .seconds(5))
        guard !Task.isCancelled, !preparation.isInitialSaveReady else { return }
        preparation.acknowledge(.initialSaveReady)
    }

    private func runPreparationDelay() async {
        guard !preparation.isPreparationDelayComplete else { return }
        try? await Task.sleep(for: .seconds(AppEnvironment.shared.launchPreparationDelay))
        guard !Task.isCancelled else { return }
        preparation.acknowledge(.preparationDelayComplete)
    }

    /// Resource phase ordering is intentional: synchronous performance resources
    /// first, then parallel battle textures + launch artwork, then journey prep
    /// and battle presentation assets. Do not serialize the parallel pair or
    /// move battle-asset prep before them without measuring first frame.
    private func runResourcePreparation() async {
        guard !preparation.isResourcePreparationComplete else { return }
        appState.prepareLaunchPerformanceResources()
        async let battleTextures: Void = BattlePresentationWarmup.prepareAndWait(displayScale: displayScale)
        async let launchArtwork: Void = artworkCache.prepareAll(priorityImageNames: priorityImageNames)
        await battleTextures
        await launchArtwork
        guard !Task.isCancelled else { return }
        if let stageID = appState.playerSave.journey.activeStageID,
           let stage = GameContent.stage(id: stageID) {
            appState.play.journey.prepareBattle(for: stage)
        }
        await battleSession.prepareBattlePresentationAssets(displayScale: displayScale)
        guard !Task.isCancelled else { return }
        preparation.acknowledge(.resourcesReady)
        artworkCache.reportMemorySnapshot(label: "interactiveRoot")
    }

    private var activeEncounterID: ObjectIdentifier? {
        if let mystery = appState.play.encounters.activeMysteryEncounter {
            return ObjectIdentifier(mystery)
        }
        if let shop = appState.play.encounters.activeShopEncounter {
            return ObjectIdentifier(shop)
        }
        return nil
    }

    private var areRootLayoutsPrepared: Bool {
        preparation.areRootLayoutsPrepared(starterSelectionComplete: starterSelectionComplete)
    }

    private var isPreparationComplete: Bool {
        preparation.isPreparationComplete(starterSelectionComplete: starterSelectionComplete)
    }
}
