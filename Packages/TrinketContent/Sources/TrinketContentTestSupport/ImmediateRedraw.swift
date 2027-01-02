import Observation

/// Rereads observed state inside each change notification, as SwiftUI can on iOS 27.
/// `value` stays stale when an owner notifies before storing its final value.
@MainActor
public final class ImmediateRedraw<Value> {
    public private(set) var value: Value
    private let read: @MainActor () -> Value

    public init(_ read: @escaping @MainActor () -> Value) {
        self.read = read
        value = read()
        draw()
    }

    private func draw() {
        withObservationTracking {
            value = read()
        } onChange: { [weak self] in
            MainActor.assumeIsolated { self?.draw() }
        }
    }
}
