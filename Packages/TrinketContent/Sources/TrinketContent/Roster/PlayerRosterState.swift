import TrinketCore

public struct PlayerRosterState: Equatable, Sendable {
    public static let starterHeroID = "ranger"
    public static let starterCompanionID = "wolf"

    public var activeHeroID: String
    public var activeCompanionID: String
    public var unlockedHeroIDs: Set<String>
    public var unlockedCompanionIDs: Set<String>
    public var abilityLoadouts: [String: AbilityLoadout]
    public var progressions: [String: CombatantProgression]
    public var equipmentLoadouts: [String: EquipmentLoadout]
    public var unlockedTalents: [String: Set<String>]

    public var highestHeroLevel: Int {
        unlockedHeroIDs.lazy.compactMap { progressions[$0]?.level }.max() ?? 1
    }

    public var highestCompanionLevel: Int {
        unlockedCompanionIDs.lazy.compactMap { progressions[$0]?.level }.max() ?? 1
    }

    public var activePartyAverageLevel: Int {
        let heroLevel = max(1, progression(for: activeHeroDefinition).level)
        let companionLevel = max(1, progression(for: activeCompanionDefinition).level)
        return heroLevel / 2 + companionLevel / 2 + (heroLevel % 2 + companionLevel % 2) / 2
    }

    public static let maxGoldBalance = GoldBalance.maximum

    public var gold: Int = 0 {
        didSet {
            gold = Self.clampedGoldBalance(gold)
        }
    }

    public init(
        activeHeroID: String,
        activeCompanionID: String,
        unlockedHeroIDs: Set<String>,
        unlockedCompanionIDs: Set<String>,
        abilityLoadouts: [String: AbilityLoadout],
        progressions: [String: CombatantProgression],
        equipmentLoadouts: [String: EquipmentLoadout],
        unlockedTalents: [String: Set<String>] = [:],
        gold: Int = 0,
    ) {
        self.activeHeroID = activeHeroID
        self.activeCompanionID = activeCompanionID
        self.unlockedHeroIDs = unlockedHeroIDs
        self.unlockedCompanionIDs = unlockedCompanionIDs
        self.abilityLoadouts = abilityLoadouts
        self.progressions = progressions
        self.equipmentLoadouts = equipmentLoadouts
        self.unlockedTalents = unlockedTalents
        self.gold = Self.clampedGoldBalance(gold)
    }

    public static var freshStart: Self {
        Self(
            activeHeroID: starterHeroID,
            activeCompanionID: starterCompanionID,
            unlockedHeroIDs: [starterHeroID],
            unlockedCompanionIDs: [starterCompanionID],
            abilityLoadouts: [:],
            progressions: [
                starterHeroID: .initial,
                starterCompanionID: .initial,
            ],
            equipmentLoadouts: [:],
            unlockedTalents: [:],
        )
    }

    public static var testSeed: Self {
        Self(
            activeHeroID: starterHeroID,
            activeCompanionID: "wolf",
            unlockedHeroIDs: Set(GameContent.heroes.lazy.map(\.id)),
            unlockedCompanionIDs: Set(GameContent.companions.lazy.map(\.id)),
            abilityLoadouts: [:],
            progressions: [
                "knight": CombatantProgression(level: 2, currentXP: 3, requiredXP: 15),
                "rogue": CombatantProgression(level: 1, currentXP: 6, requiredXP: 10),
                "wizard": CombatantProgression(level: 3, currentXP: 2, requiredXP: 22),
                "ranger": CombatantProgression(level: 1, currentXP: 0, requiredXP: 10),
                "warlock": CombatantProgression(level: 1, currentXP: 0, requiredXP: 10),
                "bear": CombatantProgression(level: 1, currentXP: 0, requiredXP: 10),
                "frost_whelp": CombatantProgression(level: 1, currentXP: 0, requiredXP: 10),
                "lizard_scout": CombatantProgression(level: 1, currentXP: 0, requiredXP: 10),
                "panther": CombatantProgression(level: 1, currentXP: 0, requiredXP: 10),
                "phoenix": CombatantProgression(level: 1, currentXP: 0, requiredXP: 10),
                "wolf": CombatantProgression(level: 2, currentXP: 1, requiredXP: 15),
            ],
            equipmentLoadouts: [
                "knight": EquipmentLoadout(itemIDsBySlot: [
                    .weapon: "longsword-basic",
                    .armor: "plate_armor-basic",
                ]),
                "wizard": EquipmentLoadout(itemIDsBySlot: [
                    .weapon: "wand-basic",
                    .accessory: "ruby_ring-basic",
                ]),
                "wolf": EquipmentLoadout(itemIDsBySlot: [
                    .accessory: "sapphire_amulet-basic",
                ]),
            ],
        )
    }

