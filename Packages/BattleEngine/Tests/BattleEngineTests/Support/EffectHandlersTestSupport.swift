import TrinketContent
import TrinketCore
@testable import BattleEngine

extension BattleState {
    struct ApplicationObservation {
        let didApply: Bool
        let events: [ActionEvent]
    }

    struct TickObservation {
        let events: [ActionEvent]
        let currentEffect: ActiveEffect?
    }

    mutating func applyTestEffect(
        _ effect: Effect,
        ability: Ability = Ability(id: "test", name: "Test", tier: .basic),
        source: Combatant? = nil,
        target: Combatant? = nil,
    ) -> ApplicationObservation {
        let source = source ?? hero
        let target = target ?? hero
        let outcome = recordingResult { battle in
            await EffectApplication(effect: effect, ability: ability, source: source, target: target).apply(in: &battle)
        }
        return ApplicationObservation(didApply: outcome.value.didApply, events: outcome.events)
    }

    mutating func tickTestEffect(
        _ active: ActiveEffect,
        target: Combatant,
    ) -> TickObservation {
        roster.mutateRuntime(for: target) {
            $0.activeEffects.removeAll { $0.id == active.id }
            $0.activeEffects.append(active)
        }
        nextEffectID = max(nextEffectID, active.id + 1)
        let outcome = recordingEvents { battle in
            await EffectHandlers.advanceTurn(active, on: target, in: &battle)
        }
        return TickObservation(
            events: outcome,
            currentEffect: roster.activeEffects(for: target).first { $0.id == active.id },
        )
    }
}
