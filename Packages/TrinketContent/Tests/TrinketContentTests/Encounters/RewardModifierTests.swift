import Foundation
import Testing
import TrinketCore
@testable import TrinketContent

struct RewardModifierTests {
    @Test func `rare modifier doubles only its eligible tier weight`() throws {
        let tiers = Set(ItemDropTier.allCases)
        let ordinary = ItemLootPolicy.probabilities(
            level: 20, bossContent: false, astralChanceBonusPercent: 0, availableTiers: tiers,
        )
        let favored = ItemLootPolicy.probabilities(
            level: 20, bossContent: false, astralChanceBonusPercent: 0,
            availableTiers: tiers, favoredTier: .unique,
            tierWeightBonusPercent: RewardModifier.rareTierWeightBonusPercent,
        )
        let index = try #require(ItemDropTier.allCases.firstIndex(of: .unique))
        let ordinaryOdds = ordinary[index] / (1 - ordinary[index])
        let favoredOdds = favored[index] / (1 - favored[index])
        #expect(abs(favoredOdds / ordinaryOdds - 2) < 0.000001)
    }

    @Test func `reward identifiers round trip and preserve existing saves`() throws {
        for modifier in RewardModifier.allCases {
            let encoded = try JSONEncoder().encode(modifier)
            #expect(try JSONDecoder().decode(RewardModifier.self, from: encoded) == modifier)
            #expect(try JSONDecoder().decode(String.self, from: encoded) == modifier.rawValue)
        }
        #expect(try JSONDecoder().decode(RewardModifier.self, from: Data(#""gold""#.utf8)) == .gold)
        #expect(try JSONDecoder().decode(RewardModifier.self, from: Data(#""keyword.deathsDoor""#.utf8)) == .keyword(.deathsDoor))
        #expect(RewardModifier(rawValue: "keyword.deathsDoor") == .keyword(.deathsDoor))
        #expect(RewardModifier(rawValue: "keyword.death's door") == .keyword(.deathsDoor))
        #expect(try JSONDecoder().decode(RewardModifier.self, from: Data(#""keyword.death's door""#.utf8)) == .keyword(.deathsDoor))
        #expect(RewardModifier(rawValue: "unknown") == nil)
        #expect(RewardModifier(rawValue: "keyword.unknown") == nil)
        #expect(Set(RewardModifier.allCases.map(\.rawValue)).count == RewardModifier.allCases.count)
    }

