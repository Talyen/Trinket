import SwiftUI
import TrinketAppState
import TrinketContent
import TrinketDesignSystem
import TrinketFeatureSupport
import TrinketPersistence

struct BlacksmithForgePreview: View {
    @Environment(\.locale) private var locale
    @Environment(PlayerSaveStore.self) private var playerSave
    @Environment(OptionsStore.self) private var options
    @Environment(\.dismiss) private var dismiss
    @Environment(\.playSFX) private var playSFX
    @Environment(\.scenePhase) private var scenePhase
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var revealCount = 0
    @State private var successCount = 0
    @State private var result: InventoryItem?
    @State private var displayedItem: InventoryItem?
    @State private var artworkLease: PreparedArtworkLease?
    @State private var previewArtworkLease: PreparedArtworkLease?
    @State private var isPending = false
    @State private var isVisible = false
    @State private var suppressReveal = false
    @State private var forgeErrorTrigger = 0

    let recipe: BlacksmithRecipe
    let resultNamespace: Namespace.ID
    let onOpenResult: (InventoryItem, PreparedArtworkLease) -> Void
    var onViewResearch: ((String) -> Void)?
    var readOnly = false
    var onOpenWorkshop: (() -> Void)?

    private var learned: Bool {
        recipe.researchID == nil || playerSave.library.isRecipeUnlocked(recipe.id)
    }

    private var canAfford: Bool {
        recipe.cost.allSatisfy { playerSave.homestead.balance(for: $0.resource, gold: playerSave.roster.gold) >= $0.quantity }
    }

    var body: some View {
        GeometryReader { geometry in
            ScrollView {
                VStack(spacing: TrinketDesign.Spacing.small) {
                    previewCard.frame(width: cardWidth(in: geometry.size.width))
                    if recipe.requiredKeyword != nil {
                        Text(LibraryCopy.guarantee(recipe, locale: locale)).foregroundStyle(.secondary)
                        Text(L10n.library_basic_or_astral).foregroundStyle(.secondary)
                    }
                }
                .frame(maxWidth: .infinity)
                .padding(TrinketDesign.Layout.contentMargin)
            }
            .scrollBounceBehavior(.basedOnSize)
            .safeAreaInset(edge: .bottom, spacing: 0) {
                controls
                    .padding(.horizontal, TrinketDesign.Layout.contentMargin)
                    .padding(.vertical, TrinketDesign.Spacing.medium)
                    .trinketScreenBackground()
            }
            .trinketSoftTopScrollEdge()
            .accessibilityIdentifier(AccessibilityID.Homestead.forgePreview)
        }
        .trinketScreenBackground()
        .navigationTitle(recipe.buildingID != .blacksmithForge ? String(localized: L10n.library_craft) :
            displayedItem == nil ? String(localized: L10n.ui_blacksmithforgepreview_forge_8899e) :
            String(localized: L10n.ui_blacksmithforgepreview_forged_ac158))
        .navigationBarTitleDisplayMode(.inline)
        .toolbar(.hidden, for: .tabBar)
        .task(id: recipe.id) { await preparePreviewArtwork() }
        .task(id: result?.id) { await prepareArtwork() }
        .trinketSensoryFeedback(.success, trigger: successCount, enabled: options.hapticsEnabled)
        .onAppear { isVisible = true }
        .onDisappear {
            isVisible = false
            suppressAutomaticReveal()
        }
        .onChange(of: scenePhase) { _, phase in
            if phase != .active {
                suppressAutomaticReveal()
            }
        }
        .trinketSensoryFeedback(.error, trigger: forgeErrorTrigger, enabled: options.hapticsEnabled)
    }

    private func cardWidth(in width: CGFloat) -> CGFloat {
        min(190, max(150, (width - TrinketDesign.Layout.contentMargin * 2 - TrinketDesign.Spacing.large) / 2))
    }