    public func isUnlocked(_ combatant: Combatant) -> Bool {
        switch combatant.role {
        case .hero:
            unlockedHeroIDs.contains(combatant.id)
        case .companion:
            unlockedCompanionIDs.contains(combatant.id)
        case .enemy:
            false
        }
    }

    public func isHeroUnlocked(_ heroID: String) -> Bool {
        unlockedHeroIDs.contains(heroID)
    }

    public func isCompanionUnlocked(_ companionID: String) -> Bool {
        unlockedCompanionIDs.contains(companionID)
    }

    public func loadout(for combatant: Combatant) -> AbilityLoadout {
        abilityLoadouts[combatant.id] ?? combatant.abilityLoadout
    }

    public mutating func setLoadout(_ loadout: AbilityLoadout, for combatant: Combatant) {
        abilityLoadouts[combatant.id] = combatant.abilityChoices.withSelectedLoadout(loadout).selected
    }

    public func configuredCombatant(_ combatant: Combatant) -> Combatant {
        guard let loadout = abilityLoadouts[combatant.id] else {
            return combatant
        }
        return combatant.withAbilityLoadout(loadout)
    }

    public func progression(for combatant: Combatant) -> CombatantProgression {
        progressions[combatant.id] ?? .initial
    }

    public func equipmentLoadout(for combatant: Combatant) -> EquipmentLoadout {
        equipmentLoadouts[combatant.id] ?? EquipmentLoadout()
    }

    public func equippedCombatantID(for itemID: String) -> String? {
        equipmentLoadouts.first { _, loadout in
            loadout.itemIDsBySlot.values.contains(itemID)
        }?.key
    }

    public func equippedCombatantName(for itemID: String) -> String? {
        guard let combatantID = equippedCombatantID(for: itemID) else { return nil }
        return GameContent.combatant(matching: combatantID)?.name ?? combatantID
    }

    public mutating func setEquipmentLoadout(_ loadout: EquipmentLoadout, for combatant: Combatant) {
        equipmentLoadouts[combatant.id] = loadout
        equipmentLoadouts = EquipmentLoadout.enforcingUniqueItems(in: equipmentLoadouts, prioritizing: combatant.id)
    }

    @discardableResult
    public mutating func unequip(itemID: String) -> Bool {
        var didUnequip = false
        for (combatantID, loadout) in equipmentLoadouts {
            guard loadout.itemIDsBySlot.values.contains(itemID) else { continue }
            let retained = loadout.itemIDsBySlot.filter { $0.value != itemID }
            equipmentLoadouts[combatantID] = EquipmentLoadout(itemIDsBySlot: retained)
            didUnequip = true
        }
        return didUnequip
    }

    public mutating func setActiveHero(_ hero: Combatant) {
        guard hero.role == .hero, isUnlocked(hero) else { return }
        activeHeroID = hero.id
    }

    public mutating func setActiveCompanion(_ companion: Combatant) {
        guard companion.role == .companion, isUnlocked(companion) else { return }
        activeCompanionID = companion.id
    }

