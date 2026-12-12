import SwiftUI
import TrinketContent
import TrinketCore
import TrinketDesignSystem
import TrinketFeatureAdapters
import TrinketFeatureSupport
import TrinketPersistence

struct BlacksmithForgeView: View {
    @Environment(PlayerSaveStore.self) private var playerSave
    @Environment(\.locale) private var locale
    @Namespace private var resultNamespace
    @State private var forgedItem: ForgeResult?
    @State private var path: [BlacksmithForgeRoute] = []
    @State private var detent: PresentationDetent = Self.workDetent
    @State private var focusedIDs: [String]?
    @State private var visibleIDs: Set<String> = []

    let buildingID: HomesteadNodeID
    private var recipes: [EquipmentRecipe] {
        EquipmentRecipe.recipes(for: buildingID)
    }

    init(buildingID: HomesteadNodeID = .blacksmithForge, initialRecipeID: String? = nil) {
        self.buildingID = buildingID
        if let initialRecipeID, let recipe = EquipmentRecipe.matching(initialRecipeID), recipe.buildingID == buildingID {
            _path = State(initialValue: [.recipe(recipe)])
            _detent = State(initialValue: recipe.researchID == nil ? Self.workDetent : .large)
        }
    }

    private var focusedRecipes: [EquipmentRecipe] {
        focusedIDs?.compactMap(EquipmentRecipe.matching) ?? recipes.filter { $0.researchID != nil }
    }

    private static let workDetent = PresentationDetent.height(520)

    var body: some View {
        NavigationStack(path: $path) {
            recipeGrid
                .navigationTitle(buildingID == .blacksmithForge ? String(localized: L10n.ui_blacksmithforgeview_forge_8899e) :
                    String(localized: L10n.library_craft))
                .navigationBarTitleDisplayMode(.inline)
                .navigationDestination(for: BlacksmithForgeRoute.self) { route in
                    switch route {
                    case let .recipe(recipe):
                        BlacksmithForgePreview(recipe: recipe, resultNamespace: resultNamespace, onOpenResult: { item, lease in
                            forgedItem = ForgeResult(item: item, recipeID: recipe.id, artwork: lease)
                        }, onViewResearch: { id in navigate(.project(id)) })
                    case let .project(id):
                        if let project = ResearchProject.matching(id) {
                            LibraryResearchProjectView(project: project, onRecipe: { navigate(.recipe($0)) }, onEnemy: { enemy in
                                navigate(.enemy(LibraryEnemyDetail.snapshot(enemy, roster: playerSave.roster)))
                            })
                        }
                    case let .enemy(detail):
                        if playerSave.library.hasEncountered(detail.id) {
                            LibraryEnemyDetailContent(detail: detail)
                        }
                    }
                }
        }
        .tint(TrinketDesign.Colors.accent)
        .presentationDetents([Self.workDetent, .large], selection: $detent)
        .presentationDragIndicator(.visible)
        .trinketSheetSurface()
        .sheet(item: $forgedItem, onDismiss: returnToRecipes) { result in
            NavigationStack {
                BlacksmithForgedItemView(item: result.item)
            }
            .trinketDetailSheet()
            .navigationTransition(.zoom(sourceID: result.recipeID, in: resultNamespace))
            .task {
                // Keep the revealed card mounted through the zoom, then uncover the grid on Back.
                try? await Task.sleep(for: TrinketDetailSheetMetrics.presentationSettleDuration)
                guard !Task.isCancelled, forgedItem?.id == result.id else { return }
                returnToRecipes()
            }
        }
        .onChange(of: path) { _, path in
            // Keep the player's sheet height through the native recipe push and pop.
            switch path.last {
            case nil, .recipe:
                break
            case .project, .enemy:
                withAnimation { detent = .large }
            }
        }
        .onAppear {
            guard focusedIDs == nil else { return }
            let focused = recipes.filter { $0.researchID != nil }
            let learned = playerSave.library.progress.unlockedRecipeIDs
            focusedIDs = (focused.filter { learned.contains($0.id) } + focused.filter { !learned.contains($0.id) }).map(\.id)
        }
        .accessibilityIdentifier(AccessibilityID.Homestead.forgeSheet)
    }

    private func returnToRecipes() {
        guard !path.isEmpty else { return }
        var transaction = Transaction()
        transaction.disablesAnimations = true
        withTransaction(transaction) { path.removeAll() }
    }

