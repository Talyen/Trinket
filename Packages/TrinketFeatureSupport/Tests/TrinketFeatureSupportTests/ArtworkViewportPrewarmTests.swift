import Testing
@testable import TrinketFeatureSupport

private struct ViewportItem: Identifiable, Equatable {
    let id: String
    let thumbnail: String
}

@MainActor
struct ArtworkViewportPrewarmTests {
    @Test func `filtered and reordered artwork follows the current catalog order`() {
        let items = (0 ..< 30).reversed().filter { $0 != 10 }.map {
            ViewportItem(id: "\($0)", thumbnail: "new-thumb\($0 / 2)")
        }
        let names = ArtworkViewportPrewarm.windowNames(
            orderedItems: items, visibleIDs: ["0", "10", "29"], thumbnailName: { $0.thumbnail },
            prefetchRows: 1, estimatedColumns: 2,
        )
        #expect(names == ["new-thumb14", "new-thumb13", "new-thumb1", "new-thumb0"])
    }

    @Test(arguments: [
        (20, Set<String>(), Array(0 ..< 18)),
        (20, Set(["missing"]), Array(0 ..< 18)),
        (20, Set(["3", "4", "5"]), Array(0 ... 14)),
        (10, Set(["8", "9"]), Array(5 ... 9)),
    ])
    func `window spans visible rows plus prefetch rows and clamps to the collection`(
        itemCount: Int,
        visibleIDs: Set<String>,
        expectedIndices: [Int],
    ) {
        let items = (0 ..< itemCount).map { ViewportItem(id: "\($0)", thumbnail: "thumb\($0)") }
        let names = ArtworkViewportPrewarm.windowNames(
            orderedItems: items,
            visibleIDs: visibleIDs,
            thumbnailName: { $0.thumbnail },
            prefetchRows: 3,
            estimatedColumns: 3,
        )
        #expect(names == expectedIndices.map { "thumb\($0)" })
    }

    @Test func `deduplicates thumbnail names`() {
        let items = [
            ViewportItem(id: "a", thumbnail: "same"),
            ViewportItem(id: "b", thumbnail: "same"),
            ViewportItem(id: "c", thumbnail: "other"),
        ]
        let names = ArtworkViewportPrewarm.windowNames(
            orderedItems: items,
            visibleIDs: ["a"],
            thumbnailName: { $0.thumbnail },
            prefetchRows: 3,
            estimatedColumns: 3,
        )
        #expect(names == ["same", "other"])
    }

    @Test func `dispersed visible items prewarm per cluster`() {
        let items = (0 ..< 20).map { ViewportItem(id: "\($0)", thumbnail: "thumb\($0)") }
        let names = ArtworkViewportPrewarm.windowNames(
            orderedItems: items,
            visibleIDs: ["0", "10"],
            thumbnailName: { $0.thumbnail },
            prefetchRows: 1,
            estimatedColumns: 1,
        )
        #expect(names == ["thumb0", "thumb1", "thumb9", "thumb10", "thumb11"])
    }
}
