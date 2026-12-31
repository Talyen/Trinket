import SwiftUI
import TrinketAppState
import TrinketContent
import TrinketCore
import TrinketDesignSystem
import TrinketFeatureAdapters
import TrinketFeatureSupport
import TrinketPersistence

private enum StarterRouletteMotion {
    static var plateSwap: Animation {
        .spring(response: 0.30, dampingFraction: 0.9)
    }
}

struct StarterRouletteScreen: View {
    @Environment(PlayerSaveStore.self) private var playerSave
    @Environment(\.requestFullGameOffer) private var requestOffer
    @Environment(OptionsStore.self) private var options

    let role: Combatant.Role
    let combatants: [Combatant]
    let screenAccessibilityID: String
    let onConfirm: (String) -> SaveActionAttempt<Bool>

    /// One line of title above the cards, then the name and keywords below them.
    @ScaledMetric(relativeTo: .body) private var textHeight: CGFloat = 86

    @State private var scrollEntryID: String?
    @State private var selectionFeedbackTrigger = 0
    @State private var inspectedCombatant: Combatant?

    init(
        role: Combatant.Role,
        combatants: [Combatant],
        screenAccessibilityID: String,
        initialSelectionID: String? = nil,
        onConfirm: @escaping (String) -> SaveActionAttempt<Bool>,
    ) {
        self.role = role
        self.combatants = combatants
        self.screenAccessibilityID = screenAccessibilityID
        self.onConfirm = onConfirm
        let initialID = initialSelectionID.flatMap { id in combatants.contains(where: { $0.id == id }) ? id : nil }
        _scrollEntryID = State(initialValue: initialID ?? combatants.first?.id)
    }

    private var choices: [Combatant] {
        combatants.isEmpty
            ? ContentAccessPolicy.freeFirst(role == .hero ? GameContent.heroes : GameContent.companions)
            : combatants
    }

    private var selectedCombatant: Combatant? {
        choices.first(where: { $0.id == scrollEntryID })
    }

    var body: some View {
        ZStack {
            activeBackgroundEffect
                .ignoresSafeArea()

            GeometryReader { geometry in
                let layout = RouletteLayout(containerSize: geometry.size, textHeight: textHeight)

                ScrollView {
                    VStack(spacing: 0) {
                        header
                            .padding(.horizontal, TrinketDesign.Layout.contentMargin)

                        Spacer(minLength: TrinketDesign.Spacing.small)

                        if choices.isEmpty {
                            Button(String(localized: L10n.ui_starterroulettescreen_retry_94208)) { scrollEntryID = choices.first?.id }
                                .trinketPrimaryActionButton(accessibilityIdentifier: AccessibilityID.Onboarding.retry(role: role))
                                .frame(height: layout.bandHeight)
                        } else {
                            wheelBand(layout: layout)

                            pageIndicator
                        }

                        namePlate
                            .padding(.top, TrinketDesign.Spacing.small)
                            .padding(.horizontal, TrinketDesign.Layout.contentMargin)

                        Spacer(minLength: TrinketDesign.Layout.sectionSpacing)
                    }
                    .frame(maxWidth: .infinity, minHeight: geometry.size.height)
                }
                .scrollBounceBehavior(.basedOnSize)
            }
            .safeAreaInset(edge: .bottom, spacing: 0) {
                continueAction
                    .padding(.horizontal, TrinketDesign.Layout.contentMargin)
                    .padding(.top, TrinketDesign.Spacing.medium)
                    .padding(.bottom, TrinketDesign.Layout.sectionSpacing)
            }
        }
        .toolbarVisibility(.hidden, for: .navigationBar)
        .trinketScreenBackground()
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier(screenAccessibilityID)
        .trinketSensoryFeedback(
            .selection,
            trigger: selectionFeedbackTrigger,
            enabled: options.hapticsEnabled,
        )
        .onChange(of: scrollEntryID) { _, _ in
            selectionFeedbackTrigger += 1
        }
        .disabled(playerSave.isRetryingSaveAction)
        .modifier(CombatantDetailSheet(
            selection: $inspectedCombatant,
            artworkNames: { combatant in
                // Starter candidates have no roster progression yet; resolve
                // from the catalog combatant with empty equipment/inventory.
                CombatantDetailPane.artworkNames(
                    combatant: combatant, loadout: combatant.abilityLoadout,
                    equipmentLoadout: .init(), inventoryItems: [],
                )
            },
            detailContent: { combatant in
                CombatantDetailPane(snapshot: CombatantCardDetail(combatant: combatant))
                    .accessibilityIdentifier(
                        AccessibilityID.Onboarding.detail(combatantID: combatant.id),
                    )
            },
        ))
    }

