import TrinketAppState
import TrinketContent

enum LibraryArtworkNames {
    static func forRoute(_ route: HomesteadRoute) -> [String] {
        switch route {
        case .bestiary:
            GameContent.enemies.prefix(2).compactMap { $0.combatant.artReference?.thumbnailImageName }
        case .research:
            ResearchProject.all.compactMap(recipeThumbnail)
        case let .researchProject(id):
            project(id)
        case let .researchRecipe(id):
            EquipmentRecipe.matching(id)?.forgeArtwork.map { [$0.imageName] } ?? []
        default: []
        }
    }

    private static func recipeThumbnail(for project: ResearchProject) -> String? {
        project.recipeID.flatMap(EquipmentRecipe.matching)?.forgeArtwork?.thumbnailImageName
    }

    private static func project(_ id: String) -> [String] {
        guard let project = ResearchProject.matching(id) else { return [] }
        var names = [recipeThumbnail(for: project)].compactMap(\.self)
        for objective in project.objectives {
            if case let .defeat(id) = objective, let name = GameContent.enemy(matching: id)?.combatant.artReference?.thumbnailImageName {
                names.append(name)
            }
        }
        return names
    }
}
