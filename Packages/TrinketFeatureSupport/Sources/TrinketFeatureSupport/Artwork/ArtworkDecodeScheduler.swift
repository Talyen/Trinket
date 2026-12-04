import Foundation

@MainActor
final class ArtworkDecodeScheduler {
    enum Priority: Int {
        case imminent, viewport, deferred
    }

    @MainActor
    private final class Request {
        var pendingNames: Set<String> = []
        let priority: Priority
        let didPrepare: @MainActor () -> Void
        var continuation: CheckedContinuation<Void, Never>?

        init(priority: Priority, didPrepare: @escaping @MainActor () -> Void) {
            self.priority = priority
            self.didPrepare = didPrepare
        }

        func finish(name: String) {
            guard pendingNames.remove(name) != nil else { return }
            didPrepare()
            if pendingNames.isEmpty {
                resume()
            }
        }

        func resume() {
            continuation?.resume()
            continuation = nil
        }
    }

    @MainActor
    private final class Job {
        let name: String
        let sequence: Int
        var requests: [Request] = []
        var priority: Priority = .deferred

        init(name: String, sequence: Int) {
            self.name = name
            self.sequence = sequence
        }
    }

    private let decode: @Sendable (String) async -> PreparedArtwork
    private let publish: @MainActor (PreparedArtwork) -> Void
    /// At most two concurrent decodes bound decode latency without
    /// oversubscribing the cooperative pool; deferred work additionally
    /// yields while any deferred decode is already running.
    private static let maxConcurrentDecodes = 2
    /// The index includes running jobs so overlapping callers share their decode.
    /// Request cancellation detaches consumers without releasing running decode slots.
    private var jobsByName: [String: Job] = [:]
    // Sequence numbers retain FIFO order even when a waiting job changes priority.
    private var pendingSequences: [Priority: IndexSet] = [:]
    private var pendingJobs: [Int: Job] = [:]
    private var nextSequence = 0
    private var runningPriorities: [String: Priority] = [:]

    init(
        decode: @escaping @Sendable (String) async -> PreparedArtwork,
        publish: @escaping @MainActor (PreparedArtwork) -> Void,
    ) {
        self.decode = decode
        self.publish = publish
    }

    func prepare(_ names: [String], priority: Priority, didPrepare: @escaping @MainActor () -> Void) async {
        guard !Task.isCancelled, !names.isEmpty else { return }
        let request = Request(priority: priority, didPrepare: didPrepare)
        await withTaskCancellationHandler {
            await withCheckedContinuation { continuation in
                guard !Task.isCancelled else {
                    continuation.resume()
                    return
                }
                request.continuation = continuation
                var seen = Set<String>()
                for name in names where seen.insert(name).inserted {
                    let job: Job
                    if let existing = jobsByName[name] {
                        job = existing
                        if request.priority.rawValue < job.priority.rawValue, runningPriorities[name] == nil {
                            setPendingPriority(request.priority, for: job)
                        }
                    } else {
                        job = Job(name: name, sequence: nextSequence)
                        nextSequence += 1
                        jobsByName[name] = job
                        pendingJobs[job.sequence] = job
                        job.priority = priority
                        pendingSequences[priority, default: IndexSet()].insert(job.sequence)
                    }
                    job.requests.append(request)
                    request.pendingNames.insert(name)
                }
                startAvailableJobs()
            }
        } onCancel: {
            Task { @MainActor in self.cancel(request) }
        }
    }

    private func startAvailableJobs() {
        while runningPriorities.count < Self.maxConcurrentDecodes {
            let hasDeferred = runningPriorities.values.contains(.deferred)
            guard let sequence = pendingSequences[.imminent]?.first ?? pendingSequences[.viewport]?.first
                ?? (hasDeferred ? nil : pendingSequences[.deferred]?.first),
                let next = pendingJobs.removeValue(forKey: sequence) else { return }
            pendingSequences[next.priority]?.remove(sequence)
            runningPriorities[next.name] = next.priority
            let priority = next.priority
            Task(priority: priority == Priority.deferred ? .utility : .userInitiated) {
                let prepared = await decode(next.name)
                assert(prepared.name == next.name, "Artwork decode returned mismatched name")
                // Publish and bookkeeping stay on the scheduler's main actor.
                await MainActor.run {
                    publish(prepared)
                    jobsByName.removeValue(forKey: next.name)
                    runningPriorities.removeValue(forKey: next.name)
                    for request in next.requests {
                        request.finish(name: next.name)
                    }
                    startAvailableJobs()
                }
            }
        }
    }

    private func setPendingPriority(_ priority: Priority, for job: Job) {
        guard job.priority != priority else { return }
        pendingSequences[job.priority]?.remove(job.sequence)
        job.priority = priority
        pendingSequences[priority, default: IndexSet()].insert(job.sequence)
    }

    private func cancel(_ request: Request) {
        let names = request.pendingNames
        request.pendingNames.removeAll()
        for name in names {
            guard let job = jobsByName[name] else { continue }
            job.requests.removeAll { $0 === request }
            // Shared started jobs still publish and occupy their slots until decoding ends.
            guard runningPriorities[name] == nil else { continue }
            guard !job.requests.isEmpty else {
                pendingSequences[job.priority]?.remove(job.sequence)
                pendingJobs.removeValue(forKey: job.sequence)
                jobsByName.removeValue(forKey: name)
                continue
            }
            let remainingPriority = job.requests.lazy.map(\.priority).min { $0.rawValue < $1.rawValue } ?? .deferred
            setPendingPriority(remainingPriority, for: job)
        }
        request.resume()
        startAvailableJobs()
    }
}
