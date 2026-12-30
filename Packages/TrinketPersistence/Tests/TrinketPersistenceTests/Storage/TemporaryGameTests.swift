import Foundation
import Testing
import TrinketContent
@testable import TrinketPersistence

@MainActor
struct TemporaryGameTests {
    /// Hides the saved database behind unreadable bytes, as a failed open would.
    private func playTemporaryGame(in context: PersistenceTestContext, gold: Int) throws {
        let storeURL = context.storeURL()
        let hidden = storeURL.deletingLastPathComponent().appending(path: "hidden")
        try FileManager.default.createDirectory(at: hidden, withIntermediateDirectories: true)
        let names = ["", "-wal", "-shm"].map { storeURL.lastPathComponent + $0 }
        for name in names {
            let file = storeURL.deletingLastPathComponent().appending(path: name)
            if FileManager.default.fileExists(atPath: file.path) {
                try FileManager.default.moveItem(at: file, to: hidden.appending(path: name))
            }
        }
        try Data("unreadable database".utf8).write(to: storeURL)
        do {
            let temporary = try context.makeReloadedStore()
            #expect(temporary.isTemporaryGame)
            #expect(temporary.persistFixtureBatch(logging: "Temporary fixture") { $0.roster.gold = gold })
        }
        // A second failed open resumes the same temporary game.
        let resumed = try context.makeReloadedStore()
        #expect(resumed.isTemporaryGame)
        #expect(resumed.roster.gold == gold)
        try FileManager.default.removeItem(at: storeURL)
        for name in names where FileManager.default.fileExists(atPath: hidden.appending(path: name).path) {
            try FileManager.default.moveItem(
                at: hidden.appending(path: name), to: storeURL.deletingLastPathComponent().appending(path: name),
            )
        }
    }

    @Test(arguments: [0, 1])
    func `real progress returns after a temporary game`(resets: Int) throws {
        let context = try PersistenceTestContext()
        var original: PlayerSaveStore? = try context.makeSaveStore()
        for _ in 0 ..< resets {
            try original?.resetGameplayProgress()
        }
        #expect(original?.persistFixtureBatch(logging: "Real fixture") { $0.roster.gold = 500 } == true)
        let expected = try #require(original?.currentSave)
        original = nil
        try playTemporaryGame(in: context, gold: 9)

        let restored = try context.makeReloadedStore()
        #expect(restored.currentSave == expected)
        #expect(!restored.isTemporaryGame)
        #expect(!restored.isPersistenceDegraded)
        let setAside = try Data(contentsOf: PendingSaveRecovery.url(for: context.storeURL(), kind: .previous))
        #expect(try JSONDecoder().decode(PendingSaveRecovery.Record.self, from: setAside).restoredSave().roster.gold == 9)
        #expect(try context.makeReloadedStore().currentSave == expected)
    }

    @Test func `temporary game is kept when the saved game has no progress`() throws {
        let context = try PersistenceTestContext()
        var original: PlayerSaveStore? = try context.makeSaveStore()
        try original?.resetGameplayProgress()
        var account = CloudDeviceState()
        account.activeAccountID = "account"
        try original?.commitCloudState(account)
        let generation = try #require(original?.currentSave.sessionGeneration)
        original = nil
        try playTemporaryGame(in: context, gold: 9)
        let restored = try context.makeReloadedStore()
        #expect(restored.roster.gold == 9)
        #expect(restored.currentSave.sessionGeneration == generation)
        #expect(restored.cloudDeviceState.activeAccountID == "account")
        #expect(try context.makeReloadedStore().roster.gold == 9)
    }

    @Test func `confirmed reset during a temporary game stays reset`() throws {
        let context = try PersistenceTestContext()
        try Data("unreadable database".utf8).write(to: context.storeURL())
        var store: PlayerSaveStore? = try context.makeReloadedStore()
        #expect(store?.persistFixtureBatch(logging: "Temporary fixture") { $0.roster.gold = 9 } == true)
        try store?.resetGameplayProgress()
        #expect(store?.isTemporaryGame == false)
        #expect(store?.persistFixtureBatch(logging: "Play after reset") { $0.roster.gold = 3 } == true)
        store = nil
        #expect(try context.makeReloadedStore().roster.gold == 3)
    }
}
