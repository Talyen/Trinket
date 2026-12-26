import Foundation
#if canImport(os)
import os
#endif

package enum ReactionScope {
    /// Retained damage and DoT chain budget. Automatic card plays keep their
    /// existing separate bound on BattleState; limits are independent of stack size.
    package static let maxDepth = 10
    package static let maxDoTMirrorChainDepth = 5

    #if canImport(os)
    package static let logger = Logger(subsystem: "com.trinket.battle", category: "ReactionScope")
    #endif

    package static func capHit(site: String, depth: Int) {
        #if canImport(os)
        logger
            .fault(
                "ReactionScope: \(site, privacy: .public) hit cap \(maxDepth) at depth \(depth, privacy: .public): possible infinite loop",
            )
        #endif
        #if DEBUG
        if !isRunningTests {
            assertionFailure("ReactionScope: \(site) hit cap \(maxDepth): possible infinite loop")
        }
        #endif
    }

    private static var isRunningTests: Bool {
        #if os(Linux)
        if ProcessInfo.processInfo.arguments.first?.hasSuffix("Tests-test-runner") == true {
            return true
        }
        #endif
        #if canImport(ObjectiveC)
        if NSClassFromString("XCTestCase") != nil || NSClassFromString("XCTest") != nil {
            return true
        }
        #endif
        return ProcessInfo.processInfo.environment["XCTestConfigurationFilePath"] != nil
            || ProcessInfo.processInfo.environment["XCTestBundlePath"] != nil
            || ProcessInfo.processInfo.environment["SWIFT_TESTING_ENTRY_POINT"] != nil
            || ProcessInfo.processInfo.arguments.contains(where: { $0.contains("Testing") || $0.contains("xctest") })
    }
}
