import StoreKit
import SwiftUI
import TrinketAppState
import TrinketCore
import TrinketDesignSystem
import TrinketFeatureSupport

struct FullGameOfferView: View {
    @Environment(\.locale) private var locale
    @Environment(\.layoutDirection) private var layoutDirection
    @Environment(FullGameStore.self) private var store
    @Environment(\.dismiss) private var dismiss
    @ScaledMetric(relativeTo: .subheadline) private var columnWidth: CGFloat = 88
    @ScaledMetric(relativeTo: .subheadline) private var benefitIconSize: CGFloat = 26

    let artwork: FullGameOfferArtwork?

    var body: some View {
        ZStack(alignment: .bottom) {
            artwork
                .ignoresSafeArea()
            ViewThatFits(in: .vertical) {
                FullGameAnchoredLayout {
                    ScrollView { benefits }
                        .scrollBounceBehavior(.basedOnSize)
                    purchaseArea
                }
                // When even the footer would be clipped, let the whole offer scroll.
                ScrollView {
                    VStack(spacing: TrinketDesign.Spacing.large) {
                        benefits
                        purchaseArea
                    }
                }
            }
            .padding(TrinketDesign.Spacing.large)
            .frame(maxWidth: 520)
            .trinketMaterial(.frostedPanel, cornerRadius: TrinketDesign.Corners.card)
            .padding(.horizontal, TrinketDesign.Spacing.medium)
            .padding(.vertical, TrinketDesign.Spacing.small)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottom)
        .trinketScreenBackground()
        .navigationBarTitleDisplayMode(.inline)
        .toolbarBackground(.hidden, for: .navigationBar)
        .toolbar {
            ToolbarItem(placement: .cancellationAction) {
                Button { dismiss() } label: {
                    Label(String(localized: L10n.ui_fullgameofferview_close_7d9eb), systemImage: "xmark")
                }
                .labelStyle(.iconOnly)
                .accessibilityIdentifier(AccessibilityID.FullGame.close)
            }
        }
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier(AccessibilityID.FullGame.offer)
        .task { await store.loadProduct() }
        .onChange(of: store.ownership) { _, ownership in
            if ownership.access.hasFullGame {
                dismiss()
            }
        }
    }

    private var benefits: some View {
        VStack(spacing: TrinketDesign.Spacing.large) {
            Text(L10n.ui_fullgameofferview_keep_exploring_2c443)
                .trinketTypography(.sectionTitle)
                .multilineTextAlignment(.center)
                .accessibilityAddTraits(.isHeader)
                .accessibilityIdentifier(AccessibilityID.FullGame.hero)
            ViewThatFits(in: .horizontal) {
                HStack(alignment: .top, spacing: TrinketDesign.Spacing.small) {
                    benefitItems(compact: true)
                }
                VStack(alignment: .leading, spacing: TrinketDesign.Spacing.medium) {
                    benefitItems(compact: false)
                }
            }
        }
        .frame(maxWidth: .infinity)
    }

    @ViewBuilder
    private func benefitItems(compact: Bool) -> some View {
        benefit(Text(L10n.ui_fullgameofferview_all_chapters_modes_bbd59), icon: .system("map.fill"), compact: compact)
        if compact {
            Divider()
        }
        benefit(Text(L10n.ui_fullgameofferview_every_hero_companion_4d884), icon: .system("person.2.fill"), compact: compact)
        if compact {
            Divider()
        }
        benefit(Text(L10n.ui_fullgameofferview_includes_all_future_content_7311b), icon: .system("sparkles"), compact: compact)
    }

    private func benefit(_ title: Text, icon: GameIcon, compact: Bool) -> some View {
        let layout = compact
            ? AnyLayout(VStackLayout(spacing: TrinketDesign.Spacing.small))
            : AnyLayout(HStackLayout(spacing: TrinketDesign.Spacing.medium))
        return layout {
            GameIconImage(icon)
                .trinketTypography(.sectionTitle)
                .foregroundStyle(TrinketDesign.Colors.accent)
                .frame(width: benefitIconSize, height: benefitIconSize)
                .accessibilityHidden(true)
            title
                .trinketTypography(compact ? .cardLabel : .body)
                .multilineTextAlignment(compact ? .center : .leading)
                .fixedSize(horizontal: false, vertical: true)
        }
        .frame(
            minWidth: compact ? columnWidth : nil,
            idealWidth: compact ? columnWidth : nil,
            maxWidth: compact ? .infinity : nil,
        )
    }

