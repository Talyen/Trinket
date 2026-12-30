import Foundation
import TrinketContent
import TrinketCore

enum CloudSaveReconciler {
    struct Resolution: Sendable {
        let head: CloudSaveHead
        let receipt: CloudSaveReceipt
        let backups: [CloudSaveBackup]
    }

    static func resolve(_ request: CloudSaveRequest, against server: CloudServerSave?) throws -> Resolution {
        try Task.checkCancellation()
        try validateEffects(in: request)
        let incomingSave = try request.revision.snapshot.restored()
        guard let server else {
            return try firstAttachment(request)
        }
        guard CloudSaveHead.supportedFormatVersions.contains(server.head.formatVersion) else {
            throw CloudSaveError.unsupportedSave
        }
        try server.head.productionClaims?.validate()
        let existing = server.head
        var oldSave = try existing.revision.snapshot.restored()
        if !existing.productionClockEstablished {
            oldSave.homestead.lastProductionAt = min(oldSave.homestead.lastProductionAt, server.serverTime)
        }
        oldSave.homestead.settleProduction(at: server.serverTime, gold: oldSave.roster.gold)
        let sameEpoch = request.baseEpoch == existing.epoch
            || (request.baseEpoch == nil && existing.resetCount == 0)
        var head = existing
        head.productionClockEstablished = true
        head.revision.id = request.id
        head.revision.clock.merge(request.revision.clock, uniquingKeysWith: max)

        if request.action == .reset, sameEpoch {
            // Reset keeps the request's game content (gold/inventory included:
            // reset means fresh game, not wiped wallet) but zeroes the
            // production clock so no pre-reset pending production survives.
            let resetCount = try incremented(head.resetCount)
            var resetSave = incomingSave
            resetSave.homestead.lastProductionAt = server.serverTime
            resetSave.homestead.pendingProduction = [:]
            head.epoch = request.id
            head.resetCount = resetCount
            head.authoritySequence = 0
            head.productionClaims = nil
            head.retiredItemIDs = nil
            head.revision.snapshot = CloudSaveSnapshot(resetSave)
            return resolution(head, request: request, outcome: .synchronized, backups: [
                backup(existing.revision, epoch: existing.epoch, requestID: request.id, suffix: "previous"),
            ], acceptedLocal: true)
        }

        if !sameEpoch, request.action == .upload {
            return reconcileAfterReset(request, incoming: incomingSave, existing: existing, head: head, settled: oldSave)
        }

        guard sameEpoch, request.authoritySequence == existing.authoritySequence else {
            head.revision.snapshot = CloudSaveSnapshot(oldSave)
            return resolution(head, request: request, outcome: .progressChanged, backups: [
                backup(request.revision, epoch: request.baseEpoch, requestID: request.id, suffix: "incoming"),
            ])
        }

        switch request.action {
        case .upload:
            return try reconcileUpload(request, incomingSave: incomingSave, existing: existing, head: head, settledSave: oldSave)
        case .reset:
            throw CloudSaveError.conflict
        case .collect, .upgrade:
            guard request.baseRevisionID == existing.revision.id else {
                head.revision.snapshot = CloudSaveSnapshot(oldSave)
                return resolution(head, request: request, outcome: .progressChanged, backups: [])
            }
            return try applyProduction(request, head: head, save: oldSave, at: server.serverTime)
        }
    }

    private static func reconcileAfterReset(
        _ request: CloudSaveRequest, incoming: PlayerSave, existing: CloudSaveHead,
        head: CloudSaveHead, settled: PlayerSave,
    ) -> Resolution {
        // Across resets there is no safe shared economy or production cursor.
        // Merge snapshots conservatively instead of replaying old receipts.
        var head = head
        var merged = !request.revision.snapshot.hasProgress
            ? settled
            : CloudSaveMerge.merge(incoming: incoming, existing: settled, base: nil, preferIncoming: false)
        merged.homestead.lastProductionAt = max(merged.homestead.lastProductionAt, settled.homestead.lastProductionAt)
        CloudReceiptReplay(head: head).retireItems(in: &merged)
        head.revision.snapshot = CloudSaveSnapshot(merged)
        return resolution(head, request: request, outcome: .synchronized, backups: [
            backup(existing.revision, epoch: existing.epoch, requestID: request.id, suffix: "previous"),
            backup(request.revision, epoch: request.baseEpoch, requestID: request.id, suffix: "incoming"),
        ])
    }