    private var header: some View {
        Text(role == .hero
            ? L10n.ui_starterroulettescreen_choose_hero
            : L10n.ui_starterroulettescreen_choose_companion)
            .trinketTypography(.secondaryBody)
            .fontWeight(.bold)
            .foregroundStyle(.secondary)
            .frame(maxWidth: .infinity)
            .padding(.top, TrinketDesign.Layout.sectionSpacing)
    }

    private var activeBackgroundEffect: some View {
        KeywordPlasmaBackground(
            keywords: selectedCombatant?.affinityKeywords ?? [],
            isMotionActive: inspectedCombatant == nil,
        )
    }

    private func wheelBand(layout: RouletteLayout) -> some View {
        ScrollView(.horizontal) {
            HStack(spacing: TrinketDesign.Spacing.medium) {
                ForEach(choices) { combatant in
                    wheelCard(combatant, layout: layout)
                        .id(combatant.id)
                }
            }
            .scrollTargetLayout()
        }
        .scrollPosition(id: $scrollEntryID)
        .scrollTargetBehavior(.viewAligned)
        .scrollIndicators(.hidden)
        .contentMargins(.horizontal, layout.edgeMargin, for: .scrollContent)
        .frame(height: layout.bandHeight)
    }

    private func wheelCard(_ combatant: Combatant, layout: RouletteLayout) -> some View {
        let isCentered = selectedCombatant?.id == combatant.id

        return InspectableTapButton(
            action: {
                if isCentered {
                    inspectedCombatant = combatant
                } else {
                    center(on: combatant)
                }
            },
            longPress: {
                inspectedCombatant = combatant
            },
            label: {
                CombatantCard(
                    combatant: combatant,
                    showsName: false,
                    isSelected: isCentered,
                )
                .shineBorder(
                    Shine.keywords(combatant.affinityKeywords),
                    cornerRadius: TrinketDesign.Corners.card,
                    lineWidth: 2,
                    isMotionActive: isCentered,
                )
                .frame(width: layout.cardWidth, height: layout.cardHeight)
            },
        )
        .trinketArtworkCardButtonStyle()
        .gameAccessibilityLabel(combatant.name)
        .accessibilityAddTraits(isCentered ? .isSelected : [])
        .scrollTransition(.interactive, axis: .horizontal) { content, transitionPhase in
            let distance = min(abs(transitionPhase.value), 1)
            return content
                .scaleEffect(1 - distance * RouletteLayout.edgeScaleDrop)
                .opacity(1 - distance * RouletteLayout.edgeDimming)
        }
        .accessibilityIdentifier(
            AccessibilityID.Onboarding.option(role: role, combatantID: combatant.id),
        )
    }

    private var pageIndicator: some View {
        HStack(spacing: TrinketDesign.Spacing.small) {
            ForEach(choices) { combatant in
                let isSelected = selectedCombatant?.id == combatant.id
                Circle()
                    .fill(isSelected ? TrinketDesign.Colors.accent : Color.secondary.opacity(0.35))
                    .frame(width: isSelected ? 8 : 6, height: isSelected ? 8 : 6)
            }
        }
        .accessibilityHidden(true)
        .animation(TrinketMotion.Interaction.selection, value: selectedCombatant?.id)
        .padding(.top, TrinketDesign.Spacing.small)
    }

