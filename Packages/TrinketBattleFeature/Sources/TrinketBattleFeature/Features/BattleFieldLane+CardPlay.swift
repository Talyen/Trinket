import Accessibility
import BattleEngine
import SwiftUI

extension BattleFieldLane {
    var input: BattleViewInput {
        BattleViewInput(session: battleSession, presentation: presentation)
    }

    var autoBattleTaskID: String {
        "\(input.isCurrent)-\(battleSession.isAutoBattleEnabled)-\(configuration.id.uuidString)"
    }

    func playAutoBattleCard(_ card: BattleCard, handFrame: CGRect) -> Bool {
        guard input.isCurrent, !Task.isCancelled, battleSession.isAutoBattleEnabled,
              var request = activationRequest(for: card, handFrame: handFrame)
        else { return false }
        request.isFastAutoPlay = battleSession.autoBattleMode == .fast
        input.perform { $0.beginCardCue(card, mode: .pressPreview) }
        let didPlay = playCard(card, request: request, isAutomatic: true)
        if !didPlay {
            cancelCardLift(for: card)
        }
        return didPlay
    }

    func playCard(_ card: BattleCard, request: CardActivationRequest, isAutomatic: Bool = false) -> Bool {
        let outcome = input.perform { session in
            session.playCard(cardID: card.id, isAutomatic: isAutomatic) { events in
                guard !isAutomatic, voiceOverEnabled, input.isCurrent else { return }
                let summary = BattleLogProjection.entries(from: events)
                    .map { $0.localizedText(locale: locale) }
                    .filter { !$0.isEmpty }
                    .joined(separator: "\n")
                if !summary.isEmpty {
                    AccessibilityNotification.Announcement(summary).post()
                }
            }
        }
        guard outcome == .committed else { return false }
        castPresentation.append(request, playback: presentation.cardPlayback)
        return true
    }

    func cancelCardLift(for card: BattleCard) {
        input.perform { $0.cancelCardCue(card) }
    }

    private func activationRequest(
        for card: BattleCard,
        handFrame: CGRect,
    ) -> CardActivationRequest? {
        let hand = presentation.hand
        guard let index = hand.firstIndex(where: { $0.id == card.id }) else { return nil }
        return CardActivationRequest.tapRequest(
            for: card,
            index: index,
            cardCount: hand.count,
            handFrame: handFrame,
            isPad: BattleHandLayout.usesPadSizing,
        )
    }
}
