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
    @AppStorage("requestedChapterOneReview") private var legacyRequest = false
    @AppStorage("reviewRequestCount") private var requestCount = 0
    @AppStorage("lastReviewRequestTime") private var lastRequestTime = 0.0
    @State private var pending = false

    let showingPartyPicker: Bool

    private var onCampaignList: Bool {
        play.shellSession.selectedTab == .play && play.shellSession.playPath.last == .campaign
    }

    private var eligible: Bool {
        let days: Double
        switch requestCount {
        case 0: return !legacyRequest
        case 1: days = 7
        case 2: days = 30
        default: return false
        }
        return Date.now.timeIntervalSince1970 - lastRequestTime >= days * 86400
    }

    private var ready: Bool {
        pending && eligible && !showingPartyPicker && onCampaignList && scenePhase == .active
            && !play.isGameplayActive && play.researchCompletionIDs.isEmpty
            && !isPlayDetailPresented && play.playerSave.lastPersistenceError == nil
    }

    func body(content: Content) -> some View {
        content
            .onAppear {
                // Older builds recorded the attempt without a date. Start its cooldown now.
                if legacyRequest, requestCount == 0 {
                    lastRequestTime = Date.now.timeIntervalSince1970
                    requestCount = 1
                }
            }
            .onChange(of: play.reviewMilestoneID) { _, id in
                pending = id != nil && eligible && onCampaignList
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
                lastRequestTime = Date.now.timeIntervalSince1970
                requestCount += 1
                requestReview()
            }
    }
}
