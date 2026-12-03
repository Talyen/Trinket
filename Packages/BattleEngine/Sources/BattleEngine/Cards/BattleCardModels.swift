import TrinketContent
import TrinketCore

public enum BattlePhase: Equatable, Sendable {
    case playerTurn
    case preparingTurn
    case ended
}

public struct BattleCard: Identifiable, Hashable, Sendable {
    public let id: Int
    public let ability: Ability
    public let owner: BattleParticipant
    package let deckCopyID: Int

    public init(id: Int, ability: Ability, owner: BattleParticipant) {
        self.id = id
        self.ability = ability
        self.owner = owner
        deckCopyID = id
    }

    package init(id: Int, ability: Ability, owner: BattleParticipant, deckCopyID: Int) {
        self.id = id
        self.ability = ability
        self.owner = owner
        self.deckCopyID = deckCopyID
    }
}

public struct CombatDeck: Hashable, Sendable {
    package struct Entry: Hashable, Sendable {
        let ability: Ability
        let copyID: Int?
    }

    private var drawPile: [Entry]
    package private(set) var discarded: [Entry] = []

    public var abilities: [Ability] {
        drawPile.map(\.ability)
    }

    public init(abilities: [Ability] = []) {
        drawPile = abilities.map { Entry(ability: $0, copyID: nil) }
    }

    package var firstAbility: Ability? {
        drawPile.first?.ability
    }

    public var isEmpty: Bool {
        drawPile.isEmpty
    }

    public var count: Int {
        drawPile.count
    }

    public mutating func draw() -> Ability? {
        drawEntry()?.ability
    }

    package mutating func drawEntry() -> Entry? {
        guard !drawPile.isEmpty else { return nil }
        return drawPile.removeFirst()
    }

    mutating func prioritizeOpeningBlock(in draws: Int) {
        func grantsBlock(_ operations: [AbilityOperation]) -> Bool {
            operations.contains { operation in
                guard let targeted = operation.targetedEffect, targeted.target != .enemy,
                      targeted.chance == 1, targeted.condition == nil else { return false }
                if case let .shield(_, points) = targeted.effect {
                    return points > 0
                }
                return false
            }
        }
        func qualifies(_ entry: Entry) -> Bool {
            let ability = entry.ability
            if let branches = ability.outcomeBranches, !branches.isEmpty {
                return branches.allSatisfy { grantsBlock($0.operations) }
            }
            if let conditional = ability.conditionalOutcome, !grantsBlock(conditional.operations) {
                return false
            }
            return grantsBlock(ability.operations)
        }
        guard draws > 0, let index = drawPile.firstIndex(where: qualifies), index >= draws else { return }
        let entry = drawPile.remove(at: index)
        drawPile.insert(entry, at: draws - 1)
    }

    package mutating func drawFirstEntry(where predicate: (Ability) -> Bool) -> Entry? {
        guard let index = drawPile.firstIndex(where: { predicate($0.ability) }) else { return nil }
        return drawPile.remove(at: index)
    }

    public mutating func putOnBottom(_ ability: Ability) {
        drawPile.append(Entry(ability: ability, copyID: nil))
    }

    package mutating func putOnBottom(_ card: BattleCard) {
        drawPile.append(Entry(ability: card.ability, copyID: card.deckCopyID))
    }

    package mutating func discard(_ card: BattleCard) {
        discarded.append(Entry(ability: card.ability, copyID: card.deckCopyID))
    }

    package mutating func recycleDiscards() {
        drawPile.append(contentsOf: discarded)
        discarded.removeAll(keepingCapacity: true)
    }

    package mutating func recover(copyID: Int) -> Entry? {
        if let index = discarded.firstIndex(where: { $0.copyID == copyID }) {
            return discarded.remove(at: index)
        }
        guard let index = drawPile.firstIndex(where: { $0.copyID == copyID }) else { return nil }
        return drawPile.remove(at: index)
    }

    public static func defaultAbilities(from loadout: AbilityLoadout) -> [Ability] {
        [loadout.basic, loadout.skill, loadout.ultimate].compactMap(\.self)
    }

    public static func shuffled(
        from loadout: AbilityLoadout,
        rng: inout SeededRandomNumberGenerator,
    ) -> Self {
        var abilities = defaultAbilities(from: loadout)
        // Uniform decks hold identical cards, so skipping the shuffle keeps the RNG stream stable.
        if let firstID = abilities.first?.id, abilities.dropFirst().contains(where: { $0.id != firstID }) {
            abilities.shuffle(using: &rng)
        }
        return Self(abilities: abilities)
    }
}

public struct BattleHand: Hashable, Sendable {
    public static let maxSize = 3

    public private(set) var cards: [BattleCard]
    public private(set) var buffer: [BattleCard]

    public init(cards: [BattleCard] = [], buffer: [BattleCard] = []) {
        self.cards = cards
        self.buffer = buffer
    }

    public var count: Int {
        cards.count
    }

    public var bufferCount: Int {
        buffer.count
    }

    public var totalCount: Int {
        cards.count + buffer.count
    }

    public var isEmpty: Bool {
        cards.isEmpty && buffer.isEmpty
    }

    public func card(id: Int) -> BattleCard? {
        cards.first { $0.id == id }
    }

    public mutating func remove(id: Int) -> BattleCard? {
        guard let index = cards.firstIndex(where: { $0.id == id }) else { return nil }
        return cards.remove(at: index)
    }

    mutating func removeFromAnyLocation(id: Int) -> BattleCard? {
        if let card = remove(id: id) {
            return card
        }
        guard let index = buffer.firstIndex(where: { $0.id == id }) else { return nil }
        return buffer.remove(at: index)
    }

    public mutating func append(_ card: BattleCard) {
        if isFull || !buffer.isEmpty {
            buffer.append(card)
        } else {
            cards.append(card)
        }
    }

    @discardableResult
    public mutating func removeAll(where predicate: (BattleCard) -> Bool) -> [BattleCard] {
        var removed: [BattleCard] = []
        cards.removeAll { card in
            guard predicate(card) else { return false }
            removed.append(card)
            return true
        }
        buffer.removeAll { card in
            guard predicate(card) else { return false }
            removed.append(card)
            return true
        }
        return removed
    }

    @discardableResult
    public mutating func promoteFromBuffer(
        isOwnerAlive: (BattleParticipant) -> Bool,
    ) -> [BattleCard] {
        guard !isFull, !buffer.isEmpty else { return [] }
        var consumed = 0
        var discarded: [BattleCard] = []
        for card in buffer {
            guard !isFull else { break }
            consumed += 1
            if isOwnerAlive(card.owner) {
                cards.append(card)
            } else {
                discarded.append(card)
            }
        }
        buffer.removeFirst(consumed)
        return discarded
    }

    public var isFull: Bool {
        cards.count >= Self.maxSize
    }
}

public enum BattlePlayError: Error, Equatable, Sendable {
    case battleOver
    case notPlayerTurn
    case cardNotInHand
    case ownerDefeated
    case ownerSkipping
    case insufficientHealth
    case insufficientBlock
}
