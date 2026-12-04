import Foundation
import TrinketCore

public enum ChapterTheme: String, Codable, Hashable, Sendable {
    case forest
    case dungeon
    case desert
    case tundra
    case crimsonVale = "crimson-vale"
    case sunAbbey = "sun-abbey"
    case shatteredPass = "shattered-pass"
}

public struct Chapter: Identifiable, Hashable, Sendable {
    public let id: String
    public let number: Int
    public let title: String
    public let theme: ChapterTheme
    public let stages: [Stage]

    public init(id: String, number: Int, title: String, theme: ChapterTheme, stages: [Stage]) {
        self.id = id
        self.number = number
        self.title = title
        self.theme = theme
        self.stages = stages
    }
}

public struct Stage: Identifiable, Hashable, Sendable {
    public let id: String
    public let chapterID: String
    public let chapterNumber: Int
    public let stageNumber: Int
    public let encounter: StageEncounter
    public let rewards: StageReward

    public init(
        id: String,
        chapterID: String,
        chapterNumber: Int,
        stageNumber: Int,
        encounter: StageEncounter,
        rewards: StageReward,
    ) {
        self.id = id
        self.chapterID = chapterID
        self.chapterNumber = chapterNumber
        self.stageNumber = stageNumber
        self.encounter = encounter
        self.rewards = rewards
    }

    public var isBossEncounter: Bool {
        GameContent.isBoss(enemyID: encounter.battleEnemyID)
    }

    public func resolvedBattleEnemyID(worldSeed: UInt64) -> String? {
        if let enemyID = encounter.battleEnemyID {
            return enemyID
        }
        guard case .randomBattle = encounter else { return nil }
        return GameContent.pickRandomNonBossEnemyID(forStageID: id, worldSeed: worldSeed)
    }

    public var mysteryEvent: MysteryEvent? {
        if let eventID = encounter.mysteryEventID {
            return GameContent.mysteryEvent(matching: eventID)
        }
        guard let eventID = encounter.recruitEventID else { return nil }
        return GameContent.recruitEvent(matching: eventID)
    }
}

enum StageTypeIconID {
    static let battle = "sf:bolt.shield.fill"
    static let boss = "sf:crown.fill"
    static let shop = "sf:storefront.fill"
    static let mystery = "sf:sparkles"
    static let recruitHero = "sf:person.2.fill"
    static let recruitCompanion = "sf:pawprint.fill"
    static let entrance = "sf:door.left.hand.open"
}

public enum StageEncounter: Hashable, Sendable {
    case battle(enemyID: String)
    case randomBattle
    case shop
    case mysteryEvent(eventID: String)
    case recruit(eventID: String)

    public static let randomCompanionRecruitID = "random-companion"

    public var title: String {
        switch self {
        case .battle, .randomBattle:
            "Battle"
        case .shop:
            "Shop"
        case .mysteryEvent:
            "Mystery"
        case .recruit:
            "Recruit"
        }
    }

    public var iconID: String {
        switch self {
        case let .battle(enemyID):
            GameContent.isBoss(enemyID: enemyID)
                ? StageTypeIconID.boss
                : StageTypeIconID.battle
        case .randomBattle:
            StageTypeIconID.battle
        case .shop:
            StageTypeIconID.shop
        case .mysteryEvent:
            StageTypeIconID.mystery
        case let .recruit(eventID):
            GameContent.recruitEncounterIconID(forEventID: eventID)
        }
    }

    public var primaryActionTitle: String {
        switch self {
        case .battle, .randomBattle:
            "Battle"
        case .shop:
            "Shop"
        case .mysteryEvent:
            "Approach"
        case .recruit:
            "Recruit"
        }
    }

    public var isCombat: Bool {
        switch self {
        case .battle, .randomBattle:
            true
        case .shop, .mysteryEvent, .recruit:
            false
        }
    }

    public var battleEnemyID: String? {
        if case let .battle(enemyID) = self {
            return enemyID
        }
        return nil
    }

    public var mysteryEventID: String? {
        if case let .mysteryEvent(eventID) = self {
            return eventID.isEmpty ? nil : eventID
        }
        return nil
    }

    public var recruitEventID: String? {
        if case let .recruit(eventID) = self {
            return eventID
        }
        return nil
    }

    public var eventID: String? {
        if let mysteryEventID {
            return mysteryEventID
        }
        guard let recruitEventID, !recruitEventID.isEmpty, recruitEventID != Self.randomCompanionRecruitID else {
            return nil
        }
        return recruitEventID
    }
}

public struct StageReward: Hashable, Sendable {
    public let gold: Int
    public let itemTemplateIDs: [String]
    public let materialRewards: [ResourceAmount]

    public var resolvedMaterials: [ResourceAmount] {
        materialRewards.filter { $0.resource != .gold && $0.quantity > 0 }
    }

    public static let empty = Self(gold: 0, itemTemplateIDs: [], materialRewards: [])

    public init(gold: Int, itemTemplateIDs: [String], materialRewards: [ResourceAmount] = []) {
        self.gold = gold
        self.itemTemplateIDs = itemTemplateIDs
        self.materialRewards = materialRewards
    }
}
