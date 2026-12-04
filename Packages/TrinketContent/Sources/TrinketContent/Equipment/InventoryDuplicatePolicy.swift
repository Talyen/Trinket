public enum InventoryDuplicatePolicy {
    public static func containsDuplicate(of candidate: InventoryItem, in items: [InventoryItem]) -> Bool {
        guard candidate.isTrinket || candidate.rarity == .unique else {
            return items.contains { $0.id == candidate.id }
        }
        return items.contains {
            $0.id == candidate.id || ($0.templateID == candidate.templateID
                && (($0.isTrinket && candidate.isTrinket) || ($0.rarity == .unique && candidate.rarity == .unique)))
        }
    }

    public static func deduplicated(_ items: [InventoryItem]) -> [InventoryItem] {
        guard items.count > 1 else { return items }
        var keys = OwnershipKeys()
        guard let firstDuplicate = items.firstIndex(where: { !keys.admit($0) }) else { return items }
        var result: [InventoryItem] = []
        result.reserveCapacity(items.count - 1)
        result.append(contentsOf: items[..<firstDuplicate])
        for item in items.dropFirst(firstDuplicate + 1) where keys.admit(item) {
            result.append(item)
        }
        return result
    }

    public static func appendUniqueItems(_ candidates: some Sequence<InventoryItem>, to items: inout [InventoryItem]) {
        var keys = OwnershipKeys()
        for item in items {
            keys.record(item)
        }
        for item in candidates where keys.admit(item) {
            items.append(item)
        }
    }

    private struct OwnershipKeys {
        var instances: Set<String> = []
        var trinkets: Set<String> = []
        var uniques: Set<String> = []

        mutating func record(_ item: InventoryItem) {
            instances.insert(item.id)
            recordTemplates(item)
        }

        private mutating func recordTemplates(_ item: InventoryItem) {
            if item.isTrinket {
                trinkets.insert(item.templateID)
            }
            if item.rarity == .unique {
                uniques.insert(item.templateID)
            }
        }

        mutating func admit(_ item: InventoryItem) -> Bool {
            // A rejected item must not reserve any of its other ownership keys.
            guard !item.isTrinket || !trinkets.contains(item.templateID),
                  item.rarity != .unique || !uniques.contains(item.templateID),
                  instances.insert(item.id).inserted else { return false }
            recordTemplates(item)
            return true
        }
    }
}