    @Test func `hoards keep tier bonuses distinct from guarantees and have usable item pools`() {
        #expect(RewardModifier.astral.favoredItemTier == .astral)
        #expect(RewardModifier.astral.requiredItemTier == nil)
        #expect(RewardModifier.astralHoard.requiredItemTier == .astral)
        #expect(RewardModifier.trinketHoard.requiredItemTier == .trinket)
        #expect(RewardModifier.uniqueHoard.requiredItemTier == .unique)
        for modifier in [RewardModifier.armsHoard, .armorHoard, .ringHoard, .amuletHoard] {
            let ids = modifier.requiredBaseTypeIDs ?? []
            #expect(!ids.isEmpty)
            #expect(ids.allSatisfy { id in GameContent.itemBaseTypes.contains { $0.id == id } })
        }
        #expect(RewardModifier.ringHoard.requiredBaseTypeIDs?.isDisjoint(
            with: RewardModifier.amuletHoard.requiredBaseTypeIDs ?? [],
        ) == true)
        let eligible = RewardModifier.eligible(
            ownedTrinketIDs: Set(GameContent.trinketItems.map(\.templateID)),
            ownedUniqueIDs: Set(GameContent.uniqueItems.map(\.templateID)),
        )
        #expect(!eligible.contains(.trinketHoard))
        #expect(!eligible.contains(.uniqueHoard))
        #expect(RewardModifier.trinketHoard.resolved(
            ownedTrinketIDs: Set(GameContent.trinketItems.map(\.templateID)), ownedUniqueIDs: [],
        ) == .gold)
    }

    @Test func `eligible rewards agree with individual resolution for collectible ownership`() {
        let trinkets = Set(GameContent.trinketItems.map(\.templateID))
        let uniques = Set(GameContent.uniqueItems.map(\.templateID))
        for ownedTrinkets in [Set<String>(), trinkets] {
            for ownedUniques in [Set<String>(), uniques] {
                let expected = RewardModifier.allCases.filter {
                    $0.resolved(ownedTrinketIDs: ownedTrinkets, ownedUniqueIDs: ownedUniques) == $0
                }
                #expect(RewardModifier.eligible(ownedTrinketIDs: ownedTrinkets, ownedUniqueIDs: ownedUniques) == expected)
            }
        }
    }

    @Test func `collectible ownership and boss fallbacks preserve the offered experience bonus`() {
        let exhausted = RewardOwnership(
            ownedTrinketIDs: Set(GameContent.trinketItems.map(\.templateID)),
            ownedUniqueIDs: Set(GameContent.uniqueItems.map(\.templateID)),
        )
        for ownership in [RewardOwnership(), exhausted] {
            for boss in [false, true] {
                for modifier in RewardModifier.allCases {
                    let resolved = ownership.resolved(modifier, enemyIsBoss: boss)
                    #expect(resolved.experienceBonusPercent == modifier.experienceBonusPercent)
                }
            }
        }
    }

    @Test(arguments: Keyword.allCases)
    func `every keyword guarantees matching generated gear with normal affix counts`(keyword: Keyword) throws {
        let matchingBases = GameContent.itemBaseTypes.filter { base in
            base.slot != .trinket && base.keywordAffinities.contains(keyword)
                && GameContent.itemAffixDefinitions.contains { $0.isEligible(for: base) && $0.keywords.contains(keyword) }
        }
        #expect(!matchingBases.isEmpty)
        for tier in [ItemDropTier.basic, .astral] {
            for seed in UInt64(1) ... 8 {
                var rng = SeededRandomNumberGenerator(seed: seed)
                let item = ItemRewardGenerator.generate(
                    id: "guaranteed", rewardLevel: 20, bossContent: false, allowedTiers: [tier], requiredKeyword: keyword,
                    ownedTrinketIDs: [], ownedUniqueIDs: [], using: &rng,
                )
                #expect(!item.isTrinket)
                #expect(item.rarity == (tier == .basic ? .basic : .astral))
                #expect(item.baseType.keywordAffinities.contains(keyword))
                #expect(item.affixes.contains { $0.keywords.contains(keyword) })
                #expect((tier == .basic ? 1 ... 2 : 3 ... 4).contains(item.affixes.count))
                #expect(Set(item.affixes.map(\.id)).count == item.affixes.count)
                for affix in item.affixes {
                    let definition = try #require(GameContent.itemAffixDefinition(matching: affix.id))
                    #expect(definition.isEligible(for: item.baseType))
                }
            }
        }
    }

    @Test(arguments: [false, true])
    func `keyword rewards preserve relative basic astral tier weights`(boss: Bool) {
        let probabilities = ItemLootPolicy.probabilities(
            level: 30, bossContent: boss, astralChanceBonusPercent: 30, availableTiers: [.basic, .astral],
        )
        for seed in UInt64(1) ... 16 {
            var expectedRNG = SeededRandomNumberGenerator(seed: seed)
            let expected = ItemLootPolicy.roll(probabilities: probabilities, using: &expectedRNG)
            var rng = SeededRandomNumberGenerator(seed: seed)
            let item = ItemRewardGenerator.generate(
                id: "tier", rewardLevel: 30, bossContent: boss, astralChanceBonusPercent: 30, requiredKeyword: .bleed,
                ownedTrinketIDs: [], ownedUniqueIDs: [], using: &rng,
            )
            #expect(item.rarity == (expected == .basic ? .basic : .astral))
        }
    }

    @Test func `reward selection reaches every eligible reward and excludes exhausted collectibles`() throws {
        let eligible = RewardModifier.eligible(
            ownedTrinketIDs: Set(GameContent.trinketItems.map(\.templateID)),
            ownedUniqueIDs: Set(GameContent.uniqueItems.map(\.templateID)),
        )
        for boss in [false, true] {
            let enemy = try #require(GameContent.enemies.first { $0.isBoss == boss })
            let type: LabyrinthNodeType = boss ? .boss : .battle
            // Find the reward category once, then exercise each eligible choice
            // directly instead of waiting for a random sweep to collect them all.
            let seed = try #require((UInt64(0) ..< 32).first { seed in
                var rng = SeededRandomNumberGenerator(seed: seed)
                return NodeModifierCatalog.pickModifier(
                    for: type, enemyID: enemy.id, eligibleRewards: [.gold], using: &rng,
                ) == NodeModifierCatalog.rewardID(.gold)
            })
            for reward in eligible where !boss || !reward.isItemFocused {
                let expectedID = NodeModifierCatalog.rewardID(reward)
                var rng = SeededRandomNumberGenerator(seed: seed)
                #expect(NodeModifierCatalog.pickModifier(
                    for: type, enemyID: enemy.id, eligibleRewards: [reward], using: &rng,
                ) == expectedID)

                var alternativeRNG = SeededRandomNumberGenerator(seed: seed)
                let alternativeID = try #require(NodeModifierCatalog.pickModifier(
                    for: type, enemyID: enemy.id, eligibleRewards: eligible,
                    excluding: expectedID, using: &alternativeRNG,
                ))
                let alternative = try #require(NodeModifierCatalog.modifier(id: alternativeID))
                #expect(alternativeID != expectedID)
                guard case let .reward(selected) = alternative.effect else {
                    Issue.record("The same category draw must still select a reward")
                    continue
                }
                #expect(eligible.contains(selected))
            }
        }
    }

    @Test func `boss generation excludes item modifiers while preserving legacy saved IDs`() throws {
        let enemy = try #require(GameContent.enemies.first { $0.isBoss })
        let legacyID = NodeModifierCatalog.rewardID(.armsHoard)
        #expect(NodeModifierCatalog.resolvedModifierIDs(
            for: .boss, enemyID: enemy.id, existingModifierIDs: [legacyID], worldSeed: 7, nodeID: "legacy-boss",
        ) == [legacyID])
        for seed in UInt64(0) ..< 64 {
            var rng = SeededRandomNumberGenerator(seed: seed)
            let offer = ContractGenerator.makeOffer(difficulty: .hard, using: &rng)
            #expect(!offer.rewardModifier.isItemFocused)
            let id = try #require(NodeModifierCatalog.pickModifier(for: .boss, enemyID: enemy.id, using: &rng))
            let definition = try #require(NodeModifierCatalog.modifier(id: id))
            if case let .reward(reward) = definition.effect {
                #expect(!reward.isItemFocused)
            }
            for spire in GameContent.spires {
                let floor = try #require(GameContent.spireFloor(spireID: spire.id, floor: 10))
                if case let .reward(reward) = GameContent.spireModifier(for: floor, worldSeed: seed)?.effect {
                    #expect(!reward.isItemFocused)
                }
            }
        }
    }

    @Test func `repair excludes exhausted rewards without rerolling valid saved IDs`() throws {
        let enemy = try #require(GameContent.enemies.first { !$0.isBoss })
        let exhaustedID = NodeModifierCatalog.rewardID(.unique)
        #expect(NodeModifierCatalog.resolvedModifierIDs(
            for: .battle, enemyID: enemy.id, existingModifierIDs: [exhaustedID],
            worldSeed: 7, nodeID: "saved", eligibleRewards: [.gold],
        ) == [exhaustedID])
        for seed in UInt64(1) ... 64 {
            let repaired = NodeModifierCatalog.resolvedModifierIDs(
                for: .battle, enemyID: enemy.id, existingModifierIDs: [NodeModifierID("unknown")],
                worldSeed: seed, nodeID: "repaired", eligibleRewards: [.gold],
            )
            let definition = try #require(NodeModifierCatalog.modifiers(ids: repaired).first)
            if case let .reward(reward) = definition.effect {
                #expect(reward == .gold)
            }
        }
    }

    @Test func `shared rewards retain legacy node IDs and combat-only eligibility`() throws {
        for (reward, id) in [(RewardModifier.gold, "bountyMark"), (.experience, "scholarsToll"), (.materials, "scavengersLuck")] {
            #expect(NodeModifierCatalog.rewardID(reward).rawValue == id)
        }
        for reward in RewardModifier.allCases {
            let id = NodeModifierCatalog.rewardID(reward)
            let definition = try #require(NodeModifierCatalog.modifier(id: id))
            #expect(definition.effect == .reward(reward))
            #expect(definition.applies(to: .battle) && definition.applies(to: .boss))
            #expect(!definition.applies(to: .shop) && !definition.applies(to: .recruit) && !definition.applies(to: .entrance))
            #expect(definition.applies(to: .mystery) == [.gold, .experience, .materials].contains(reward))
        }
    }
}
