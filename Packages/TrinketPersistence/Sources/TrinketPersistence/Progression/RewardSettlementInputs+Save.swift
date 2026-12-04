import Foundation
import TrinketContent

public extension RewardSettlementInputs {
    init(save: PlayerSave, hero: Combatant, companion: Combatant, at date: Date = Date()) {
        var homestead = save.homestead
        homestead.settleProduction(at: date, gold: save.roster.gold)
        self.init(
            gold: save.roster.gold,
            homestead: homestead,
            heroProgression: save.roster.progression(for: hero),
            companionProgression: save.roster.progression(for: companion),
        )
    }
}