    private var recipeGrid: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: TrinketDesign.Spacing.large) {
                if recipes.contains(where: { $0.researchID != nil }) {
                    Text(L10n.library_standard_recipes).trinketTypography(.sectionTitle)
                }
                LazyVGrid(columns: TrinketDesign.Layout.collectionGridItems, spacing: TrinketDesign.Spacing.large) {
                    ForEach(recipes.filter { $0.researchID == nil }) { recipe in
                        NavigationLink(value: BlacksmithForgeRoute.recipe(recipe)) {
                            BlacksmithBaseCard(recipe: recipe, thumbnail: true)
                                .matchedTransitionSource(id: path.isEmpty ? recipe.id : "grid-\(recipe.id)", in: resultNamespace)
                        }
                        .trinketArtworkCardButtonStyle()
                        .accessibilityLabel(recipe.baseType.localizedName(locale: locale))
                        .accessibilityIdentifier(AccessibilityID.Homestead.forgeRecipe(recipe.id))
                        .onAppear { visibleIDs.insert(recipe.id) }
                        .onDisappear { visibleIDs.remove(recipe.id) }
                    }
                }
                if recipes.contains(where: { $0.researchID != nil }) {
                    Text(L10n.library_focused_recipes).trinketTypography(.sectionTitle)
                    ForEach(focusedRecipes) { recipe in
                        NavigationLink(value: BlacksmithForgeRoute.recipe(recipe)) {
                            HStack(spacing: TrinketDesign.Spacing.medium) {
                                LibraryRecipeArtwork(recipe: recipe).frame(width: 54)
                                    .matchedTransitionSource(id: path.isEmpty ? recipe.id : "grid-\(recipe.id)", in: resultNamespace)
                                VStack(alignment: .leading, spacing: TrinketDesign.Spacing.small) {
                                    Text(LibraryCopy.recipe(recipe, locale: locale)).foregroundStyle(.primary)
                                    if !playerSave.library.progress.unlockedRecipeIDs.contains(recipe.id), let id = recipe.researchID {
                                        Text(LibraryCopy.title(id, locale: locale)).foregroundStyle(.secondary)
                                    }
                                }
                                Spacer()
                                Image(systemName: "chevron.right").foregroundStyle(.secondary).accessibilityHidden(true)
                            }.contentShape(Rectangle())
                        }
                        .buttonStyle(.plain)
                        .accessibilityIdentifier(AccessibilityID.Homestead.forgeRecipe(recipe.id))
                    }
                }
            }
            .padding(TrinketDesign.Layout.contentMargin)
        }
        .trinketScreenBackground()
        .trinketSoftTopScrollEdge()
        .accessibilityIdentifier(AccessibilityID.Homestead.forgeGrid)
        .task(id: visibleIDs) {
            await ArtworkViewportPrewarm.prewarm(
                orderedItems: recipes,
                visibleIDs: visibleIDs,
                currentVisibleIDs: { visibleIDs },
                thumbnailName: { $0.forgeArtwork?.thumbnailImageName ?? $0.forgeArtwork?.imageName },
                prefetchRows: ArtworkViewportPrewarm.defaultPrefetchRows,
                estimatedColumns: ArtworkViewportPrewarm.collectionEstimatedColumns,
            )
        }
    }

    private func navigate(_ route: BlacksmithForgeRoute) {
        if let index = path.firstIndex(of: route) {
            path = Array(path.prefix(through: index))
        } else {
            path.append(route)
        }
    }
}

struct BlacksmithBaseCard: View {
    @Environment(\.locale) private var locale
    let recipe: BlacksmithRecipe
    var thumbnail = false

    var body: some View {
        ProductCardShell {
            if let artwork = recipe.forgeArtwork {
                PreparedArtworkImage(artwork, displaySize: thumbnail ? .compact : .full)
                    .aspectRatio(contentMode: .fill)
                    .decorativePreparedArtwork()
            } else {
                PlaceholderArtwork(.item)
            }
        } label: {
            Text(balanced: recipe.baseType.localizedName(locale: locale))
                .trinketTypography(.cardLabel)
                .foregroundStyle(.primary)
                .multilineTextAlignment(.center)
                .trinketFittedText()
        }
    }
}

extension BlacksmithRecipe {
    var forgeArtwork: ItemArtReference? {
        ArtCatalog.itemArtByID["\(baseID)-basic"]
    }
}

/// The crafting entry uses an anvil silhouette; SF Symbols has no anvil glyph.
struct BlacksmithAnvilIcon: Shape {
    func path(in rect: CGRect) -> Path {
        let points: [CGPoint] = [
            .init(x: 0, y: 0.12), .init(x: 0.32, y: 0.12), .init(x: 0.32, y: 0.04),
            .init(x: 1, y: 0.04), .init(x: 1, y: 0.30), .init(x: 0.80, y: 0.42),
            .init(x: 0.66, y: 0.46), .init(x: 0.66, y: 0.72), .init(x: 0.84, y: 0.88),
            .init(x: 0.84, y: 1), .init(x: 0.28, y: 1), .init(x: 0.28, y: 0.88),
            .init(x: 0.46, y: 0.72), .init(x: 0.46, y: 0.46), .init(x: 0.26, y: 0.40),
            .init(x: 0.10, y: 0.28),
        ]
        var path = Path()
        path.addLines(points.map { CGPoint(x: rect.minX + $0.x * rect.width, y: rect.minY + $0.y * rect.height) })
        path.closeSubpath()
        return path
    }
}

private struct ForgeResult: Identifiable {
    let item: InventoryItem
    let recipeID: String
    // Keep the prepared art pinned after the preview leaves the stack.
    let artwork: PreparedArtworkLease
    var id: String {
        item.id
    }
}

private enum BlacksmithForgeRoute: Hashable {
    case recipe(BlacksmithRecipe)
    case project(String)
    case enemy(CombatantCardDetail)
}

struct HomesteadCraftEntry: View {
    let buildingID: HomesteadNodeID
    let isBuilt: Bool
    let onOpen: () -> Void

    var body: some View {
        Button(action: onOpen) {
            HStack(spacing: TrinketDesign.Spacing.small) {
                if buildingID == .blacksmithForge {
                    BlacksmithAnvilIcon()
                        .fill(TrinketDesign.Colors.Overlay.paper)
                        .frame(width: 28, height: 24)
                        .frame(width: 36, height: 36)
                        .accessibilityHidden(true)
                } else {
                    Image(systemName: buildingID == .woolTailoring ? "scissors" : "figure.archery").frame(width: 36, height: 36)
                        .accessibilityHidden(true)
                }
                Text(L10n.ui_homesteaddetailviews_craft_57f64)
                Spacer()
                Image(systemName: "chevron.right").accessibilityHidden(true)
            }
            .trinketTypography(.rowTitle)
            .padding(TrinketDesign.Spacing.large)
            .frame(maxWidth: .infinity)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .trinketMaterial(.frostedPanel, cornerRadius: TrinketDesign.Corners.card)
        .disabled(!isBuilt)
        .accessibilityIdentifier(AccessibilityID.Homestead.craftButton)
    }
}
