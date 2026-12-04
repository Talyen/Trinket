import TrinketContent
import TrinketCore

extension CombatantMaxValues {
    static func maxMana(for combatant: Combatant, flatBonus: Int, effects: [ActiveEffect]) -> Int {
        guard combatant.hasMana else { return 0 }
        return maxMana(for: combatant, flatBonus: flatBonus, effectBonus: maximumManaBonus(in: effects))
    }

    static func maximumManaBonus(in effects: [ActiveEffect]) -> Int {
        effects.reduce(0) { sum, active in
            guard case let .maximumManaBonus(amount) = active.effect else { return sum }
            return SaturatedArithmetic.saturatingAdd(sum, amount)
        }
    }
}
