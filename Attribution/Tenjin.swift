#if !TRINKET_TENJIN || !DEBUG || !targetEnvironment(simulator)
#error("Tenjin is restricted to the isolated Debug simulator project.")
#endif
import TenjinSDK
import UIKit

@MainActor
enum TenjinPilot {
    /// Only run on the simulator registered in Tenjin's test-device list.
    @discardableResult
    static func connect(environment: [String: String] = ProcessInfo.processInfo.environment) -> Bool {
        guard let vendor = UIDevice.current.identifierForVendor,
              let registered = environment["TRINKET_TENJIN_TEST_IDFV"],
              UUID(uuidString: registered) == vendor,
              let key = environment["TRINKET_TENJIN_SDK_KEY"],
              !key.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return false }

        _ = TenjinSDK.getInstance(key)
        TenjinSDK.opt(inParams: ["developer_device_id"])
        TenjinSDK.optOutGoogleDMA()
        TenjinSDK.disableAutoPurchaseTracking()
        TenjinSDK.disableAutoSubscriptionTracking()
        TenjinSDK.connect()
        return true
    }
}
