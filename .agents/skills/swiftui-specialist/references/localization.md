# Trinket localization ownership

Read [Localization](../../../../Docs/Platform/Localization.md#agent-workflow)
for authored inputs, generated accessors, translation and independent review.
Trinket manually owns its source catalogs; compiler extraction is a read-only
coverage check. Edit canonical English catalogs or content, then run the repository
workflow. Do not rely on a build to author keys or edit generated `L10n` and
`ContentCopy` Swift. Preserve serialized identifiers and existing catalog keys.

Use existing typed resources and the owning presentation APIs at Trinket call
sites. The framework examples below explain lookup and formatting; they do not
replace that pipeline or require converting already-localized `String` values.
Resolve nested content names and sentence resources in the same rendering locale
under the owner's resource-argument rules.

# Bundle for Swift Packages and Frameworks

A lookup must target the bundle that actually owns its catalog. Preserve bundle
context carried by generated accessors and `LocalizedStringResource`. For a raw
lookup into package-owned resources, pass the package's resource bundle explicitly;
omitting it normally searches the main bundle. A package deliberately consuming
app-owned strings is a different case, so package location alone does not establish
a lookup bug.

Use the repository's existing bundle access pattern. Before adopting `#bundle`,
check the selected toolchain's support; do not replace working `Bundle.module`
accessors solely because a framework example uses a newer spelling.

# Call-site rules

- Prefer generated `L10n` / `ContentCopy` accessors and `LocalizedStringResource` over raw literals or `NSLocalizedString`.
- Use `Text(verbatim:)` only for deliberately non-localized debug literals (a `String` variable already calls the verbatim `StringProtocol` overload).
- Use `LocalizedStringResource` when a non-view type carries statically authored translatable copy for later display (retains table, bundle, and deferred locale resolution). Keep user-provided or deliberately verbatim text as `String`.
- Translator comments belong in the String Catalog (`Comment` field), not ad hoc call-site `comment:` arguments.

# String Interpolation vs Concatenation

String interpolation preserves `LocalizedStringKey` and produces a format string in the catalog (e.g., `"Welcome, %@"`). Concatenation with `+` produces a `String` — the result is not localized.

```swift
// AVOID: + produces String, not LocalizedStringKey. Not localized.
Text("Error: " + statusMessage)
```

```swift
// PREFER: Interpolation preserves LocalizedStringKey.
Text("Error: \(statusMessage)")
```

Never glue separately localized fragments to form a sentence — word order varies across languages.

```swift
// AVOID: Sentence assembly breaks in languages with different word order.
Text(String(localized: "Created by")) + Text(" ") + Text(authorName)
```

```swift
// PREFER: A single string lets translators rearrange the structure.
Text("Created by \(authorName)")
```

# Casing

Bake the desired case into the string itself rather than transforming case at runtime via `.textCase(_:)`, `.localizedUppercase`, or `.localizedCapitalized`. A runtime transform forces the same casing decision across all translations, leaving translators no way to adjust per language.

```swift
// AVOID: forces the same casing on every translation.
Text("Section Header").textCase(.uppercase)

// PREFER: provide the desired case in the string itself.
Text("SECTION HEADER")
```

This applies to localized strings. Strings the user typed in should display as-is; you don't know what casing they intended. If a transform is unavoidable, prefer `.localizedUppercase` / `.localizedCapitalized`, which honor the user's locale (Turkish dotted/dotless I, German ß, etc.).

# Formatting Dates, Numbers, and Currencies

Use `Text`'s `format` parameter or `.formatted()` instead of `DateFormatter` or `NumberFormatter` with hardcoded format strings. Format styles adapt to the user's locale; hardcoded format strings do not. These overloads localize through the format style — they're not a bypass of localization, and the value itself doesn't produce a catalog entry. When the value is interpolated into a localized literal (e.g., `"Total: \(price, format: ...)"`), the surrounding literal still accepts a `comment:` as usual.

```swift
// AVOID: Hardcoded format does not adapt to locale.
let formatter = DateFormatter()
formatter.dateFormat = "MM/dd/yyyy"
Text(formatter.string(from: workout.date))
```

```swift
// PREFER: Format styles adapt to the user's locale automatically.
Text(workout.date, format: .dateTime.month().day().year())
```

Date field components (`.month()`, `.day()`, `.year()`) enable which fields appear; the locale determines output order — the chain order doesn't lock layout.

```swift
// AVOID: Hardcoded currency formatting.
Text("$\(product.price, specifier: "%.2f")")
```

```swift
// PREFER
Text(product.price, format: .currency(code: store.currencyCode))
```

For lists of strings, `Array.formatted()` inserts locale-correct separators and conjunctions instead of a hardcoded `joined(separator: ", ")`.

```swift
// AVOID
Text("Order: \(items.joined(separator: ", "))")
```

```swift
// PREFER
Text("Order: \(items.formatted())")
```

When `DateFormatter` is genuinely unavoidable, use `setLocalizedDateFormatFromTemplate(_:)` rather than assigning `dateFormat` directly — the template reorders fields per locale.

# Layout for Localization

Use semantic `.leading` and `.trailing` alignment for reading-direction layout.
Preserve deliberately spatial game relationships rather than mirroring them blindly.

```swift
// PREFER: .leading flips to the trailing edge in RTL locales.
Text(recipe.title)
    .frame(maxWidth: .infinity, alignment: .leading)
```

Do not hardcode frame widths or heights for text — translations vary in length and scripts vary in height. Use `ViewThatFits` when a layout might not fit longer translations.

```swift
// PREFER: ViewThatFits picks the first layout that fits.
ViewThatFits {
    HStack { actionButtons }
    VStack { actionButtons }
}
```

Use Trinket's existing [typography roles](../../apple-design/typography.md).
Check translated text for clipping and fit before changing shared metrics; do not
replace the design system with ad hoc `.font(.body)` styling as a localization fix.

# Reading the Current Locale

Use `@Environment(\.locale)` instead of `Locale.current` for locale-dependent logic in views — the environment respects preview overrides and per-view injection; `Locale.current` does not.
Avoid `String(format:)` for user-facing numbers (it always renders ASCII 0–9 regardless of locale).