    private var previewCard: some View {
        Button {
            if let displayedItem, let artworkLease {
                onOpenResult(displayedItem, artworkLease)
            }
        } label: {
            ProductCardShell {
                ZStack {
                    if let artwork = recipe.forgeArtwork {
                        PreparedArtworkImage(artwork, displaySize: previewArtworkLease == nil ? .compact : .full)
                            .aspectRatio(contentMode: .fill)
                            .decorativePreparedArtwork()
                    }
                    if let displayedItem {
                        ItemArtwork(item: displayedItem)
                    }
                }
                .matchedTransitionSource(id: recipe.id, in: resultNamespace)
            } label: {
                if let displayedItem {
                    ItemCardLabel(item: displayedItem, showsAffixCount: false)
                } else {
                    Text(balanced: LibraryCopy.recipe(recipe, locale: locale))
                        .trinketTypography(.cardLabel)
                        .foregroundStyle(.primary)
                        .multilineTextAlignment(.center)
                }
            }
        }
        .trinketArtworkCardButtonStyle()
        .disabled(displayedItem == nil || !suppressReveal)
        .modifier(ForgeReveal(item: result, trigger: revealCount))
        .accessibilityLabel(
            displayedItem?.localizedDisplayName(locale: locale)
                ?? LibraryCopy.recipe(recipe, locale: locale),
        )
        .accessibilityIdentifier(AccessibilityID.Homestead.forgeResult)
    }

    private var controls: some View {
        VStack(alignment: .leading, spacing: TrinketDesign.Spacing.medium) {
            if displayedItem != nil, suppressReveal {
                Label(String(localized: L10n.ui_blacksmithforgepreview_added_to_inventory_52337), systemImage: "checkmark.circle.fill")
                    .trinketTypography(.rowTitle)
                    .foregroundStyle(TrinketDesign.Colors.accent)
                    .frame(maxWidth: .infinity)
                Button { dismiss() } label: {
                    Text(L10n.ui_blacksmithforgepreview_done_11a67).frame(maxWidth: .infinity)
                }
                .trinketPrimaryActionButton(accessibilityIdentifier: AccessibilityID.Homestead.forgeDone)
            } else {
                LazyVGrid(columns: [GridItem(.adaptive(minimum: 140), alignment: .leading)], alignment: .leading) {
                    ForEach(recipe.cost) { amount in
                        HomesteadMaterialValue(
                            resource: amount.resource,
                            value: amount.quantity.formatted(),
                            isInsufficient: playerSave.homestead.balance(
                                for: amount.resource,
                                gold: playerSave.roster.gold,
                            ) < amount.quantity,
                        )
                    }
                }
                if !learned, let projectID = recipe.researchID {
                    Text(LibraryCopy.title(projectID, locale: locale)).foregroundStyle(.secondary)
                }
                if readOnly {
                    Button { onOpenWorkshop?() } label: { Text(LibraryCopy.openWorkshop(recipe, locale: locale)).frame(maxWidth: .infinity)
                    }
                    .trinketPrimaryActionButton(accessibilityIdentifier: AccessibilityID.Homestead.openWorkshop)
                } else if !learned, let projectID = recipe.researchID {
                    Button { onViewResearch?(projectID) } label: {
                        Text(L10n.library_view_research).frame(maxWidth: .infinity)
                    }
                    .trinketPrimaryActionButton(accessibilityIdentifier: AccessibilityID.Homestead.viewResearch)
                    .disabled(onViewResearch == nil)
                } else {
                    Button(action: forge) {
                        HStack {
                            if isPending {
                                ProgressView()
                            }
                            Text(recipe
                                .buildingID == .blacksmithForge ? String(localized: L10n.ui_blacksmithforgepreview_forge_8899e) :
                                String(localized: L10n.library_craft))
                        }
                        .frame(maxWidth: .infinity)
                    }
                    .trinketPrimaryActionButton(accessibilityIdentifier: AccessibilityID.Homestead.forgeButton)
                    .disabled(!canAfford || !learned || isPending || result != nil || playerSave.homestead
                        .tier(for: recipe.buildingID) == 0)
                }
            }
        }
    }