    private var namePlate: some View {
        VStack(spacing: TrinketDesign.Spacing.extraSmall) {
            if let selectedCombatant {
                GameLabel(selectedCombatant.name, balanced: true)
                    .accessibilityIdentifier(AccessibilityID.Onboarding.selectedName)
                    .trinketTypography(.screenTitle)
                    .trinketFittedText()
                    .contentTransition(.numericText())

                let affinities = selectedCombatant.affinityKeywords
                if !affinities.isEmpty {
                    HStack(spacing: TrinketDesign.Spacing.small) {
                        ForEach(affinities, id: \.self) { keyword in
                            GameLabel(keyword.rawValue)
                                .trinketTypography(.body)
                                .fontWeight(.bold)
                                .foregroundStyle(keyword.visualStyle.color)
                                .contentTransition(.numericText())
                        }
                    }
                    .accessibilityElement(children: .combine)
                    .accessibilityLabel(affinities.map { $0.localizedName() }.formatted(.list(type: .and)))
                }
            }
        }
        .animation(StarterRouletteMotion.plateSwap, value: selectedCombatant?.id)
        .frame(maxWidth: .infinity, minHeight: 68)
    }

    private var continueAction: some View {
        Button(
            selectedCombatant
                .map { playerSave.contentAccess.allowsCombatant($0.id) } == false ?
                String(localized: L10n.ui_starterroulettescreen_unlock_full_game_0108a) :
                String(localized: L10n.ui_starterroulettescreen_continue_31fbe),
            action: confirm,
        )
        .disabled(selectedCombatant == nil)
        .trinketPrimaryActionButton(
            accessibilityIdentifier: AccessibilityID.Onboarding.confirm(role: role),
        )
        .trinketCenteredPrimaryAction()
    }

    private func center(on combatant: Combatant) {
        guard scrollEntryID != combatant.id else { return }
        withAnimation(StarterRouletteMotion.plateSwap) {
            scrollEntryID = combatant.id
        }
    }

    private func confirm() {
        guard let selectedCombatant else { return }
        guard playerSave.contentAccess.allowsCombatant(selectedCombatant.id) else {
            requestOffer(.combatant(selectedCombatant.id))
            return
        }
        playerSave.performSaveAction(key: "starter-\(selectedCombatant.id)") { _ in
            guard playerSave.contentAccess.allowsCombatant(selectedCombatant.id) else { return SaveActionAttempt(false) }
            return onConfirm(selectedCombatant.id)
        }
    }
}

private struct RouletteLayout {
    static let edgeScaleDrop: CGFloat = 0.08
    static let edgeDimming: CGFloat = 0.45

    let containerSize: CGSize
    let textHeight: CGFloat

    var cardWidth: CGFloat {
        // Leave neighboring cards visible.
        min(containerSize.width * 0.68, availableCardHeight * 3.0 / 4.0)
    }

    /// Short windows give the title, name and keywords their space first, so
    /// Continue never covers them. Very large text scrolls instead of losing the art.
    private var availableCardHeight: CGFloat {
        let spacing = TrinketDesign.Layout.sectionSpacing * 2
            + TrinketDesign.Spacing.large
            + TrinketDesign.Spacing.small * 4
        let remaining = containerSize.height - textHeight - spacing
        return max(0, min(containerSize.height * 0.62, max(remaining, containerSize.height * 0.4)))
    }

    var cardHeight: CGFloat {
        cardWidth * 4.0 / 3.0
    }

    var bandHeight: CGFloat {
        cardHeight + TrinketDesign.Spacing.large
    }

    var edgeMargin: CGFloat {
        max(0, (containerSize.width - cardWidth) / 2)
    }
}
