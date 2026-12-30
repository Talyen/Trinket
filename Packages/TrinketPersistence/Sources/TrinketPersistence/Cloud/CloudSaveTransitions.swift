/// A proposed local transition, including the source that must still be current
/// after asynchronous presentation preparation. Computing a plan never writes a save.
struct CloudSaveTransition: Sendable {
    let sourceState: CloudDeviceState
    let sourceSnapshot: CloudSaveSnapshot
    let state: CloudDeviceState
    var replacement: PlayerSave?
    var invalidatesSession = true

    func matches(state: CloudDeviceState, local: CloudSaveSnapshot) -> Bool {
        state == sourceState && local == sourceSnapshot
    }
}

/// Device-side rules only. The sync coordinator owns transport, cancellation,
/// presentation preparation and durable commits; server merge rules stay in
/// `CloudSaveReconciler`.
enum CloudSaveTransitions {
    struct Acknowledgement: Sendable {
        let transition: CloudSaveTransition
        let isCurrent: Bool
    }

    static func enqueue(
        _ action: CloudSaveRequest.Action,
        state original: CloudDeviceState,
        local: CloudSaveSnapshot,
        id: String,
    ) throws -> (CloudDeviceState, CloudSaveRequest) {
        let base = original.account.base
        let (counter, overflow) = max(original.counter, base?.revision.clock[original.deviceID] ?? 0).addingReportingOverflow(1)
        guard !overflow else { throw CloudSaveError.unsupportedSave }
        var state = original
        state.counter = counter
        var clock = base?.revision.clock ?? [:]
        clock[state.deviceID] = state.counter
        let request = CloudSaveRequest(
            id: id,
            action: action,
            baseEpoch: base?.epoch,
            baseRevisionID: base?.revision.id,
            authoritySequence: base?.authoritySequence ?? 0,
            revision: CloudSaveRevision(id: id, clock: clock, snapshot: local),
            baseSnapshot: base?.revision.snapshot,
            mutations: action == .upload ? state.account.journal : nil,
            priorResetCount: state.account.priorResetCount,
        )
        state.account.pending = request
        return (state, request)
    }

    /// Stop syncing until the player answers. Local progress and any pending
    /// request stay intact in case the cloud save returns first.
    static func recordLoss(deletedByPlayer: Bool, in original: CloudDeviceState) -> CloudDeviceState {
        var state = original
        // A deletion stays known even after another device recreates the storage.
        let wasDeleted = deletedByPlayer || original.account.loss?.wasDeletedByPlayer == true
        state.account.loss = CloudSaveLoss(wasDeletedByPlayer: wasDeleted)
        return state
    }

    /// Both answers retire history shared with the lost save. An upload then
    /// attaches as a first upload, merging with any save recreated meanwhile.
    static func answerLoss(uploads: Bool, in original: CloudDeviceState) -> CloudDeviceState? {
        guard var loss = original.account.loss else { return nil }
        var state = original
        state.account = CloudAccountState()
        state.account.priorResetCount = original.account.base?.resetCount ?? original.account.priorResetCount
        if !uploads {
            loss.keepsLocal = true
            state.account.loss = loss
        }
        return state
    }

    static func bind(
        _ accountID: String?,
        state original: CloudDeviceState,
        local: CloudSaveSnapshot,
    ) throws -> CloudSaveTransition? {
        guard original.activeAccountID != accountID else { return nil }
        var state = original
        if let previous = state.activeAccountID {
            state.archiving(CloudAccountArchive(snapshot: local, state: state.account), for: previous)
        }
        let replacement: PlayerSave?
        if let accountID {
            if !state.hasLinkedAccount || state.activeAccountID == nil {
                state.guestBackup = local
            }
            if !state.hasLinkedAccount {
                state.account = CloudAccountState()
                replacement = nil
            } else if let archive = state.archives.removeValue(forKey: accountID) {
                state.account = archive.state
                replacement = try archive.snapshot.restored()
            } else {
                state.account = CloudAccountState()
                replacement = .fresh
            }
            state.hasLinkedAccount = true
        } else {
            state.account = CloudAccountState()
            replacement = nil
        }
        state.activeAccountID = accountID
        return CloudSaveTransition(sourceState: original, sourceSnapshot: local, state: state, replacement: replacement)
    }

    static func importRemote(
        _ head: CloudSaveHead,
        state original: CloudDeviceState,
        local: CloudSaveSnapshot,
    ) throws -> CloudSaveTransition? {
        guard original.account.base?.revision.snapshot == local,
              !original.account.resetRequested else { return nil }
        var state = original
        if original.account.base?.epoch != head.epoch {
            state.account.collectionPositions = nil
        }
        state.account.base = head
        let replacement = original.account.base == head ? nil : try head.revision.snapshot.restored()
        return CloudSaveTransition(sourceState: original, sourceSnapshot: local, state: state, replacement: replacement)
    }

    static func acknowledge(
        _ request: CloudSaveRequest,
        receipt: CloudSaveReceipt,
        head: CloudSaveHead,
        accountID: String,
        state original: CloudDeviceState,
        local: CloudSaveSnapshot,
    ) throws -> Acknowledgement? {
        guard original.activeAccountID == accountID else { throw CloudSaveError.accountChanged }
        guard original.account.pending?.id == request.id else { return nil }
        guard receipt.requestID == request.id else { throw CloudSaveError.unsupportedSave }
        // Head and receipt are separate reads. A delayed upload can commit
        // between them, so a receipt alone cannot authorize pruning its actions
        // or replacing local progress with the earlier head. Every resolution,
        // including resets and refused uploads, retains the request's clock.
        guard head.revision.includes(request.revision.clock) else { return nil }
        var state = original
        state.account.pending = nil
        state.account.priorResetCount = nil
        if original.account.base?.epoch != head.epoch {
            state.account.collectionPositions = nil
        }
        if receipt.outcome == .progressChanged, request.action == .upload,
           receipt.epoch == head.epoch, request.baseEpoch == head.epoch {
            state.account.base = head
            return Acknowledgement(
                transition: CloudSaveTransition(sourceState: original, sourceSnapshot: local, state: state),
                isCurrent: false,
            )
        }
        if let applied = request.mutations {
            state.account.journal?.acknowledge(applied)
        }
        let sourceUnchanged = local == request.revision.snapshot
        let transition: CloudSaveTransition
        if sourceUnchanged {
            state.account.base = head
            state.account.resetRequested = false
            let isOwnChange: Bool = switch receipt.outcome {
            case .collected, .upgraded:
                head.revision.id == request.id
            default:
                receipt.acceptedLocalSnapshot && head.revision.id == request.id
            }
            transition = try CloudSaveTransition(
                sourceState: original, sourceSnapshot: local, state: state,
                replacement: head.revision.snapshot.restored(), invalidatesSession: !isOwnChange,
            )
        } else {
            // Only our own accepted revision is an ancestor of newer local play.
            // An unseen remote merge must remain outside that play's shared base.
            if receipt.outcome == .synchronized, receipt.epoch == head.epoch,
               head.revision.id == request.id {
                state.account.base = head
            }
            // The server already carried out this reset, even if another device
            // has advanced the head since. Resending it would be refused as stale
            // and replace the play that followed it.
            if request.action == .reset, receipt.outcome == .synchronized {
                state.account.resetRequested = false
            }
            transition = CloudSaveTransition(sourceState: original, sourceSnapshot: local, state: state)
        }
        return Acknowledgement(
            transition: transition, isCurrent: sourceUnchanged,
        )
    }
}