    private static func reconcileUpload(
        _ request: CloudSaveRequest,
        incomingSave: PlayerSave,
        existing: CloudSaveHead,
        head: CloudSaveHead,
        settledSave: PlayerSave,
    ) throws -> Resolution {
        var head = head
        let incoming = request.revision
        let current = existing.revision
        // A fresh install has no base identity but must import the account's
        // existing progress. Treat it like the explicit no-progress bracket
        // above so a clock-concurrent first upload cannot merge into (and later
        // let starter selection overwrite) the established save.
        let noProgressFirstUpload = request.baseEpoch == nil && !incoming.snapshot.hasProgress
        let currentIncludesIncoming = current.includes(incoming.clock)
        let incomingIncludesCurrent = !currentIncludesIncoming && incoming.includes(current.clock)
        let useIncoming: Bool = if noProgressFirstUpload {
            false
        } else if currentIncludesIncoming {
            false
        } else if incomingIncludesCurrent {
            true
        } else {
            preferred(incoming, over: current)
        }
        let concurrent = !currentIncludesIncoming && !incomingIncludesCurrent
        var backups: [CloudSaveBackup] = []
        if concurrent || (!useIncoming && incoming.snapshot != current.snapshot) {
            backups.append(backup(
                useIncoming ? current : incoming,
                epoch: useIncoming ? existing.epoch : request.baseEpoch,
                requestID: request.id,
                suffix: useIncoming ? "previous" : "incoming",
            ))
        }
        let shouldMerge = !noProgressFirstUpload
            && (concurrent || (request.baseEpoch == nil && incoming.snapshot.hasProgress && current.snapshot.hasProgress))
        let mutations = request.mutations ?? CloudSaveJournal()
        var selected = try selectUpload(
            request, incomingSave: incomingSave, settledSave: settledSave,
            shouldMerge: shouldMerge, useIncoming: useIncoming, head: &head,
        )
        // Server production cursor is authoritative: the winner adopts the
        // settled clock/pending so a branch predating a committed claim or
        // upgrade can never undo that operation via Campaign rank.
        selected.homestead.lastProductionAt = max(selected.homestead.lastProductionAt, settledSave.homestead.lastProductionAt)
        CloudReceiptReplay(head: head).retireItems(in: &selected)
        if mutations.isEmpty, !shouldMerge, request.baseSnapshot?.homestead == incoming.snapshot.homestead {
            selected.homestead.pendingProduction = settledSave.homestead.pendingProduction
        }
        head.revision.snapshot = CloudSaveSnapshot(selected)
        return resolution(
            head, request: request, outcome: .synchronized, backups: backups,
            acceptedLocal: (useIncoming && !shouldMerge) || selected == incomingSave,
        )
    }

    private static func validateEffects(in request: CloudSaveRequest) throws {
        for mutation in request.mutations ?? CloudSaveJournal() {
            try Task.checkCancellation()
            try mutation.economy?.validate()
            let replay = try mutation.replay
            // Validate every operation before any request can be accepted.
            var previous = mutation.before
            if case let .actions(actions) = replay {
                for record in actions {
                    try Task.checkCancellation()
                    let action = try record.resolved(following: previous, finalSnapshot: mutation.after)
                    try ResolvedSaveAction.requireNonEconomicChange(from: previous, to: action.before)
                    previous = action.after
                }
                try ResolvedSaveAction.requireNonEconomicChange(from: previous, to: mutation.after)
            }
            for receipt in mutation.receipts ?? [] {
                try receipt.validate()
            }
        }
    }

