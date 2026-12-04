import SwiftUI
import TrinketAppState
import TrinketContent
import TrinketCore
import TrinketDesignSystem
import TrinketFeatureAdapters
import TrinketFeatureSupport
import TrinketPersistence

struct ShopEncounterView: View {
    @Environment(\.scenePhase) private var scenePhase
    @Environment(EncounterPlayMode.self) private var encounters
    @Environment(OptionsStore.self) private var options
    @Environment(PlayerSaveStore.self) private var playerSave
    @Bindable var session: ShopEncounterSession
    let onLeave: () -> Bool

    @State private var selectedOffer: ShopOffer?
    @State private var artAppeared = false
    @State private var contentAppeared = false
    @State private var offersAppeared = false
    @State private var purchaseFeedbackTrigger = 0
    @State private var offerPurchaseTriggers: [String: Int] = [:]
    @State private var purchaseErrorFeedbackTrigger = 0
    @State private var rejectedOfferID: String?

    private let columns = TrinketDesign.Layout.collectionGridItems

    var body: some View {
        let availability = ShopPurchaseApplier.availabilityByOfferID(encounter: session.encounter, save: playerSave.currentSave)
        NavigationStack {
            EncounterReadingShell(
                artVisible: artAppeared,
                copyVisible: contentAppeared,
                artwork: { merchantArtwork },
                copy: {
                    VStack(alignment: .leading, spacing: TrinketDesign.Layout.sectionHeaderSpacing) {
                        GameLabel(session.stage.encounterSubjectName(worldSeed: playerSave.worldSeed))
                            .trinketTypography(.screenTitle)
                            .accessibilityIdentifier(AccessibilityID.Shop.encounterTitle)
                    }
                },
                content: {
                    offerGrid(availability: availability)
                        .trinketPresentationVisibility(offersAppeared)
                        .offset(y: offersAppeared ? 0 : 10)
                },
            )
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .trinketScreenBackground()
            .safeAreaInset(edge: .bottom, spacing: 0) {
                Button {
                    _ = onLeave()
                } label: {
                    Text(L10n.ui_shopencounterview_leave_shop_e6a7f)
                        .frame(maxWidth: .infinity)
                }
                .trinketPrimaryActionButton()
                .trinketCenteredPrimaryAction()
                .tint(TrinketDesign.Colors.encounterShop)
                .accessibilityIdentifier(AccessibilityID.Shop.leaveButton)
                .padding(.horizontal, TrinketDesign.Layout.contentMargin)
                .padding(.vertical, TrinketDesign.Spacing.medium)
                .trinketScreenBackground()
            }
            .navigationBarTitleDisplayMode(.inline)
            .trinketToolbarBackgroundHidden {
                ToolbarItem(placement: .topBarTrailing) {
                    goldWallet
                        .accessibilityElement(children: .ignore)
                        .gameAccessibilityLabel(HomesteadResource.gold.displayName)
                        .accessibilityValue(playerSave.roster.gold.formatted())
                        .accessibilityIdentifier(AccessibilityID.Shop.goldBalance)
                }
            }
        }
        .interactiveDismissDisabled()
        .disabled(playerSave.isRetryingSaveAction)
        .preparedArtworkSheet(item: $selectedOffer, artworkNames: { offer in
            [offer.item.artReference?.imageName, offer.item.artReference?.thumbnailImageName].compactMap(\.self)
        }, content: { offer in
            let status = availability[offer.id] ?? .unavailable(.invalidOffer)
            NavigationStack {
                ItemDetailView(
                    item: offer.item,
                    purchasePrice: offer.price,
                    canAfford: playerSave.roster.gold >= offer.price,
                    isPurchaseDisabled: playerSave.isRetryingSaveAction || session.isPurchasing || !status.canPurchase,
                    purchaseButtonTitleOverride: isSoldOut(status) ? String(localized: L10n.ui_shopencounterview_sold_out_5b92d)
                        : rejectedOfferID == offer.id ? String(localized: L10n.ui_trinketapp_retry_94208) : nil,
                    onPurchase: {
                        attemptPurchase(offerID: offer.id, dismissDetail: true)
                    },
                )
            }
            .trinketDetailSheet()
        })
        .task {
            await EncounterReadingEntrance.present(
                artAppeared: $artAppeared,
                copyAppeared: $contentAppeared,
                trailingAppeared: $offersAppeared,
            )
        }
        .onChange(of: session.lastPurchasedOfferID) { _, offerID in
            guard let offerID else { return }
            selectedOffer = nil
            guard scenePhase == .active else { return }
            purchaseFeedbackTrigger += 1
            offerPurchaseTriggers[offerID, default: 0] += 1
        }
        .trinketSensoryFeedback(
            .success,
            trigger: purchaseFeedbackTrigger,
            enabled: options.hapticsEnabled && scenePhase == .active,
        )
        .trinketSensoryFeedback(
            .error,
            trigger: purchaseErrorFeedbackTrigger,
            enabled: options.hapticsEnabled,
        )
    }

