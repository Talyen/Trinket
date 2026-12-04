import Foundation

/// Samples connected layouts using only the current row as the graph frontier.
enum LabyrinthFloorGeometry {
    private static let columnsByParity: [[[Int]]] = (0 ..< 2).map { parity in
        let columns = (-LabyrinthMapLayout.maxProjectedHalfColumn ... LabyrinthMapLayout.maxProjectedHalfColumn)
            .filter { ($0 - parity).isMultiple(of: 2) }
        var choices = columns.map { [$0] }
        for i in columns.indices {
            for j in columns.indices where j > i {
                choices.append([columns[i], columns[j]])
            }
        }
        return choices
    }

    private struct Frontier: Hashable {
        let columns: [Int]
        let degrees: [Int]
        let components: [Int]

        func connecting(to columns: [Int], isEntrance: Bool) -> (next: Self, cycles: Int, junction: Bool)? {
            let oldCount = self.columns.count
            var labels = components
            labels.append(contentsOf: columns.indices.lazy.map { $0 + oldCount })
            var oldDegrees = degrees
            var newDegrees = Array(repeating: 0, count: columns.count)
            var cycles = 0
            func connect(_ a: Int, _ b: Int) {
                if labels[a] == labels[b] {
                    cycles += 1
                } else {
                    let replaced = labels[b]
                    let replacement = labels[a]
                    for index in labels.indices where labels[index] == replaced {
                        labels[index] = replacement
                    }
                }
            }
            for i in self.columns.indices {
                for j in columns.indices where abs(self.columns[i] - columns[j]) == 1 {
                    oldDegrees[i] += 1
                    newDegrees[j] += 1
                    connect(i, oldCount + j)
                }
            }
            if columns.count == 2, columns[1] - columns[0] == 2 {
                newDegrees[0] += 1
                newDegrees[1] += 1
                connect(oldCount, oldCount + 1)
            }
            guard oldDegrees.allSatisfy({ $0 <= 4 }), newDegrees.allSatisfy({ $0 <= 4 }),
                  !isEntrance || oldDegrees == [1] else { return nil }

            // A component leaving the frontier can never reconnect on a later row.
            let nextLabels = labels.dropFirst(oldCount)
            guard labels.prefix(oldCount).allSatisfy(nextLabels.contains) else { return nil }
            let components = nextLabels.count == 1 ? [0] : [0, nextLabels.first == nextLabels.last ? 0 : 1]
            let next = Self(columns: columns, degrees: newDegrees, components: components)
            return (next, cycles, oldDegrees.contains(where: { $0 >= 3 }))
        }
    }

    private struct Step {
        let frontier: Int
        let doubles: Int
        let cycles: Int
        let junction: Bool
    }

    private struct Row {
        let columns: [Int]
        let canEndFloor: Bool
        let steps: [Step]
    }

    /// The same narrow strip is used on every floor. Enumerate its reachable row
    /// connections once, in sampling order, independently of each floor's quotas.
    private static let rows: [Row] = {
        let entrance = Frontier(columns: [0], degrees: [0], components: [0])
        var indices = [entrance: 0]
        var frontiers = [entrance]
        var rows: [Row] = []
        while rows.count < frontiers.count {
            let frontier = frontiers[rows.count]
            let nextParity = frontier.columns[0].isMultiple(of: 2) ? 1 : 0
            var steps: [Step] = []
            for columns in columnsByParity[nextParity] {
                guard let edge = frontier.connecting(to: columns, isEntrance: rows.isEmpty) else { continue }
                let index = indices[edge.next] ?? frontiers.count
                if index == frontiers.count {
                    indices[edge.next] = index
                    frontiers.append(edge.next)
                }
                steps.append(Step(frontier: index, doubles: columns.count - 1, cycles: edge.cycles, junction: edge.junction))
            }
            rows.append(Row(columns: frontier.columns, canEndFloor: frontier.degrees == [1] && frontier.components == [0], steps: steps))
        }
        return rows
    }()

    private struct State: Hashable {
        let row: Int
        let frontier: Int
        let doubles: Int
        let cycles: Int
        let hasJunction: Bool
    }

    private struct Search {
        let rowCount: Int
        let doubleCount: Int
        let cycleCount: Int
        var memo: [State: UInt64] = [:]

        mutating func completions(from state: State) -> UInt64 {
            if state.row == rowCount - 1 {
                return state.doubles == doubleCount && state.cycles == cycleCount
                    && rows[state.frontier].canEndFloor && state.hasJunction ? 1 : 0
            }
            if let cached = memo[state] {
                return cached
            }
            var count: UInt64 = 0
            for step in rows[state.frontier].steps {
                guard let next = nextState(from: state, step: step) else { continue }
                count += completions(from: next)
            }
            memo[state] = count
            return count
        }

        func nextState(from state: State, step: Step) -> State? {
            let row = state.row + 1
            let doubles = state.doubles + step.doubles
            let cycles = state.cycles + step.cycles
            guard cycles <= cycleCount, doubles <= doubleCount,
                  doubles + max(0, rowCount - row - 2) >= doubleCount,
                  row < rowCount - 1 || rows[step.frontier].canEndFloor else { return nil }
            return State(
                row: row,
                frontier: step.frontier,
                doubles: doubles,
                cycles: cycles,
                hasJunction: state.hasJunction || step.junction,
            )
        }
    }

    static func positions(
        nodeCount: Int,
        using rng: inout some RandomNumberGenerator,
    ) -> [LabyrinthGridPosition] {
        let roll = Int.random(in: 0 ..< 5, using: &rng)
        let rowCount = (2 * nodeCount + 1) / 3
        var search = Search(
            rowCount: rowCount,
            doubleCount: nodeCount - rowCount,
            cycleCount: roll < 3 ? 0 : roll - 2,
        )
        var state = State(
            row: 0, frontier: 0,
            doubles: 0, cycles: 0, hasJunction: false,
        )
        var positions = [LabyrinthGridPosition(row: 0, column: 0)]
        while state.row < rowCount - 1 {
            let total = search.completions(from: state)
            precondition(total > 0, "Labyrinth floor constraints must produce a layout")
            var ticket = UInt64.random(in: 0 ..< total, using: &rng)
            for step in rows[state.frontier].steps {
                guard let next = search.nextState(from: state, step: step) else { continue }
                let count = search.completions(from: next)
                if ticket < count {
                    state = next
                    positions.append(contentsOf: rows[next.frontier].columns.lazy.map {
                        LabyrinthGridPosition(row: next.row, column: ($0 - next.row) / 2)
                    })
                    break
                }
                ticket -= count
            }
        }
        return positions
    }
}