    private static func firstAttachment(_ request: CloudSaveRequest) throws -> Resolution {
        guard request.baseEpoch == nil else { throw CloudSaveError.missingHead }
        var resetCount = request.priorResetCount ?? 0
        if request.action == .reset {
            resetCount = try incremented(resetCount)
        }
        var head = CloudSaveHead(
            epoch: request.id, resetCount: resetCount,
            authoritySequence: 0, revision: request.revision,
        )
        if let mutations = request.mutations {
            guard mutations.hasActions || mutations.records.contains(where: { $0.receipts != nil }) else {
                return resolution(head, request: request, outcome: .synchronized, backups: [], acceptedLocal: true)
            }
            var replay = CloudReceiptReplay(head: head)
            try replay.includeAccepted(mutations)
            replay.install(into: &head)
            if mutations.hasActions {
                head.formatVersion = max(3, head.formatVersion)
            }
        }
        return resolution(head, request: request, outcome: .synchronized, backups: [], acceptedLocal: true)
    }

    private static func selectUpload(
        _ request: CloudSaveRequest, incomingSave: PlayerSave, settledSave: PlayerSave,
        shouldMerge: Bool, useIncoming: Bool, head: inout CloudSaveHead,
    ) throws -> PlayerSave {
        let mutations = request.mutations ?? CloudSaveJournal()
        var selected: PlayerSave
        if !mutations.isEmpty {
            var receiptReplay = CloudReceiptReplay(head: head)
            selected = try replay(mutations, onto: settledSave, receiptReplay: &receiptReplay)
            if mutations.hasActions || mutations.records.contains(where: { $0.receipts != nil }) {
                receiptReplay.install(into: &head)
                if mutations.hasActions {
                    head.formatVersion = max(3, head.formatVersion)
                }
            }
            if let last = try mutations.lastSnapshot?.restored(), last.hasDomainDifference(from: incomingSave) {
                selected = CloudSaveMerge.merge(
                    incoming: incomingSave, existing: selected, base: last, preferIncoming: true,
                )
            }
        } else if shouldMerge {
            selected = try CloudSaveMerge.merge(
                incoming: incomingSave, existing: settledSave,
                base: request.baseSnapshot?.restored(), preferIncoming: useIncoming,
            )
        } else {
            selected = useIncoming ? incomingSave : settledSave
        }
        return selected
    }

    private static func replay(
        _ mutations: CloudSaveJournal, onto initial: PlayerSave,
        receiptReplay: inout CloudReceiptReplay,
    ) throws -> PlayerSave {
        var projected = initial
        var seen: Set<String> = []
        for mutation in mutations where mutation.changedSliceMask != 0 && seen.insert(mutation.id).inserted {
            try Task.checkCancellation()
            let before = try mutation.before.restored()
            let after = try mutation.after.restored()
            switch try mutation.replay {
            case let .actions(actions):
                var previous = mutation.before
                for record in actions {
                    try Task.checkCancellation()
                    let action = try record.resolved(following: previous, finalSnapshot: mutation.after)
                    projected = try CloudSaveMerge.mergeChanges(from: previous, to: action.before, into: projected)
                    projected = try receiptReplay.apply(action, collectionPositions: record.collectionPositions, onto: projected)
                    previous = action.after
                }
                // Only edits outside action boundaries use residual snapshot merge.
                projected = try CloudSaveMerge.mergeChanges(from: previous, to: mutation.after, into: projected)
            case let .receipts(receipts):
                var merged = CloudSaveMerge.merge(
                    incoming: after, existing: projected, base: before, preferIncoming: true, economy: .receipts,
                )
                try receiptReplay.apply(receipts, mutation: mutation, before: before, after: after, existing: projected, merged: &merged)
                projected = merged
            case let .economicDelta(economy):
                var merged = CloudSaveMerge.merge(incoming: after, existing: projected, base: before, preferIncoming: true)
                try economy.replay(onto: &merged, existing: projected, before: before)
                projected = merged
            case .snapshot:
                projected = CloudSaveMerge.merge(incoming: after, existing: projected, base: before, preferIncoming: true)
            }
            receiptReplay.retireItems(in: &projected)
        }
        return projected
    }