    private var merchantArtwork: some View {
        EncounterArtwork(stage: session.stage, worldSeed: playerSave.worldSeed)
            .aspectRatio(session.stage.encounter.artAspectRatio, contentMode: .fit)
            .trinketCardSurface(showsStroke: true)
            .frame(maxWidth: .infinity)
            .accessibilityIdentifier(AccessibilityID.Shop.encounterArt)
    }

    private var goldWallet: some View {
        TrinketCompactResourceChip(
            amount: playerSave.roster.gold,
            tint: HomesteadResource.gold.tint,
            animationTrigger: purchaseFeedbackTrigger,
        ) {
            HomesteadResourceArtwork(resource: .gold)
        }
    }

    private func offerGrid(availability: [String: ShopOfferAvailability]) -> some View {
        LazyVGrid(columns: columns, spacing: TrinketDesign.Spacing.large) {
            ForEach(session.offers) { offer in
                let status = availability[offer.id] ?? .unavailable(.invalidOffer)
                let soldOut = isSoldOut(status)
                let canAfford = playerSave.roster.gold >= offer.price
                let canBuy = status.canPurchase
                VStack(spacing: TrinketDesign.Layout.sectionHeaderSpacing) {
                    EncounterItemTile(
                        item: offer.item,
                        showsName: false,
                        accessibilityID: AccessibilityID.Shop.offerCard(offerID: offer.id),
                        onSelect: { selectedOffer = offer },
                    )

                    Button {
                        attemptPurchase(offerID: offer.id, dismissDetail: false)
                    } label: {
                        buyButtonLabel(offer: offer, soldOut: soldOut, canBuy: canBuy)
                    }
                    // UIStyleCheck: allow - Compact price chip buy control without full primary chrome.
                    .trinketArtworkCardButtonStyle()
                    .disabled(!canBuy || session.isPurchasing)
                    .accessibilityIdentifier(AccessibilityID.Shop.buyButton(offerID: offer.id))
                }
                .trinketPurchaseMotion(
                    trigger: offerPurchaseTriggers[offer.id] ?? 0, isActive: scenePhase == .active,
                )
                .opacity(soldOut ? 0.55 : (canAfford ? 1 : 0.72))
                .saturation(soldOut ? 0.55 : 1)
                .animation(TrinketMotion.Interaction.stateChange, value: soldOut)
            }
        }
    }

    private func buyButtonLabel(offer: ShopOffer, soldOut: Bool, canBuy: Bool) -> some View {
        HStack(spacing: TrinketDesign.Spacing.small) {
            if soldOut {
                Text(L10n.ui_shopencounterview_sold_b870b)
            } else {
                Text(rejectedOfferID == offer.id ? L10n.ui_trinketapp_retry_94208 : L10n.ui_shopencounterview_buy_64e3c)
                HomesteadResourceArtwork(resource: .gold)
                    .frame(
                        width: TrinketDesign.Layout.compactResourceArtworkSize * 0.8,
                        height: TrinketDesign.Layout.compactResourceArtworkSize * 0.8,
                    )
                Text("\(offer.price)")
                    .monospacedDigit()
            }
        }
        .trinketTypography(.button)
        .foregroundStyle(canBuy ? Keyword.gold.visualStyle.color : .secondary)
        .trinketGlassChip(.emphasis)
        .contentTransition(.opacity)
        .animation(TrinketMotion.Interaction.stateChange, value: soldOut)
    }

    private func isSoldOut(_ status: ShopOfferAvailability) -> Bool {
        switch status {
        case .unavailable(.soldOut), .unavailable(.alreadyOwned): true
        case .available, .unavailable(.insufficientGold), .unavailable(.invalidOffer): false
        }
    }

    private func attemptPurchase(offerID: String, dismissDetail: Bool) {
        rejectedOfferID = nil
        switch encounters.purchaseShopOffer(session: session, offerID: offerID) {
        case .committed:
            if dismissDetail {
                selectedOffer = nil
            }
        case .rejected:
            rejectedOfferID = offerID
            purchaseErrorFeedbackTrigger += 1
        case .retrying:
            break
        }
    }
}
