import StoreKit
import SwiftUI
import TrinketAppState
import TrinketPersistence

struct ChapterReviewPrompt: ViewModifier {
    @Environment(PlaySession.self) private var play
    @Environment(\.isBattleActive) private var isBattleActive
    @Environment(\.isPlayDetailPresented) private var isPlayDetailPresented
    @Environment(\.requestReview) private var requestReview
    @Environment(\.scenePhase) private var scenePhase
    @AppStorage("requestedChapterOneReview") private var hasRequested = false
    @State private var pending = false

    let showingPartyPicker: Bool

    private var onCampaignList: Bool {
        play.shellSession.selectedTab == .play && play.shellSession.playPath.last == .campaign
    }

    private var ready: Bool {
        pending && !hasRequested && !showingPartyPicker && onCampaignList && scenePhase == .active
            && !play.isGameplayActive && play.researchCompletionIDs.isEmpty
            && !isPlayDetailPresented && play.playerSave.lastPersistenceError == nil
    }

    func body(content: Content) -> some View {
        content
            .onChange(of: play.firstChapterVictoryID) { _, id in
                pending = id != nil && !hasRequested && onCampaignList
            }
            .onChange(of: onCampaignList) { _, visible in
                if !visible {
                    pending = false
                }
            }
            .onChange(of: isBattleActive) { _, active in
                if active {
                    pending = false
                }
            }
            .onDisappear { pending = false }
            .task(id: ready) {
                guard ready else { return }
                // Allow the reward or talent sheet to finish dismissing.
                do { try await Task.sleep(for: .seconds(2)) } catch { return }
                guard !Task.isCancelled, ready else { return }
                pending = false
                hasRequested = true
                requestReview()
            }
    }
}
