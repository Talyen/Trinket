import CloudKit
#if TRINKET_FIRST_OPEN || TRINKET_FIRST_OPEN_CANDIDATE
import FirebaseCore

#if TRINKET_FIRST_OPEN && (!DEBUG || !targetEnvironment(simulator))
#error("The Firebase first-open diagnostic requires a Debug simulator build.")
#endif
#endif
import os
import TrinketAppState
import TrinketPersistence
import UIKit

private let cloudNotificationLogger = Logger(
    subsystem: PlayerSaveDefaults.loggingSubsystem,
    category: "CloudNotification",
)

/// Stays on the main actor because PlayerSaveStore is @MainActor-bound;
/// moving sync off-actor would require a larger persistence refactor.
@MainActor
final class CloudNotificationDelegate: NSObject, UIApplicationDelegate {
    weak var store: PlayerSaveStore?

    func application(
        _ application: UIApplication,
        didFinishLaunchingWithOptions _: [UIApplication.LaunchOptionsKey: Any]? = nil,
    ) -> Bool {
        #if TRINKET_TENJIN
        TenjinPilot.connect()
        #endif
        #if TRINKET_FIRST_OPEN
        // Let Analytics generate first_open on a fresh install. Never synthesize a conversion.
        if ProcessInfo.processInfo.arguments.contains("-FIRDebugEnabled") {
            FirebaseApp.configure()
        }
        #elseif TRINKET_FIRST_OPEN_CANDIDATE
        // Owner-only Release configuration. Keep developer events out of bidding.
        let arguments = ProcessInfo.processInfo.arguments
        if arguments.contains("-TrinketMeasureFirstOpen"),
           arguments.contains("-FIRDebugDisabled"),
           !arguments.contains("-FIRDebugEnabled"),
           !arguments.contains("-FIRAnalyticsDebugEnabled") {
            FirebaseApp.configure()
        }
        #endif
        if !AppEnvironment.shared.disableCloudSync {
            application.registerForRemoteNotifications()
        }
        return true
    }

    /// Declared before the first window exists. Asking a scene to lock or rotate while
    /// it is still opening can leave iOS 26 showing a black screen.
    func application(
        _: UIApplication,
        supportedInterfaceOrientationsFor _: UIWindow?,
    ) -> UIInterfaceOrientationMask {
        if #available(iOS 27.1, *) {
            .all
        } else {
            .portrait
        }
    }

    func application(
        _: UIApplication,
        didReceiveRemoteNotification userInfo: [AnyHashable: Any],
    ) async -> UIBackgroundFetchResult {
        guard let notification = CKNotification(fromRemoteNotificationDictionary: userInfo),
              notification.containerIdentifier == PlayerSaveStore.cloudKitContainerIdentifier
        else { return .noData }
        guard let store, let sync = store.cloudSync else {
            cloudNotificationLogger.error("Cloud push ignored: no store or sync available.")
            return .noData
        }
        let generation = store.currentSave.sessionGeneration
        guard await sync.synchronize() else {
            cloudNotificationLogger.error("Cloud push sync failed.")
            return .failed
        }
        return Self.fetchResult(
            generationBefore: generation,
            generationAfter: store.currentSave.sessionGeneration,
        )
    }

    /// Pure fetch-result decision, extracted for tests: `.newData` only when
    /// sync actually advanced the save generation.
    static func fetchResult(generationBefore: UInt64, generationAfter: UInt64) -> UIBackgroundFetchResult {
        generationAfter == generationBefore ? .noData : .newData
    }
}