    @discardableResult
    public mutating func unlock(_ combatant: Combatant) -> Bool {
        switch combatant.role {
        case .hero:
            unlockHero(id: combatant.id)
        case .companion:
            unlockCompanion(id: combatant.id)
        case .enemy:
            false
        }
    }

    @discardableResult
    public mutating func unlockHero(id heroID: String) -> Bool {
        guard GameContent.hero(matching: heroID) != nil else { return false }
        let inserted = unlockedHeroIDs.insert(heroID).inserted
        if progressions[heroID] == nil {
            progressions[heroID] = .initial
        }
        return inserted
    }

    @discardableResult
    public mutating func unlockCompanion(id companionID: String) -> Bool {
        guard GameContent.companion(matching: companionID) != nil else { return false }
        let inserted = unlockedCompanionIDs.insert(companionID).inserted
        if progressions[companionID] == nil {
            progressions[companionID] = .initial
        }
        return inserted
    }

    @discardableResult
    public mutating func unlockCombatant(id combatantID: String) -> Bool {
        guard let combatant = GameContent.combatant(matching: combatantID) else { return false }
        return unlock(combatant)
    }

    public mutating func unlockAllCombatants(atLevel level: Int = 20) {
        let progression = CombatantProgression.at(level: level)
        unlockedHeroIDs = Set(GameContent.heroes.lazy.map(\.id))
        unlockedCompanionIDs = Set(GameContent.companions.lazy.map(\.id))
        for combatantID in unlockedHeroIDs.union(unlockedCompanionIDs) {
            progressions[combatantID] = progression
        }
    }

    @discardableResult
    public mutating func grantExperience(_ amount: Int, to combatant: Combatant) -> Int {
        let current = progression(for: combatant)
        let granted = ExperienceScaling.cappedAward(amount, for: current)
        guard granted > 0 else { return 0 }
        progressions[combatant.id] = current.addingExperience(granted)
        return granted
    }

    public mutating func grantGold(_ amount: Int) {
        guard amount > 0 else { return }
        let current = Self.clampedGoldBalance(gold)
        gold = current + min(amount, Self.maxGoldBalance - current)
    }

    public static func clampedGoldBalance(_ amount: Int) -> Int {
        GoldBalance.clamped(amount)
    }

    public static func reservedGold(from pendingProduction: [HomesteadResource: Double]) -> Int {
        let pending = pendingProduction[.gold, default: 0]
        guard pending.isFinite, pending > 0 else { return 0 }
        return Int(min(pending, Double(maxGoldBalance)).rounded(.up))
    }

    public static func availableGoldCapacity(gold: Int, reservedGold: Int) -> Int {
        availableGoldCapacity(gold: gold, reservedGold: reservedGold, limit: maxGoldBalance)
    }

    static func availableGoldCapacity(gold: Int, reservedGold: Int, limit: Int) -> Int {
        max(0, SaturatedArithmetic.saturatingSub(SaturatedArithmetic.saturatingSub(limit, gold), reservedGold))
    }

    public static func cappedPendingGold(_ amount: Double) -> Double {
        min(max(amount, 0), Double(maxGoldBalance))
    }

    @discardableResult
    public mutating func spendGold(_ amount: Int) -> Bool {
        guard amount > 0, gold >= amount else { return false }
        gold -= amount
        return true
    }

    public var heroes: [Combatant] {
        GameContent.heroes.compactMap { isUnlocked($0) ? configuredCombatant($0) : nil }
    }

    public var companions: [Combatant] {
        GameContent.companions.compactMap { isUnlocked($0) ? configuredCombatant($0) : nil }
    }

    public var collectionHeroes: [Combatant] {
        orderedCollectionCombatants(GameContent.heroes)
    }

    public var collectionCompanions: [Combatant] {
        orderedCollectionCombatants(GameContent.companions)
    }

    public var activeHero: Combatant {
        configuredCombatant(activeHeroDefinition)
    }

    var activeHeroDefinition: Combatant {
        activeCombatant(id: activeHeroID, role: .hero, catalog: GameContent.heroes, starterID: Self.starterHeroID)
    }

