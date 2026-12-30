import SwiftUI
import TrinketAppState
import TrinketContent
import TrinketPersistence

/// Asks once before putting progress back into iCloud after it disappears.
/// Keeping it on this device is the default because the player may have
/// deleted the data deliberately.
struct CloudSaveLossPrompt: ViewModifier {
    @Environment(AppState.self) private var appState
    @Environment(PlayerSaveStore.self) private var playerSave
    @Environment(\.isLaunchPresentationReady) private var isLaunchPresentationReady
    @Environment(\.scenePhase) private var scenePhase

    private var isPresented: Bool {
        guard let loss = playerSave.cloudSaveLoss, !loss.keepsLocal else { return false }
        return isLaunchPresentationReady && scenePhase == .active
            && playerSave.starterSelection.phase == .complete
            && !appState.play.isGameplayActive && !playerSave.isRetryingSaveAction
    }

    func body(content: Content) -> some View {
        let wasDeleted = playerSave.cloudSaveLoss?.wasDeletedByPlayer == true
        content
            // FailurePresentationCheck: allow - The player must consent before deleted iCloud progress is uploaded again
            .alert(
                Text(wasDeleted ? L10n.ui_cloudsaveloss_deleted_title : L10n.ui_cloudsaveloss_missing_title),
                isPresented: Binding(get: { isPresented }, set: { _ in }),
            ) {
                Button(String(localized: L10n.ui_cloudsaveloss_keep_on_device), role: .cancel) {
                    appState.resolveCloudSaveLoss(uploads: false)
                }
                .keyboardShortcut(.defaultAction)
                Button(String(localized: L10n.ui_cloudsaveloss_upload)) {
                    appState.resolveCloudSaveLoss(uploads: true)
                }
            } message: {
                Text(L10n.ui_cloudsaveloss_message)
            }
    }
}
