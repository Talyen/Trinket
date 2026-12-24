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
}