    private var purchaseArea: some View {
        VStack(spacing: TrinketDesign.Spacing.small) {
            if store.ownership.access.hasFullGame {
                Button(String(localized: L10n.ui_fullgameofferview_full_game_purchased_51dc5)) { dismiss() }
                    .frame(maxWidth: .infinity)
                    .trinketPrimaryActionButton()
            } else if let product = store.product {
                ProductView(product)
                    .productViewStyle(FullGameProductStyle(
                        isPurchasing: store.isPurchasing,
                        locale: locale,
                        beginPurchase: store.purchaseStarted,
                    ))
                    .disabled(store.isRestoring || store.ownership == .checking)
                    .onInAppPurchaseCompletion { _, result in await store.purchaseCompleted(result) }
            } else if store.isLoading {
                ProgressView()
                    .trinketTypography(.body)
                    .frame(maxWidth: .infinity)
            } else {
                Button(String(localized: L10n.ui_fullgameofferview_retry_94208)) { Task { await store.loadProduct() } }
                    .frame(maxWidth: .infinity)
                    .trinketPrimaryActionButton(accessibilityIdentifier: AccessibilityID.FullGame.retry)
            }

            FullGameOutcomeMessage(outcome: store.outcome)
            purchaseSupport
        }
    }

    private var purchaseSupport: some View {
        VStack(spacing: TrinketDesign.Spacing.small) {
            FullGameSupportLayout(layoutDirection: layoutDirection) {
                restoreButton
                privacyLink
            }
            Label(String(localized: L10n.ui_fullgameofferview_family_sharing_ba974), systemImage: "person.2")
                .trinketTypography(.secondaryBody)
                .fixedSize(horizontal: false, vertical: true)
        }
        // Secondary text is too faint over the frosted panel; size alone keeps it subordinate.
        .foregroundStyle(.primary)
    }

    private var restoreButton: some View {
        Button {
            Task { await store.restore() }
        } label: {
            HStack {
                if store.isRestoring {
                    ProgressView()
                }
                Text(L10n.ui_fullgameofferview_restore_purchases_16351)
                    .trinketTypography(.secondaryBody)
            }
            .frame(minHeight: 44)
            .contentShape(.rect)
        }
        .disabled(store.isRestoring || store.isPurchasing)
        .accessibilityIdentifier(AccessibilityID.FullGame.restore)
    }

    private var privacyLink: some View {
        Link(destination: TrinketPublicPages.privacy) {
            Text(L10n.ui_fullgameofferview_privacy_54a57)
                .trinketTypography(.secondaryBody)
                .frame(minWidth: 44, minHeight: 44)
                .contentShape(.rect)
        }
        .accessibilityIdentifier(AccessibilityID.FullGame.privacy)
    }
}

/// Keeps the purchase controls anchored and gives the benefits only the height they need or can have.
private struct FullGameAnchoredLayout: Layout {
    private let spacing = TrinketDesign.Spacing.large
    private let minimumBenefitsHeight: CGFloat = 88

    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache _: inout ()) -> CGSize {
        let sizes = sizes(proposal: proposal, subviews: subviews)
        return CGSize(
            width: proposal.width ?? max(sizes.benefits.width, sizes.controls.width),
            height: sizes.benefits.height + spacing + sizes.controls.height,
        )
    }

    func placeSubviews(in bounds: CGRect, proposal _: ProposedViewSize, subviews: Subviews, cache _: inout ()) {
        let sizes = sizes(proposal: ProposedViewSize(bounds.size), subviews: subviews)
        subviews[0].place(
            at: CGPoint(x: bounds.midX, y: bounds.minY),
            anchor: .top,
            proposal: ProposedViewSize(width: bounds.width, height: sizes.benefits.height),
        )
        subviews[1].place(
            at: CGPoint(x: bounds.midX, y: bounds.maxY),
            anchor: .bottom,
            proposal: ProposedViewSize(width: bounds.width, height: sizes.controls.height),
        )
    }

    private func sizes(proposal: ProposedViewSize, subviews: Subviews) -> (benefits: CGSize, controls: CGSize) {
        let natural = ProposedViewSize(width: proposal.width, height: nil)
        var benefits = subviews[0].sizeThatFits(natural)
        let controls = subviews[1].sizeThatFits(natural)
        // Without a height limit, report the smallest usable size so ViewThatFits can choose this layout.
        let available = (proposal.height ?? 0) - spacing - controls.height
        benefits.height = min(benefits.height, max(available, minimumBenefitsHeight))
        return (benefits, controls)
    }
}

