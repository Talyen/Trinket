import Testing
import TrinketContent
import TrinketCore
@testable import TrinketPersistence

extension CloudSaveSyncTests {
    @Test(arguments: [true, false])
    @MainActor func `lost cloud save waits for the player before uploading again`(deletedByPlayer: Bool) async throws {
        let context = try PersistenceTestContext()
        let transport = CloudSaveTestTransport()
        let store = try cloudStore(context, transport: transport)
        let sync = try #require(store.cloudSync)
        try store.resetGameplayProgress()
        #expect(await sync.synchronize())
        try store.resetGameplayProgress()
        try store.performFixtureMutation { $0.roster.gold = 70 }
        #expect(await sync.synchronize())
        let resetCount = await transport.account().head?.head.resetCount

        await transport.loseSave(reported: deletedByPlayer)
        #expect(await sync.synchronize() == false)
        #expect(store.cloudSaveLoss == CloudSaveLoss(wasDeletedByPlayer: deletedByPlayer))
        #expect(await transport.account().head == nil)
        #expect(store.roster.gold == 70)
        #expect(try context.makeReloadedStore().cloudDeviceState.account.loss?.wasDeletedByPlayer == deletedByPlayer)

        #expect(sync.resolveLoss(uploads: true).value)
        #expect(await sync.synchronize())
        #expect(store.cloudSaveLoss == nil)
        #expect(await transport.account().head?.head.revision.snapshot.roster.gold == 70)
        #expect(await transport.account().head?.head.resetCount == resetCount)
    }

    @Test @MainActor func `keeping progress on this device stops sync until the player turns it on`() async throws {
        let context = try PersistenceTestContext()
        let transport = CloudSaveTestTransport()
        let store = try cloudStore(context, transport: transport)
        let sync = try #require(store.cloudSync)
        #expect(await sync.synchronize())
        await transport.loseSave(reported: true)
        #expect(await sync.synchronize() == false)
        #expect(sync.resolveLoss(uploads: false).value)
        #expect(!store.resetAffectsCloudProgress)
        try store.resetGameplayProgress()
        #expect(!store.cloudDeviceState.account.resetRequested)
        try store.performFixtureMutation { $0.roster.gold = 25 }
        #expect(await sync.synchronize())
        #expect(await transport.account().head == nil)

        let reloaded = try cloudStore(context, transport: transport)
        #expect(reloaded.cloudSaveLoss?.keepsLocal == true)
        #expect(await reloaded.cloudSync?.synchronize() == true)
        #expect(await transport.account().head == nil)
        #expect(reloaded.cloudSync?.resolveLoss(uploads: true).value == true)
        #expect(await reloaded.cloudSync?.synchronize() == true)
        #expect(await transport.account().head?.head.revision.snapshot.roster.gold == 25)
    }

    @Test(arguments: ["unnoticed", "asked", "uploads too"])
    @MainActor func `second device merges with a recreated cloud save`(secondDevice: String) async throws {
        let transport = CloudSaveTestTransport()
        let first = try PersistenceTestContext()
        let second = try PersistenceTestContext()
        let a = try cloudStore(first, transport: transport)
        try a.performFixtureMutation { $0.journey.completedStageIDs = ["chapter-1-stage-1"] }
        #expect(await a.cloudSync?.synchronize() == true)
        let b = try cloudStore(second, transport: transport)
        #expect(await b.cloudSync?.synchronize() == true)
        // The device that uploads first has not seen the other's last win.
        try b.performFixtureMutation { $0.journey.completedStageIDs.insert("chapter-1-stage-2") }
        #expect(await b.cloudSync?.synchronize() == true)

        await transport.loseSave(reported: true)
        #expect(await a.cloudSync?.synchronize() == false)
        if secondDevice != "unnoticed" {
            #expect(await b.cloudSync?.synchronize() == false)
        }
        #expect(a.cloudSync?.resolveLoss(uploads: true).value == true)
        #expect(await a.cloudSync?.synchronize() == true)
        if secondDevice == "uploads too" {
            #expect(b.cloudSync?.resolveLoss(uploads: true).value == true)
        }
        #expect(await b.cloudSync?.synchronize() == true)
        #expect(b.cloudSaveLoss == nil)
        #expect(await a.cloudSync?.synchronize() == true)
        let stages: Set = ["chapter-1-stage-1", "chapter-1-stage-2"]
        #expect(a.journey.completedStageIDs == stages)
        #expect(b.journey.completedStageIDs == stages)
        #expect(try second.makeReloadedStore().journey.completedStageIDs == stages)
    }

    @Test @MainActor func `device new to a deleted account uploads without asking`() async throws {
        let context = try PersistenceTestContext()
        let transport = CloudSaveTestTransport()
        await transport.loseSave(reported: true)
        let store = try cloudStore(context, transport: transport)
        #expect(await store.cloudSync?.synchronize() == true)
        #expect(store.cloudSaveLoss == nil)
        #expect(await transport.account().head != nil)
    }
}
