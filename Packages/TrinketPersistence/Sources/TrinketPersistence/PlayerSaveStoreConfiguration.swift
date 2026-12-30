import Foundation
import os
import SwiftData

enum PlayerSaveStoreConfiguration {
    struct ResolvedStore {
        let config: ModelConfiguration
        let finalURL: URL
    }

    static func resolveStoreURL(storeName: String?, storeURL: URL?) -> URL {
        if let storeURL {
            return storeURL
        }
        if let storeName {
            return URL.applicationSupportDirectory.appending(path: "\(storeName).store")
        }
        return URL.applicationSupportDirectory.appending(path: "default.store")
    }

    static func cleanStoreFiles(at url: URL, includingRecovery: Bool = true) throws {
        if includingRecovery {
            let pending = PendingSaveRecovery.url(for: url)
            if FileManager.default.fileExists(atPath: pending.path) {
                try FileManager.default.removeItem(at: pending)
            }
            let previous = PendingSaveRecovery.url(for: url, kind: .previous)
            if FileManager.default.fileExists(atPath: previous.path) {
                try FileManager.default.removeItem(at: previous)
            }
            for archive in try PendingSaveRecovery.corruptSampleURLs(forPendingURL: pending) {
                try FileManager.default.removeItem(at: archive)
            }
        }
        let logger = Logger(
            subsystem: PlayerSaveDefaults.loggingSubsystem,
            category: "StoreCleanup",
        )
        ModelContainerBootstrap.deleteStoreFiles(at: url, logger: logger, logLabel: "player save")
    }

    static func resolveStore(
        schema: Schema,
        storeName: String?,
        storeURL: URL?,
        inMemoryOnly: Bool,
    ) -> ResolvedStore {
        let finalURL = resolveStoreURL(storeName: storeName, storeURL: storeURL)
        if inMemoryOnly {
            return ResolvedStore(
                config: ModelConfiguration(schema: schema, isStoredInMemoryOnly: true, cloudKitDatabase: .none),
                finalURL: finalURL,
            )
        }
        return ResolvedStore(
            config: ModelConfiguration(schema: schema, url: finalURL, cloudKitDatabase: .none),
            finalURL: finalURL,
        )
    }

    static func fetchRoot(
        in context: ModelContext,
        isCloudSyncEnabled: Bool,
        logger: Logger,
    ) throws -> PlayerSaveRoot? {
        let descriptor = FetchDescriptor<PlayerSaveRoot>(
            predicate: #Predicate { $0.id == "primary" },
            sortBy: [
                SortDescriptor(\.modifiedAt, order: .reverse),
                SortDescriptor(\.sessionGeneration, order: .reverse),
            ],
        )
        let primaries: [PlayerSaveRoot]
        do {
            primaries = try context.fetch(descriptor)
        } catch {
            logger.error(
                "Failed to fetch player save root: \(error.localizedDescription, privacy: .public)",
            )
            throw PlayerSavePersistenceError.storeUnavailable(
                "Couldn't read saved progress from this device.",
            )
        }
        guard let keeper = primaries.first else {
            return nil
        }
        guard primaries.count > 1 else { return keeper }
        let extras = primaries.filter { $0 !== keeper }
        guard !extras.isEmpty else { return keeper }
        guard !isCloudSyncEnabled else {
            throw PlayerSavePersistenceError.storeUnavailable(
                "Multiple iCloud saves need reconciliation. Saved progress has been preserved.",
            )
        }
        logger.notice(
            "Dropped \(extras.count, privacy: .public) duplicate player save roots; kept the newest primary.",
        )
        for extra in extras {
            context.delete(extra)
        }
        do {
            try context.save()
        } catch {
            logger.error(
                "Failed to drop duplicate player save roots: \(error.localizedDescription, privacy: .public)",
            )
            // Intentional: proceed with the keeper. The pending deletions are
            // retried by the next save or open; failing the open would strand
            // readable progress behind a best-effort cleanup. Rolling back
            // restored relationship rows can crash SwiftData.
        }
        return keeper
    }

    static func clearSaveRoot(in context: ModelContext, logger: Logger) throws {
        do {
            try context.delete(model: PlayerSaveRoot.self)
            try context.delete(model: CloudOutboxRecord.self)
            try context.save()
        } catch {
            logger.error(
                "Failed to clear player save during reset: \(error.localizedDescription, privacy: .public)",
            )
            throw PlayerSavePersistenceError.mapped(error)
        }
    }
}