private struct FullGameSupportLayout: Layout {
    let layoutDirection: LayoutDirection

    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache _: inout ()) -> CGSize {
        let sizes = subviews.map { $0.sizeThatFits(.unspecified) }
        let rowWidth = sizes.reduce(0) { $0 + $1.width } + TrinketDesign.Spacing.medium
        let width = proposal.width ?? rowWidth
        if rowWidth <= width {
            return CGSize(width: rowWidth, height: sizes.map(\.height).max() ?? 0)
        }
        let heights = subviews.map { $0.sizeThatFits(ProposedViewSize(width: width, height: nil)).height }
        return CGSize(width: width, height: heights.reduce(0, +) + TrinketDesign.Spacing.small)
    }

    func placeSubviews(in bounds: CGRect, proposal _: ProposedViewSize, subviews: Subviews, cache _: inout ()) {
        let sizes = subviews.map { $0.sizeThatFits(.unspecified) }
        let rowWidth = sizes.reduce(0) { $0 + $1.width } + TrinketDesign.Spacing.medium
        if rowWidth <= bounds.width {
            var x = bounds.midX - rowWidth / 2
            let indices = layoutDirection == .rightToLeft ? Array(subviews.indices.reversed()) : Array(subviews.indices)
            for index in indices {
                subviews[index].place(
                    at: CGPoint(x: x, y: bounds.midY),
                    anchor: .leading,
                    proposal: ProposedViewSize(sizes[index]),
                )
                x += sizes[index].width + TrinketDesign.Spacing.medium
            }
        } else {
            var y = bounds.minY
            for subview in subviews {
                let size = subview.sizeThatFits(ProposedViewSize(width: bounds.width, height: nil))
                subview.place(
                    at: CGPoint(x: bounds.midX, y: y),
                    anchor: .top,
                    proposal: ProposedViewSize(width: bounds.width, height: size.height),
                )
                y += size.height + TrinketDesign.Spacing.small
            }
        }
    }
}

private struct FullGameProductStyle: ProductViewStyle {
    let isPurchasing: Bool
    let locale: Locale
    let beginPurchase: () -> Bool

    func makeBody(configuration: Configuration) -> some View {
        if let product = configuration.product {
            Button {
                guard beginPurchase() else { return }
                configuration.purchase()
            } label: {
                HStack {
                    if isPurchasing {
                        ProgressView()
                    }
                    Text(verbatim: LocalizedGameText(
                        L10n.ui_fullgameofferview_unlock_full_game_1_b6d50(product.displayPrice),
                        locale: locale,
                    ).text)
                        .trinketTypography(.sectionTitle)
                        .fixedSize(horizontal: false, vertical: true)
                }
                .frame(maxWidth: .infinity)
            }
            .disabled(isPurchasing || !AppStore.canMakePayments)
            .trinketPrimaryActionButton(accessibilityIdentifier: AccessibilityID.FullGame.purchase)
        }
    }
}

enum TrinketPublicPages {
    static let review = URL(string: "https://apps.apple.com/app/id6811284921?action=write-review")!
    static let privacy = URL(string: "https://trinketrpg.com/privacy.html")!
    static let support = URL(string: "https://trinketrpg.com/support.html")!
}

struct FullGameOutcomeMessage: View {
    let outcome: FullGameStore.Outcome?

    var body: some View {
        if let outcome {
            Text(message(for: outcome))
                .accessibilityIdentifier(AccessibilityID.FullGame.outcome)
                .trinketTypography(.caption)
                .fixedSize(horizontal: false, vertical: true)
        }
    }

    private func message(for outcome: FullGameStore.Outcome) -> String {
        switch outcome {
        case .pricingUnavailable:
            String(localized: L10n.ui_fullgameofferview_pricing_is_unavailable_try_again_cf1d2)
        case .pendingApproval:
            String(localized: L10n.ui_fullgameofferview_waiting_for_approval_full_game_will_unlock_wh_6334b)
        case .restoreFailed:
            String(localized: L10n.ui_fullgameofferview_couldn_t_restore_purchases_please_try_again_7c988)
        case .noPurchaseFound:
            String(localized: L10n.ui_fullgameofferview_no_full_game_purchase_was_found_for_your_appl_bdc23)
        case .purchaseFailed:
            String(localized: L10n.ui_fullgameofferview_purchase_failed)
        case .purchaseUnverified:
            String(localized: L10n.ui_fullgameofferview_couldn_t_verify_full_game_ownership_please_tr_87254)
        }
    }
}