    private func forge() {
        guard !isPending, result == nil else { return }
        suppressReveal = false
        isPending = true
        Task {
            let outcome = await playerSave.craftEquipmentItem(recipeID: recipe.id)
            isPending = false
            switch outcome {
            case let .success(item): result = item
            case .failure:
                forgeErrorTrigger += 1
                playSFX(SFXID.uiDeny, options.effectsVolume)
            }
        }
    }

    private func suppressAutomaticReveal() {
        if isPending || result != nil {
            suppressReveal = true
        }
    }

    private func prepareArtwork() async {
        guard let result, displayedItem == nil else { return }
        let references = [recipe.forgeArtwork, result.artReference].compactMap(\.self)
        let names = references.flatMap { [$0.imageName, $0.thumbnailImageName].compactMap(\.self) }
        let prepared = await PreparedArtworkLease(names: names)
        guard !Task.isCancelled else { return }
        artworkLease = prepared
        if canReveal, !reduceMotion {
            revealCount += 1
            try? await Task.sleep(for: .seconds(ForgeReveal.compress))
        }
        guard !Task.isCancelled else { return }
        displayedItem = result
        guard canReveal else {
            suppressReveal = true
            return
        }
        playSFX(SFXID.itemForge, options.effectsVolume)
        successCount += 1
        if !reduceMotion {
            try? await Task.sleep(for: .seconds(ForgeReveal.settle))
        }
        guard !Task.isCancelled, canReveal else { return }
        onOpenResult(result, prepared)
    }

    private var canReveal: Bool {
        isVisible && scenePhase == .active && !suppressReveal
    }

    private func preparePreviewArtwork() async {
        let names = [recipe.forgeArtwork?.imageName].compactMap(\.self)
        let prepared = await PreparedArtworkLease(names: names)
        guard !Task.isCancelled else { return }
        previewArtworkLease = prepared
    }
}

private struct ForgeReveal: ViewModifier {
    static let compress = 0.15
    static let settle = 0.20

    let item: InventoryItem?
    let trigger: Int

    private var glow: Color {
        switch item?.rarity {
        case .astral: TrinketDesign.Colors.arcane
        case .unique: TrinketDesign.Colors.warning
        case .basic, nil: TrinketDesign.Colors.accent.opacity(0.5)
        }
    }

    func body(content: Content) -> some View {
        content.keyframeAnimator(initialValue: Pose(), trigger: trigger) { card, pose in
            card
                .scaleEffect(pose.scale)
                .shadow(color: glow.opacity(pose.light), radius: 12)
        } keyframes: { _ in
            KeyframeTrack(\.scale) {
                CubicKeyframe(0.96, duration: Self.compress)
                SpringKeyframe(1, duration: Self.settle, spring: .bouncy(duration: Self.settle))
            }
            KeyframeTrack(\.light) {
                CubicKeyframe(0.9, duration: Self.compress)
                CubicKeyframe(0, duration: Self.settle)
            }
        }
    }

    private struct Pose {
        var scale: CGFloat = 1
        var light = 0.0
    }
}

struct BlacksmithForgedItemView: View {
    @Environment(\.dismiss) private var dismiss
    let item: InventoryItem

    var body: some View {
        ItemDetailView(
            item: item,
            heroNote: String(localized: L10n.ui_blacksmithforgepreview_added_to_inventory_52337),
            heroNoteAccessibilityID: AccessibilityID.Homestead.forgeAdded,
        )
        .toolbar {
            ToolbarItem(placement: .cancellationAction) {
                Button { dismiss() } label: {
                    Label(String(localized: L10n.ui_homesteaddetailviews_back_76900), systemImage: "chevron.left")
                }
            }
        }
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier(AccessibilityID.Homestead.forgeDetail)
    }
}