    public var activeCompanion: Combatant {
        configuredCombatant(activeCompanionDefinition)
    }

    var activeCompanionDefinition: Combatant {
        activeCombatant(id: activeCompanionID, role: .companion, catalog: GameContent.companions, starterID: Self.starterCompanionID)
    }

    private func activeCombatant(id: String, role: Combatant.Role, catalog: [Combatant], starterID: String) -> Combatant {
        if let combatant = GameContent.combatant(matching: id), combatant.role == role, isUnlocked(combatant) {
            return combatant
        }
        if let firstUnlocked = catalog.first(where: { isUnlocked($0) }) {
            return firstUnlocked
        }
        if let starter = catalog.first(where: { $0.id == starterID }) ?? catalog.first {
            return starter
        }
        preconditionFailure("GameContent party catalogs must be non-empty")
    }

    private func orderedCollectionCombatants(_ combatants: [Combatant]) -> [Combatant] {
        combatants.enumerated()
            .map { offset, original in
                let combatant = configuredCombatant(original)
                let unlocked = isUnlocked(combatant)
                return (
                    offset: offset, combatant: combatant, unlocked: unlocked,
                    free: ContentAccessPolicy.isFreeCombatant(combatant.id),
                    level: unlocked ? progression(for: combatant).level : 0,
                )
            }
            .sorted { left, right in
                if left.unlocked != right.unlocked {
                    return left.unlocked
                }
                if left.free != right.free {
                    return left.free
                }
                if left.unlocked, left.level != right.level {
                    return left.level > right.level
                }
                return left.offset < right.offset
            }
            .map(\.combatant)
    }
}

// MARK: - Recruitment

public extension PlayerRosterState {
    func eligibleRecruitEventIDs(access: ContentAccessPolicy) -> [String] {
        GameContent.eligibleRecruitEventIDs(
            unlockedHeroIDs: unlockedHeroIDs, unlockedCompanionIDs: unlockedCompanionIDs, access: access,
        )
    }

    // MARK: - Talents

    func unlockedTalents(for combatantID: String) -> Set<String> {
        unlockedTalents[combatantID] ?? []
    }

    mutating func setUnlockedTalents(_ talents: Set<String>, for combatantID: String) {
        unlockedTalents[combatantID] = talents
    }

    func availableTalentPoints(for combatantID: String) -> Int {
        let prog = progressions[combatantID] ?? .initial
        let unlockedCount = unlockedTalents(for: combatantID).count
        return prog.availableTalentPoints(unlockedCount: unlockedCount)
    }

    func hasUnlockableTalent(for combatantID: String) -> Bool {
        guard let config = CombatantTalentCatalog.configIfAvailable(for: combatantID) else {
            return false
        }
        return config.hasUnlockableNode(
            unlockedNodeIDs: unlockedTalents(for: combatantID),
            availablePoints: availableTalentPoints(for: combatantID),
        )
    }

    @discardableResult
    mutating func unlockTalent(
        node: TalentNode,
        inTree tree: TalentTree,
        for combatantID: String,
    ) -> Bool {
        guard let config = CombatantTalentCatalog.configIfAvailable(for: combatantID),
              let ownedTree = config.tree(matching: tree.id),
              ownedTree == tree
        else {
            return false
        }
        var currentUnlocked = unlockedTalents(for: combatantID)
        let points = availableTalentPoints(for: combatantID)

        guard ownedTree.canUnlock(node: node, unlockedNodeIDs: currentUnlocked, availablePoints: points) else {
            return false
        }

        currentUnlocked.insert(node.id)
        let budget = (progressions[combatantID] ?? .initial).totalTalentPoints
        guard config.cappedUnlocks(currentUnlocked, budget: budget) == currentUnlocked else {
            return false
        }
        setUnlockedTalents(currentUnlocked, for: combatantID)
        return true
    }

    mutating func resetTalents(for combatantID: String) {
        unlockedTalents.removeValue(forKey: combatantID)
    }
}
