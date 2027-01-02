import SwiftUI

/// Single owner for launch-gating state behind the launch cover.
///
/// Collapsing launch gates here maintains one observable state machine
/// (`save ∧ resources ∧ minimumTime ∧ layouts ∧ castEffects ∧ delay`) with an explicit
/// acknowledge API. All mutations go through `acknowledge(_:)`; direct writes
/// from views are a defect.
@MainActor
@Observable
public final class LaunchPreparation {
    private struct Gates {
        var isInitialSaveReady = false
        var isResourcePreparationComplete = false
        var isMinimumLoadingTimeComplete = false
        var areCastEffectsPrepared = false
        var didWarmHiddenTabs = false
        var didLayOutSelectedRoot = false
        var didCompleteLaunchPreparation = false
        var launchEncounterToken: ObjectIdentifier?
        var isPreparationDelayComplete: Bool
    }

    /// Stores before notifying so an immediate iOS 27 redraw cannot miss the last gate.
    @ObservationIgnored private var storedGates: Gates
    private var gates: Gates {
        get {
            access(keyPath: \.gates)
            return storedGates
        }
        set {
            storedGates = newValue
            withMutation(keyPath: \.gates) {}
        }
    }

    public var isInitialSaveReady: Bool {
        gates.isInitialSaveReady
    }

    public var isResourcePreparationComplete: Bool {
        gates.isResourcePreparationComplete
    }

    public var isMinimumLoadingTimeComplete: Bool {
        gates.isMinimumLoadingTimeComplete
    }

    public var areCastEffectsPrepared: Bool {
        gates.areCastEffectsPrepared
    }

    public var didWarmHiddenTabs: Bool {
        gates.didWarmHiddenTabs
    }

    public var didLayOutSelectedRoot: Bool {
        gates.didLayOutSelectedRoot
    }

    public var didCompleteLaunchPreparation: Bool {
        gates.didCompleteLaunchPreparation
    }

    /// Non-retaining identity token for the encounter open at launch completion.
    /// `ObjectIdentifier` does not retain; it only captures identity once so later
    /// encounters cannot reopen the cover (see ui-performance launch cover rules).
    public var launchEncounterToken: ObjectIdentifier? {
        gates.launchEncounterToken
    }

    public var isPreparationDelayComplete: Bool {
        gates.isPreparationDelayComplete
    }

    public init(isPreparationDelayComplete: Bool) {
        storedGates = Gates(isPreparationDelayComplete: isPreparationDelayComplete)
    }

    public func acknowledge(_ event: LaunchPreparationEvent) {
        switch event {
        case .initialSaveReady:
            gates.isInitialSaveReady = true
        case .resourcesReady:
            gates.isResourcePreparationComplete = true
        case .minimumLoadingTimeComplete:
            gates.isMinimumLoadingTimeComplete = true
        case .castEffectsPrepared:
            gates.areCastEffectsPrepared = true
        case .hiddenTabsWarmed:
            gates.didWarmHiddenTabs = true
        case .selectedRootLaidOut:
            gates.didLayOutSelectedRoot = true
        case .preparationDelayComplete:
            gates.isPreparationDelayComplete = true
        case .launchPreparationComplete:
            gates.didCompleteLaunchPreparation = true
        case let .launchEncounterTokenChanged(token):
            gates.launchEncounterToken = token
        }
    }

    public var shouldMountRoot: Bool {
        isInitialSaveReady && isResourcePreparationComplete && isMinimumLoadingTimeComplete
    }

    public func areRootLayoutsPrepared(starterSelectionComplete: Bool) -> Bool {
        shouldMountRoot
            && didLayOutSelectedRoot
            && (!starterSelectionComplete || didWarmHiddenTabs)
    }

    public func isPreparationComplete(starterSelectionComplete: Bool) -> Bool {
        areRootLayoutsPrepared(starterSelectionComplete: starterSelectionComplete)
            && areCastEffectsPrepared
            && isPreparationDelayComplete
    }
}

public enum LaunchPreparationEvent: Sendable, Equatable {
    case initialSaveReady
    case resourcesReady
    case minimumLoadingTimeComplete
    case castEffectsPrepared
    case hiddenTabsWarmed
    case selectedRootLaidOut
    case preparationDelayComplete
    case launchPreparationComplete
    case launchEncounterTokenChanged(ObjectIdentifier?)
}

public extension EnvironmentValues {
    /// Defaults to ready so previews and isolated sheets that never mount
    /// PreparedAppRoot still present content. Production always overrides this
    /// from the root (initially false until the launch latch completes).
    @Entry var isLaunchPresentationReady = true
}
