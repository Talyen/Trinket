import Foundation
import TrinketCore

public extension GameContent {
    static let heroes = GameContentRosterGenerated.heroes
    static let companions = GameContentRosterGenerated.companions
    static let combatants: [Combatant] = heroes + companions
    static let enemies: [Enemy] = GameContentEnemiesGenerated.enemies

    private static let combatantsByID: [String: Combatant] = Dictionary(
        uniqueKeysWithValues: combatants.lazy.map { ($0.id, $0) },
    )

    private static let enemiesByID: [String: Enemy] = Dictionary(
        uniqueKeysWithValues: enemies.lazy.map { ($0.id, $0) },
    )

    static func hero(matching id: String) -> Combatant? {
        guard let combatant = combatantsByID[id], combatant.role == .hero else { return nil }
        return combatant
    }

    static func companion(matching id: String) -> Combatant? {
        guard let combatant = combatantsByID[id], combatant.role == .companion else { return nil }
        return combatant
    }

    static func combatant(matching id: String) -> Combatant? {
        combatantsByID[id]
    }

    static func enemy(matching id: String) -> Enemy? {
        enemiesByID[id]
    }

    static func isBoss(enemyID: String?) -> Bool {
        enemyID.flatMap(enemy(matching:))?.isBoss == true
    }

    static let bossEnemies: [Enemy] = enemies.filter(\.isBoss)
    static let nonBossEnemies: [Enemy] = enemies.filter { !$0.isBoss }
    static let bossEnemyIDs: [String] = bossEnemies.map(\.id)
    static let nonBossEnemyIDs: [String] = nonBossEnemies.map(\.id)

    static func pickRandomNonBossEnemyID(forStageID stageID: String, worldSeed: UInt64) -> String? {
        var randomNumberGenerator = SeededRandomNumberGenerator(
            seed: encounterSeed(worldSeed, salt: "random-battle-\(stageID)"),
        )
        return nonBossEnemyIDs.randomElement(using: &randomNumberGenerator)
    }
}
