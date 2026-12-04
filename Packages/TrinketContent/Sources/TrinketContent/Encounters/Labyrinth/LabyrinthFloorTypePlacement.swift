import Foundation

/// Plans room kinds after a shape is selected; the caller owns seed and payloads.
enum LabyrinthFloorTypePlacement {
    static func plannedTypes(
        count: Int,
        hasEligibleRecruit: Bool,
        using rng: inout some RandomNumberGenerator,
    ) -> [LabyrinthNodeType] {
        var nonCombat: [LabyrinthNodeType] = [.shop, .mystery]
        if hasEligibleRecruit {
            nonCombat.append(.recruit)
        }
        nonCombat.shuffle(using: &rng)

        var middle = Array(nonCombat.prefix(min(3, count - 2)))
        var weighted: [LabyrinthNodeType] = [.battle, .battle, .battle, .mystery, .mystery, .shop]
        if hasEligibleRecruit, !middle.contains(.recruit) {
            weighted.append(.recruit)
        }
        while middle.count < count - 2 {
            let next = weighted.randomElement(using: &rng) ?? .battle
            if [.shop, .recruit].contains(next), middle.contains(next) {
                middle.append(.battle)
            } else {
                middle.append(next)
            }
        }
        middle.shuffle(using: &rng)
        return [.battle] + middle + [.boss]
    }

    private struct PlacementState: Hashable {
        let index: Int
        let remaining: [Int]
        let frontierTypes: [LabyrinthNodeType]
    }

    private struct Choice {
        let type: LabyrinthNodeType
        let remainingIndex: Int?

        func isAvailable(in state: PlacementState) -> Bool {
            remainingIndex.map { state.remaining[$0] > 0 } ?? true
        }
    }

    private struct PlacementFrontier {
        let adjacentOffsets: [Int]
        /// nil marks the room assigned on this step; other offsets retain an earlier room.
        let nextOffsets: [Int?]

        init(index: Int, positions: [LabyrinthGridPosition], current: [Int], next: [Int]) {
            adjacentOffsets = current.indices.filter {
                positions[current[$0]].isAdjacent(to: positions[index])
            }
            nextOffsets = next.map { previous in
                guard previous != index else { return nil }
                guard let offset = current.firstIndex(of: previous) else {
                    preconditionFailure("Placement frontier must retain assigned room types")
                }
                return offset
            }
        }
    }

    private struct PlacementSearch {
        let choices: [[Choice]]
        let frontiers: [PlacementFrontier]
        var memo: [PlacementState: Int] = [:]

        func conflicts(_ type: LabyrinthNodeType, in state: PlacementState) -> Int {
            frontiers[state.index].adjacentOffsets.count { state.frontierTypes[$0] == type }
        }

        func advance(_ state: PlacementState, choosing choice: Choice) -> PlacementState {
            let frontier = frontiers[state.index]
            var remaining = state.remaining
            if let index = choice.remainingIndex {
                remaining[index] -= 1
            }
            return PlacementState(
                index: state.index + 1,
                remaining: remaining,
                frontierTypes: frontier.nextOffsets.map { offset in
                    offset.map { state.frontierTypes[$0] } ?? choice.type
                },
            )
        }

        mutating func minimumConflicts(from state: PlacementState) -> Int {
            if state.index == frontiers.count {
                return 0
            }
            if let cached = memo[state] {
                return cached
            }
            var best = Int.max
            for choice in choices[state.index] where choice.isAvailable(in: state) {
                let cost = conflicts(choice.type, in: state)
                guard cost < best else { continue }
                let next = advance(state, choosing: choice)
                best = min(best, cost + minimumConflicts(from: next))
                if best == 0 {
                    break
                }
            }
            memo[state] = best
            return best
        }
    }

    static func separatedTypes(
        _ planned: [LabyrinthNodeType],
        positions: [LabyrinthGridPosition],
        using rng: inout some RandomNumberGenerator,
    ) -> [LabyrinthNodeType] {
        guard planned.count > 2 else { return planned }
        let middle = planned.dropFirst().dropLast()
        let counts = middle.reduce(into: [LabyrinthNodeType: Int]()) { $0[$1, default: 0] += 1 }
        let kinds = counts.keys.sorted { $0.rawValue < $1.rawValue }
        // An assigned room remains in the frontier through its last unassigned neighbor.
        let lastNeighbors = (0 ..< planned.count).map { previous in
            (previous + 1 ..< planned.count).last { positions[previous].isAdjacent(to: positions[$0]) }
        }
        let frontiers = (0 ... planned.count).map { index in
            (0 ..< index).filter { previous in
                lastNeighbors[previous].map { $0 >= index } ?? false
            }
        }
        let transitions = (0 ..< planned.count).map { index in
            PlacementFrontier(
                index: index, positions: positions, current: frontiers[index], next: frontiers[index + 1],
            )
        }
        let middleChoices = kinds.enumerated().map { Choice(type: $0.element, remainingIndex: $0.offset) }
        var choices = Array(repeating: middleChoices, count: planned.count)
        choices[0] = [Choice(type: planned[0], remainingIndex: nil)]
        choices[planned.count - 1] = [Choice(type: planned[planned.count - 1], remainingIndex: nil)]
        var search = PlacementSearch(choices: choices, frontiers: transitions)
        var state = PlacementState(
            index: 0, remaining: kinds.map { counts[$0, default: 0] }, frontierTypes: [],
        )
        var result: [LabyrinthNodeType] = []
        while state.index < planned.count {
            let best = search.minimumConflicts(from: state)
            var optimal: [(type: LabyrinthNodeType, state: PlacementState)] = []
            for choice in choices[state.index] where choice.isAvailable(in: state) {
                let cost = search.conflicts(choice.type, in: state)
                guard cost <= best else { continue }
                let next = search.advance(state, choosing: choice)
                if cost + search.minimumConflicts(from: next) == best {
                    optimal.append((choice.type, next))
                }
            }
            guard let selected = optimal.randomElement(using: &rng) else {
                preconditionFailure("Room counts must permit an optimal placement")
            }
            result.append(selected.type)
            state = selected.state
        }
        return result
    }
}
