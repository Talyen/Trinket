#if !TRINKET_OWNER || !DEBUG || targetEnvironment(simulator)
#error("Requires a private Debug build on a physical device.")
#endif
import AppTrackingTransparency
import SwiftUI
import TikTokBusinessSDK

/// Private device only. One explicitly consented owner action, never an install or purchase.
@MainActor
struct OwnerConnection: ViewModifier {
    @State private var secret = ""
    @State private var appID = ProcessInfo.processInfo.environment["TRINKET_TIKTOK_APP_ID"] ?? ""
    @State private var status = "Connect this developer session"
    @State private var busy = false
    @State private var visible = true

    func body(content: Content) -> some View {
        content.sheet(isPresented: $visible) {
            Form {
                Section {
                    Text(verbatim: status)
                    Text(
                        verbatim: "If you allow tracking, TikTok gets device identifiers, diagnostics and one OwnerSession event for ad measurement. No install or purchase will be reported.",
                    )
                    TextField("TikTok App ID", text: $appID).keyboardType(.numberPad)
                    SecureField("App Secret", text: $secret)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                    Button("Continue") { Task { await connect() } }
                        .disabled(busy || appID.count < 15 || !appID.allSatisfy(\.isNumber) || secret.isEmpty)
                    Button("Close") { visible = false }
                }
            }
            .onDisappear { secret = "" }
        }
    }

    private func connect() async {
        guard !busy else { return }
        busy = true
        let token = secret.trimmingCharacters(in: .whitespacesAndNewlines)
        let identifier = appID
        secret = ""
        guard !token.isEmpty, await ATTrackingManager.requestTrackingAuthorization() == .authorized,
              visible, ATTrackingManager.trackingAuthorizationStatus == .authorized else {
            status = "No connection. Tracking permission was not granted or the form was closed."
            busy = false
            return
        }
        guard let config = TikTokConfig(accessToken: token, appId: "6811284921", tiktokAppId: identifier) else {
            status = "Invalid configuration."
            busy = false
            return
        }
        config.disableAutomaticTracking()
        config.disableInstallTracking()
        config.disableLaunchTracking()
        config.disableRetentionTracking()
        config.disablePaymentTracking()
        config.disableAutoEnhancedDataPostbackEvent()
        config.disableSKAdNetworkSupport()
        status = "Connecting to TikTok…"
        TikTokBusiness.initializeSdk(config) { success, _ in
            Task { @MainActor in
                guard success, visible, ATTrackingManager.trackingAuthorizationStatus == .authorized else {
                    status = "Initialization failed. Close and relaunch."
                    return
                }
                TikTokBusiness.trackTTEvent(TikTokBaseEvent(eventName: "OwnerSession"))
                TikTokBusiness.explicitlyFlush()
                status = "OwnerSession queued. Check Events Manager for receipt."
            }
        }
    }
}
