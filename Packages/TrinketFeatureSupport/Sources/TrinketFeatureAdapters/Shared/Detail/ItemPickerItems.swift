import Foundation
import TrinketContent
import TrinketCore

struct ItemPickerFilter: Equatable {
    var search = ""
    var rarity: Rarity?
    var keyword: Keyword?

    var isActive: Bool {
        !search.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty || rarity != nil || keyword != nil
    }
}

struct ItemPickerItems {
    private var inventory: [InventoryItem] = []
    private var lastLoadout = EquipmentLoadout()
    private var lastSlot: ItemSlot?
    private var labels: [String: (name: String, searchable: String)] = [:]
    private var searchLocale = Locale.current
    private var order: [String: Int] = [:]
    private(set) var eligible: [InventoryItem] = []
    private(set) var keywords: [Keyword] = []

    mutating func update(inventory: [InventoryItem], loadout: EquipmentLoadout, slot: ItemSlot, locale: Locale = .current) {
        let inventoryChanged = self.inventory != inventory
        let localeChanged = searchLocale != locale
        if !inventoryChanged, !localeChanged, lastLoadout == loadout, lastSlot == slot {
            return
        }
        if inventoryChanged || localeChanged {
            if localeChanged {
                labels.removeAll(keepingCapacity: true)
                order.removeAll(keepingCapacity: true)
            } else if !labels.isEmpty {
                let previousItems = Dictionary(uniqueKeysWithValues: self.inventory.lazy.map { ($0.id, $0) })
                // Keep cached descriptions only while their item and locale are unchanged.
                labels = Dictionary(uniqueKeysWithValues: inventory.compactMap { item in
                    guard previousItems[item.id] == item, let text = labels[item.id] else { return nil }
                    return (item.id, text)
                })
            }
            self.inventory = inventory
            searchLocale = locale
        }
        let candidates = loadout.equippableItems(in: slot, inventory: inventory)
        // Other slots cannot appear in this picker, so defer their localization until eligible.
        for item in candidates where labels[item.id] == nil {
            let name = item.localizedDisplayName(locale: locale)
            let fields = [name, item.baseType.localizedName(locale: locale)]
                + item.displayedAffixes.flatMap {
                    [ContentCopy.localized($0.title, locale: locale), ContentCopy.localized($0.description, locale: locale)]
                }
                + item.keywords.map { $0.localizedName(locale: locale) }
            labels[item.id] = (name, Self.normalized(fields.joined(separator: " "), locale: locale))
        }
        if order.isEmpty {
            let equippedID = loadout.itemID(for: slot)
            let sorted = candidates.sorted { lhs, rhs in
                if (lhs.id == equippedID) != (rhs.id == equippedID) {
                    return lhs.id == equippedID
                }
                return precedes(lhs, rhs)
            }
            order = Dictionary(uniqueKeysWithValues: sorted.enumerated().lazy.map { ($0.element.id, $0.offset) })
            eligible = sorted
        } else {
            let newItems = candidates.filter { order[$0.id] == nil }
            if !newItems.isEmpty {
                for item in newItems.sorted(by: precedes) {
                    order[item.id] = order.count
                }
            }
            eligible = candidates.sorted { order[$0.id, default: 0] < order[$1.id, default: 0] }
        }
        var candidateKeywords = Set<Keyword>()
        for candidate in candidates {
            for affix in candidate.affixes {
                candidateKeywords.formUnion(affix.keywords)
            }
        }
        keywords = candidateKeywords.sorted {
            Self.compare($0.localizedName(locale: locale), $1.localizedName(locale: locale), locale: locale) == .orderedAscending
        }
        lastLoadout = loadout
        lastSlot = slot
    }

    func matching(_ filter: ItemPickerFilter) -> [InventoryItem] {
        let words = Self.normalized(filter.search, locale: searchLocale).split(whereSeparator: \.isWhitespace)
        if words.isEmpty, filter.rarity == nil, filter.keyword == nil {
            return eligible
        }
        return eligible.filter { item in
            (filter.rarity == nil || item.rarity == filter.rarity)
                && (filter.keyword.map { keyword in item.affixes.contains { $0.keywords.contains(keyword) } } ?? true)
                && words.allSatisfy { labels[item.id]?.searchable.contains($0) == true }
        }
    }

    private static func normalized(_ text: String, locale: Locale = .current) -> String {
        text.folding(options: [.caseInsensitive, .diacriticInsensitive], locale: locale)
    }

    private static func rarityRank(_ rarity: Rarity) -> Int {
        switch rarity {
        case .unique: 0
        case .astral: 1
        case .basic: 2
        }
    }

    private static func compare(_ lhs: String, _ rhs: String, locale: Locale) -> ComparisonResult {
        lhs.compare(rhs, options: [.caseInsensitive, .widthInsensitive, .numeric], locale: locale)
    }

    private func precedes(_ lhs: InventoryItem, _ rhs: InventoryItem) -> Bool {
        if lhs.rarity != rhs.rarity {
            return Self.rarityRank(lhs.rarity) < Self.rarityRank(rhs.rarity)
        }
        let nameOrder = Self.compare(labels[lhs.id]?.name ?? lhs.displayName, labels[rhs.id]?.name ?? rhs.displayName, locale: searchLocale)
        return nameOrder == .orderedSame ? lhs.id < rhs.id : nameOrder == .orderedAscending
    }
}
