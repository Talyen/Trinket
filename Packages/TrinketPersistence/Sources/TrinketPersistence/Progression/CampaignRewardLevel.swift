import TrinketContent

enum CampaignRewardLevel {
    private static let authoredLevels = combatLevels(in: GameContent.chapters)

    private static func combatLevels(in chapters: [Chapter]) -> [String: Int] {
        var levels: [String: Int] = [:]
        for stage in chapters.lazy.flatMap(\.stages) where stage.encounter.isCombat {
            let level = EncounterLevelResolver.journeyEnemyLevel(for: stage, in: chapters)
            levels[stage.id] = max(levels[stage.id] ?? level, level)
        }
        return levels
    }

    static func resolve(in save: PlayerSave, chapters: [Chapter]? = nil) -> Int {
        let floor = save.spires.highestClearedFloorOverall
        guard floor < 20, save.contracts.highestWonEncounterLevel < 40 else { return 40 }
        var knownMaximum = max(1, save.contracts.highestWonEncounterLevel, floor * 2)
        if !save.journey.completedStageIDs.isEmpty {
            let levels = chapters.map(combatLevels(in:)) ?? authoredLevels
            for id in save.journey.completedStageIDs {
                knownMaximum = max(knownMaximum, levels[id] ?? 0)
                if knownMaximum >= 40 {
                    return 40
                }
            }
        }
        let clearedLabyrinth = save.labyrinth.nodes.values.lazy
            .filter { $0.isCleared && $0.type.isCombat }
            .map { EncounterLevelResolver.labyrinthEnemyLevel(for: $0) }.max() ?? 0
        return min(40, max(knownMaximum, clearedLabyrinth))
    }
}
