#if !TRINKET_OWNER || !TRINKET_TENJIN_OWNER || !DEBUG || targetEnvironment(simulator)
#error("Only for a private Debug build on the owner's iPhone.")
#endif
import AppTrackingTransparency
import SwiftUI
import TenjinSDK

@MainActor
struct OwnerConnection: ViewModifier {
    @State private var key = ""
    @State private var visible = true
    @State private var busy = false
    @State private var status = "Private Tenjin test"
    @AppStorage("tenjinOwnerConnectionAttempted") private var attempted = false

    func body(content: Content) -> some View {
        content.sheet(isPresented: $visible) {
            Form {
                Text(verbatim: status)
                if !attempted {
                    Text(
                        verbatim: "Only continue when the install postback is ready. Tenjin and TikTok may use this phone’s identifiers and IP address for ad measurement.",
                    )
                    SecureField("Tenjin SDK key", text: $key)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                    Button("Connect once") { Task { await connect() } }
                        .disabled(busy || key.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                } else {
                    Text(verbatim: "One connection attempted. Check Tenjin for receipt and turn off the postback.")
                }
                Button("Close") { visible = false }
            }
            .onDisappear { key = "" }
        }
    }

    private func connect() async {
        guard !busy, !attempted else { return }
        busy = true
        defer { busy = false }
        let token = key.trimmingCharacters(in: .whitespacesAndNewlines)
        key = ""
        guard !token.isEmpty, await ATTrackingManager.requestTrackingAuthorization() == .authorized,
              visible, ATTrackingManager.trackingAuthorizationStatus == .authorized else {
            status = "No connection. Permission unavailable or form closed."
            return
        }
        attempted = true
        _ = TenjinSDK.getInstance(token)
        TenjinSDK.optOutGoogleDMA()
        TenjinSDK.disableAutoPurchaseTracking()
        TenjinSDK.disableAutoSubscriptionTracking()
        TenjinSDK.connect()
        status = "Connection requested"
    }
}
