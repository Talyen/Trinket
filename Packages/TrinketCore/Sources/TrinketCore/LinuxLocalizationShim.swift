#if !canImport(Darwin)
import Foundation

/// Minimal Linux compatibility shim so pure-Swift logic packages (`TrinketCore`,
/// `TrinketContent`, `BattleEngine`) can compile and run `swift test` on Ubuntu
/// runners without Apple's `LocalizedStringResource` / `.xcstrings` runtime.
public struct LocalizedStringResource: Sendable, Hashable, ExpressibleByStringLiteral, ExpressibleByStringInterpolation {
    public enum BundleDescription: Sendable, Hashable {
        case main
        case atURL(URL)
    }

    public struct StringInterpolation: StringInterpolationProtocol {
        var output = ""

        public init(literalCapacity: Int, interpolationCount _: Int) {
            output.reserveCapacity(literalCapacity)
        }

        public mutating func appendLiteral(_ literal: String) {
            output += literal
        }

        public mutating func appendInterpolation(_ value: Int) {
            output += value.formatted(.number.locale(Locale(identifier: "en")))
        }

        public mutating func appendInterpolation(_ value: String) {
            output += value
        }

        public mutating func appendInterpolation(_ value: LocalizedStringResource) {
            output += value.defaultValue
        }

        public mutating func appendInterpolation(_ value: some Any) {
            output += String(describing: value)
        }
    }

    public let key: String
    public let defaultValue: String
    public var locale: Locale = .current

    public init(stringLiteral value: String) {
        key = value
        defaultValue = value
    }

    public init(stringInterpolation: StringInterpolation) {
        key = stringInterpolation.output
        defaultValue = stringInterpolation.output
    }

    public init(
        _ key: String,
        defaultValue: String.LocalizationValue,
        table _: String? = nil,
        bundle _: BundleDescription = .main,
    ) {
        self.key = key
        self.defaultValue = defaultValue.rendered
    }

    public init(_ keyAndValue: String.LocalizationValue) {
        key = keyAndValue.rendered
        defaultValue = keyAndValue.rendered
    }
}

public extension String {
    struct LocalizationValue: Sendable, Hashable, ExpressibleByStringLiteral, ExpressibleByStringInterpolation {
        public struct StringInterpolation: StringInterpolationProtocol {
            var output = ""

            public init(literalCapacity: Int, interpolationCount _: Int) {
                output.reserveCapacity(literalCapacity)
            }

            public mutating func appendLiteral(_ literal: String) {
                output += literal
            }

            public mutating func appendInterpolation(_ value: Int) {
                output += value.formatted(.number.locale(Locale(identifier: "en")))
            }

            public mutating func appendInterpolation(_ value: String) {
                output += value
            }

            public mutating func appendInterpolation(_ value: LocalizedStringResource) {
                output += value.defaultValue
            }

            public mutating func appendInterpolation(_ value: some Any) {
                output += String(describing: value)
            }
        }

        let rendered: String

        public init(stringLiteral value: String) {
            rendered = value
        }

        public init(stringInterpolation: StringInterpolation) {
            rendered = stringInterpolation.output
        }
    }

    init(localized resource: LocalizedStringResource) {
        self = resource.defaultValue
    }
}
#endif
