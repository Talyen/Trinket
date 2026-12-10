import CloudKit
import Testing
@testable import TrinketPersistence

/// Isolated coverage for the transport's error mapping: conflicts retry the
/// same request ID while anything else surfaces. No live CloudKit I/O.
struct CloudTransportErrorMappingTests {
    @Test func `server record changed is a conflict`() {
        #expect(CloudKitSaveTransport.isConflict(CKError(.serverRecordChanged)))
    }

    @Test func `already-mapped conflict stays a conflict`() {
        #expect(CloudKitSaveTransport.isConflict(CloudSaveError.conflict))
    }

    @Test func `unrelated failures are not conflicts`() {
        #expect(!CloudKitSaveTransport.isConflict(CloudSaveError.unavailable))
        #expect(!CloudKitSaveTransport.isConflict(CloudSaveError.accountChanged))
        #expect(!CloudKitSaveTransport.isConflict(CKError(.networkFailure)))
        #expect(!CloudKitSaveTransport.isConflict(CKError(.unknownItem)))
    }

    @Test(arguments: [(CKError.Code.serverRecordChanged, true), (.networkFailure, false)])
    func `partial failure maps by its nested error`(inner: CKError.Code, isConflict: Bool) {
        let recordID = CKRecord.ID(recordName: "head")
        let outer = CKError(.partialFailure, userInfo: [CKPartialErrorsByItemIDKey: [recordID: CKError(inner)]])
        #expect(CloudKitSaveTransport.isConflict(outer) == isConflict)
    }
}
