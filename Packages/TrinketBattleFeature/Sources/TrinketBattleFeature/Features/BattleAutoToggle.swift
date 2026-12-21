import SwiftUI
import TrinketDesignSystem
import TrinketFeatureSupport

struct BattleAutoToggle: View {
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    let battleSession: BattleSession
    let input: BattleViewInput

    var body: some View {
        let mode = battleSession.autoBattleMode
        Button {
            input.perform { $0.autoBattleMode = $0.autoBattleMode.next }
        } label: {
            Image(systemName: "arrow.trianglehead.2.clockwise.rotate.90")
                .resizable()
                .scaledToFit()
                .frame(width: 32, height: 32)
                .symbolEffect(.rotate, options: .speed(mode == .fast ? 1.5 : 0.75), isActive: mode != .off && !reduceMotion)
                .overlay {
                    if mode != .off {
                        Text(verbatim: mode == .fast ? "2×" : "1×")
                            .trinketTypography(.badge)
                            .lineLimit(1)
                            .minimumScaleFactor(0.5)
                            .frame(width: 17)
                            .monospacedDigit()
                    }
                }
                .foregroundStyle(mode == .off ? TrinketDesign.Colors.accent : TrinketDesign.Colors.accentEmphasized)
                .accessibilityHidden(true)
        }
        .accessibilityLabel(Text(L10n.ui_battleautotoggle_auto_02862))
        .accessibilityValue(Text(verbatim: mode == .off ? "" : (mode == .fast ? "2×" : "1×")))
        .accessibilityAddTraits(mode == .off ? [] : .isSelected)
        .accessibilityIdentifier(AccessibilityID.Battle.autoBattleToggle)
    }
}

struct BattleAutoPauseNotice: View {
    let playManually: () -> Void
    let retreat: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: TrinketDesign.Spacing.small) {
            Text(L10n.ui_battleview_auto_battle_paused)
                .trinketTypography(.rowTitle)
            Text(L10n.ui_battleview_auto_battle_paused_message)
                .trinketTypography(.body)
                .foregroundStyle(.secondary)
                .accessibilityIdentifier(AccessibilityID.Battle.autoBattlePauseMessage)
            ViewThatFits(in: .horizontal) {
                HStack { actions }
                VStack(alignment: .leading) { actions }
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(TrinketDesign.Spacing.medium)
        .trinketSurface(.secondary)
        .padding(.horizontal, TrinketDesign.Spacing.medium)
        .padding(.vertical, TrinketDesign.Spacing.small)
    }

    @ViewBuilder
    private var actions: some View {
        Button(action: playManually) {
            Text(L10n.ui_battleview_play_manually)
        }
        .trinketPrimaryActionButton()
        .accessibilityIdentifier(AccessibilityID.Battle.autoBattlePlayManually)
        Button(role: .destructive, action: retreat) {
            Text(L10n.ui_battleview_retreat_e6e5c)
        }
        .trinketSecondaryActionButton(tint: TrinketDesign.Colors.destructive)
        .accessibilityIdentifier(AccessibilityID.Battle.retreat)
    }
}
