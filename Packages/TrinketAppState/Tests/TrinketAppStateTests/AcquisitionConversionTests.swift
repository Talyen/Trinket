import Foundation
import Testing
@testable import TrinketAppState

@MainActor
struct AcquisitionConversionTests {
    @Test
    func `old deliveries and duplicate opens cannot replay a paid conversion`() async throws {
        let name = UUID().uuidString
        let defaults = try #require(UserDefaults(suiteName: name))
        defer { defaults.removePersistentDomain(forName: name) }
        var events: [AcquisitionConversion.Milestone] = []
        let writer = AcquisitionConversion(defaults: defaults) { events.append($0) }
        writer.start()
        writer.paidUnlock(on: .distantPast)
        await writer.update?.value
        #expect(events == [.opened])
        writer.paidUnlock(on: .now)
        writer.paidUnlock(on: .now)
        await writer.update?.value
        let relaunched = AcquisitionConversion(defaults: defaults) { events.append($0) }
        relaunched.start()
        relaunched.paidUnlock(on: .now)
        await relaunched.update?.value
        #expect(events == [.opened, .paid])
    }

    @Test
    func `a failed purchase signal retries without downgrading to open`() async throws {
        let name = UUID().uuidString
        let defaults = try #require(UserDefaults(suiteName: name))
        defer { defaults.removePersistentDomain(forName: name) }
        let writer = AcquisitionConversion(defaults: defaults) { _ in throw CancellationError() }
        writer.start()
        writer.paidUnlock(on: .now)
        await writer.update?.value
        var events: [AcquisitionConversion.Milestone] = []
        let retry = AcquisitionConversion(defaults: defaults) { events.append($0) }
        retry.start()
        await retry.update?.value
        #expect(events == [.paid])
    }

    @Test
    func `foreground retries a failed unlock once without another launch`() async throws {
        let name = UUID().uuidString
        let defaults = try #require(UserDefaults(suiteName: name))
        defer { defaults.removePersistentDomain(forName: name) }
        var events: [AcquisitionConversion.Milestone] = []
        let writer = AcquisitionConversion(defaults: defaults) { milestone in
            events.append(milestone)
            if events.count == 2 {
                throw CancellationError()
            }
        }
        let store = FullGameStore(storefront: FullGameStorefront(
            startAttribution: { writer.start() },
            currentOwnership: { .free },
            observeUpdates: { _ in },
            recoverUnfinished: { _ in },
            loadProduct: { nil },
            sync: {},
        ))
        await store.start()
        await writer.update?.value
        writer.paidUnlock(on: .now)
        await writer.update?.value
        for _ in 0 ..< 2 {
            await store.refreshOwnership()
            await writer.update?.value
        }
        #expect(events == [.opened, .paid, .paid])
    }

    @Test
    func `transient failures retry once in session and a purchase supersedes a failed open`() async throws {
        let name = UUID().uuidString
        let defaults = try #require(UserDefaults(suiteName: name))
        defer { defaults.removePersistentDomain(forName: name) }
        var events: [AcquisitionConversion.Milestone] = []
        let writer = AcquisitionConversion(defaults: defaults, retryDelay: .zero) { milestone in
            events.append(milestone)
            if events.count < 3 {
                throw URLError(.timedOut)
            }
        }
        writer.start()
        await writer.update?.value
        await writer.retry?.value
        await writer.update?.value
        #expect(events == [.opened, .opened])
        #expect(writer.retry == nil)
        writer.paidUnlock(on: .now)
        await writer.update?.value
        writer.start()
        await writer.update?.value
        #expect(events == [.opened, .opened, .paid])
    }

    @Test
    func `a paid conversion retries without another foreground and survives duplicate delivery`() async throws {
        let name = UUID().uuidString
        let defaults = try #require(UserDefaults(suiteName: name))
        defer { defaults.removePersistentDomain(forName: name) }
        var events: [AcquisitionConversion.Milestone] = []
        let writer = AcquisitionConversion(defaults: defaults, retryDelay: .zero) { milestone in
            events.append(milestone)
            if events.count == 2 {
                throw URLError(.timedOut)
            }
        }
        writer.start()
        await writer.update?.value
        writer.paidUnlock(on: .now)
        await writer.update?.value
        await writer.retry?.value
        await writer.update?.value
        #expect(events == [.opened, .paid, .paid])
        writer.paidUnlock(on: .now)
        await writer.update?.value
        #expect(events.count == 3)
    }

    @Test
    func `a purchase arriving during the open retry gets its own retry`() async throws {
        let name = UUID().uuidString
        let defaults = try #require(UserDefaults(suiteName: name))
        defer { defaults.removePersistentDomain(forName: name) }
        var events: [AcquisitionConversion.Milestone] = []
        weak var current: AcquisitionConversion?
        let writer = AcquisitionConversion(defaults: defaults, retryDelay: .zero) { milestone in
            events.append(milestone)
            if events.count == 2 {
                current?.paidUnlock(on: .now)
            }
            if events.count < 4 {
                throw URLError(.timedOut)
            }
        }
        current = writer
        writer.start()
        for _ in 0 ..< 3 {
            await writer.update?.value
            await writer.retry?.value
        }
        #expect(events == [.opened, .opened, .paid, .paid])
        #expect(writer.retry == nil)
    }
}
