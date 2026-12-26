import Foundation
import Testing
@testable import TrinketCore

@MainActor
struct MainActorCleanupTests {
    @Test func `actor teardown releases once and is synchronous on the main thread`() async {
        let counter = CleanupCounter()
        var cleanup: MainActorCleanup? = MainActorCleanup {
            MainActor.preconditionIsolated()
            counter.calls += 1
        }
        weak let released = cleanup
        #expect(counter.calls == 0)
        #if os(Linux)
        // The Linux main actor can run on a worker, where cleanup is enqueued.
        let deferred = !Thread.isMainThread
        #endif
        cleanup = nil
        #expect(released == nil)
        #if os(Linux)
        if deferred {
            await waitForCleanup(counter)
        }
        #endif
        #expect(counter.calls == 1)
    }

    @Test func `background teardown performs cleanup on the main actor once`() async {
        let counter = CleanupCounter()
        await Task.detached {
            Self.dropFromBackground(counter)
        }.value
        await waitForCleanup(counter)
        #expect(counter.calls == 1)
    }

    private func waitForCleanup(_ counter: CleanupCounter) async {
        // Yield the main actor until the deinit-enqueued hop runs.
        // Bounded spin, no wall-clock sleeps.
        for _ in 0 ..< 1000 where counter.calls == 0 {
            await Task.yield()
        }
    }

    private nonisolated static func dropFromBackground(_ counter: CleanupCounter) {
        #expect(!Thread.isMainThread)
        let cleanup = MainActorCleanup {
            MainActor.preconditionIsolated()
            counter.calls += 1
        }
        withExtendedLifetime(cleanup) {}
    }
}

@MainActor
private final class CleanupCounter {
    var calls = 0
}
