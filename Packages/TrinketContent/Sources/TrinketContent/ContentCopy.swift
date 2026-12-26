import Foundation
import TrinketCore

#if os(Linux)
/// The generated catalog accessors only import Foundation, which lacks this type on Linux.
public typealias LocalizedStringResource = TrinketCore.LocalizedStringResource
#endif

public enum ContentCopy {
    typealias Match = (resource: LocalizedStringResource, quantities: [Int])

    public static func resource(_ english: String) -> LocalizedStringResource {
        match(english)?.resource ?? CoreCopy.resource(english)
    }

    public static func localized(_ english: String, locale: Locale = .current) -> String {
        description(english, locale: locale).text
    }

    public static func description(_ english: String, locale: Locale = .current) -> LocalizedGameText {
        guard let match = match(english) else { return CoreCopy.description(english, locale: locale) }
        let values = Dictionary(uniqueKeysWithValues: match.quantities.enumerated().map { ("quantity_\($0.offset + 1)", $0.element) })
        return LocalizedGameText(match.resource, locale: locale, values: values)
    }

    public static func narrative(_ english: String, first: String, second: String, locale: Locale) -> String {
        guard let resource = narrativeResource(english, first: first, second: second) else {
            return localized(english, locale: locale)
        }
        return LocalizedGameText(resource, locale: locale).text
    }

    private static func match(_ english: String) -> Match? {
        if let exact = exactMatch(english) {
            return exact
        }
        guard english.contains(where: \.isNumber), english.contains(" "),
              english.contains(where: { $0.isASCII && $0.isLetter }) else { return nil }
        let source = english as NSString
        let fullRange = NSRange(location: 0, length: source.length)
        for template in numericTemplates(for: english) where english.hasPrefix(template.prefix) {
            guard let match = template.regex?.firstMatch(in: english, range: fullRange) else { continue }
            let captures = 1 ..< match.numberOfRanges
            let numbers = captures.compactMap { Int(source.substring(with: match.range(at: $0))) }
            guard numbers.count == captures.count else { continue }
            return (template.make(numbers), numbers)
        }
        return nil
    }

    struct NumericTemplate: Sendable {
        let prefix: String
        let regex: NSRegularExpression?
        let make: @Sendable ([Int]) -> LocalizedStringResource

        init(prefix: String, pattern: String, make: @escaping @Sendable ([Int]) -> LocalizedStringResource) {
            self.prefix = prefix
            regex = try? NSRegularExpression(pattern: pattern)
            self.make = make
        }
    }
}