    private static func preferred(_ lhs: CloudSaveRevision, over rhs: CloudSaveRevision) -> Bool {
        let lhsHasProgress = lhs.snapshot.hasProgress
        if lhsHasProgress != rhs.snapshot.hasProgress {
            return lhsHasProgress
        }
        let lhsRank = lhs.snapshot.campaignRank
        let rhsRank = rhs.snapshot.campaignRank
        if lhsRank != rhsRank {
            return lhsRank > rhsRank
        }
        if lhs.snapshot.modifiedAt != rhs.snapshot.modifiedAt {
            return lhs.snapshot.modifiedAt > rhs.snapshot.modifiedAt
        }
        return lhs.id > rhs.id
    }

    private static func applyProduction(
        _ request: CloudSaveRequest,
        head: CloudSaveHead,
        save: PlayerSave,
        at date: Date,
    ) throws -> Resolution {
        var head = head
        var save = save
        let outcome: CloudSaveReceipt.Outcome
        switch request.action {
        case .collect:
            let collected = save.homestead.collectProduction(at: date, gold: &save.roster.gold)
            outcome = .collected(Dictionary(uniqueKeysWithValues: collected.lazy.map { ($0.resource, $0.quantity) }))
            if !collected.isEmpty {
                head.authoritySequence = try incremented(head.authoritySequence)
                var claims = head.productionClaims ?? CloudProductionClaims()
                for amount in collected {
                    let start = claims.resources[amount.resource]?.last?.end ?? 0
                    guard !start.addingReportingOverflow(UInt64(amount.quantity)).overflow else {
                        throw CloudSaveError.unsupportedSave
                    }
                    _ = claims.claim(amount.resource, start: start, quantity: amount.quantity)
                }
                head.productionClaims = claims
                head.formatVersion = max(2, head.formatVersion)
            }
        case let .upgrade(nodeID, tier):
            switch HomesteadBuildMutation.apply(nodeID, targetTier: tier, at: date, to: &save) {
            case .success: break
            case .failure(.insufficientResources):
                return resolution(head, request: request, outcome: .insufficientResources, backups: [])
            case .failure(.notAvailable):
                return resolution(head, request: request, outcome: .notAvailable, backups: [])
            }
            outcome = .upgraded
            head.authoritySequence = try incremented(head.authoritySequence)
        case .upload, .reset:
            // Unreachable: uploads resolve in reconcileUpload, resets throw
            // conflict above. Defensive default keeps the switch exhaustive
            // if a new action is added.
            outcome = .notAvailable
        }
        head.revision.snapshot = CloudSaveSnapshot(save)
        return resolution(head, request: request, outcome: outcome, backups: [])
    }

    private static func incremented(_ counter: UInt64) throws -> UInt64 {
        let (next, overflow) = counter.addingReportingOverflow(1)
        guard !overflow else { throw CloudSaveError.unsupportedSave }
        return next
    }

    private static func backup(
        _ revision: CloudSaveRevision,
        epoch: String?,
        requestID: String,
        suffix: String,
    ) -> CloudSaveBackup {
        CloudSaveBackup(id: "\(requestID)-\(suffix)", epoch: epoch, snapshot: revision.snapshot)
    }

    private static func resolution(
        _ head: CloudSaveHead,
        request: CloudSaveRequest,
        outcome: CloudSaveReceipt.Outcome,
        backups: [CloudSaveBackup],
        acceptedLocal: Bool = false,
    ) -> Resolution {
        var head = head
        let journey = head.revision.snapshot.journey
        if head.formatVersion < CloudSaveHead.campaignExpansionFormatVersion,
           journey.completedStageIDs.union(journey.claimedRewardStageIDs).contains(where: {
               (GameContent.stage(id: $0)?.chapterNumber ?? 0) >= 5
           }) {
            // Older clients repair unknown Campaign stages out of the save before uploading it.
            head.formatVersion = CloudSaveHead.campaignExpansionFormatVersion
        }
        return Resolution(head: head, receipt: CloudSaveReceipt(
            requestID: request.id, epoch: head.epoch, authoritySequence: head.authoritySequence, outcome: outcome,
            acceptedLocalSnapshot: acceptedLocal,
        ), backups: backups)
    }
}
