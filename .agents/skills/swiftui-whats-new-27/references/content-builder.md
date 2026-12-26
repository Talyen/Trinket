# ContentBuilder Unification
**SDK Version:** 27.0 and later

Many of SwiftUI's result builders (most notably `@ViewBuilder`) have been unified under `@ContentBuilder`. This changes the type-checking model: result builders no longer constrain their block contents to conform to `View`. As a result, you may encounter source incompatibilities in existing code. Here are the issues and how to fix them:

## Ambiguous ShapeStyle Modifiers in `overlay` or `background`
**Issue:**
Code that passes a `ShapeStyle` expression with modifiers like `.opacity()` or `.blendMode()` directly to the deprecated non-builder `overlay` or `background` may produce:

```
error: ambiguous use of 'opacity'
error: ambiguous use of 'blendMode'
```

For example, this code will fail to compile:
```swift
import SwiftUI

struct ContentView: View {
    var body: some View {
        Text("Hello")
            .overlay(Color.blue.opacity(0.70).blendMode(.overlay))
    }
}
```

**Fix:**
Use the trailing-closure variant of `overlay` or `background` instead of passing the expression as a direct argument.

```swift
import SwiftUI

struct ContentView: View {
    var body: some View {
        Text("Hello")
            .overlay { Color.blue.opacity(0.70).blendMode(.overlay) }
    }
}
```

**Reason:**
The direct-argument forms can accept either a `View` or a `ShapeStyle`. The
selected SDK marks the legacy View-accepting overload and ShapeStyle-returning
modifiers such as `blendMode` as disfavored. A `Color` supports both protocols,
so competing modifier and overlay overloads can leave the direct call ambiguous.
The trailing-closure form explicitly selects the builder overload, whose result
must conform to `View`. A View-returning expression belongs to that View path;
it does not select the ShapeStyle overload. Keep the original content, opacity,
and blend mode when making this syntax repair.

## Ambiguous Type References When Another Module Shadows SwiftUI Types
**Issue:**
If your project imports a module that declares a type with the same name as a SwiftUI type (for example, its own `Color` type with a `.red` property), you may see:

```
error: ambiguous use of 'red'
```

This can occur with any duplicated static member (e.g., `.green`, `.blue`, `.clear`), not just `.red`, or a type with the same name as a SwiftUI type. For example, if a framework declared a type called `Text` with overloads that match those found in SwiftUI's `Text`, this would now be ambiguous. The common theme is that these were previously only disambiguated by the `View` constraint on `@ViewBuilder`'s `buildBlock`.

For example, this code will fail to compile if `MyPackage` also declares a `Color` type with a `.clear` member:
```swift
// In MyPackage:
public struct Color {
    public static let clear = Color()
}

// In your app:
import SwiftUI
import MyPackage

struct ContentView: View {
    var body: some View {
        Color.clear
    }
}
```

**Fix:**
Fully qualify the type to disambiguate which module's type you intend to use, or rename the type / members in `MyPackage` to make them distinct from those in SwiftUI.

```swift
import SwiftUI
import MyPackage

struct ContentView: View {
    var body: some View {
        SwiftUI.Color.clear
    }
}
```

**Reason:**
Previously, `@ViewBuilder`'s `View` constraint helped the compiler disambiguate between identically-named types across modules, because it could rule out the non-`View`-conforming candidate. With `@ContentBuilder` removing that constraint, the compiler sees both candidates as equally valid and reports an ambiguity.

## `TupleContent` vs `TupleView` Type Mismatch
**Issue:**
Code that explicitly references `TupleView` as a nested generic type parameter may produce:

```
error: cannot convert value of type 'VStack<TupleContent<Text, Text>>' to expected argument type 'VStack<TupleView<(Text, Text)>>'
```

This appears when `TupleView` is nested inside another container's generic parameter:
```
error: cannot convert value of type 'Label<TupleContent<Text, Text?>, Image?>' to expected argument type 'Label<TupleView<(Text, Optional<Text>)>, Optional<Image>>'
```

For example, this code will fail to compile:
```swift
import SwiftUI

struct CardView<Content: View>: View {
    var content: Content
    var body: some View { content }
    init(@ContentBuilder content: () -> Content) {
        self.content = content()
    }
}

extension CardView where Content == VStack<TupleView<(Text, Text)>> {
    init(title: String, subtitle: String) {
        self = CardView {
            VStack {
                Text(title)
                Text(subtitle)
            }
        }
    }
}
```

**Fix:**
Avoid hard-coding `TupleContent` or `TupleView` in generic type parameters. If you must spell the concrete type, use `TupleContent` instead of `TupleView` to match the new builder return type. If your deployment target is lower than any Apple OS 27.0, you can explicitly construct a `TupleView` inside the builder instead. Prefer using `some View` or other opaque types where possible.

```swift
import SwiftUI

struct CardView<Content: View>: View {
    var content: Content
    var body: some View { content }
    init(@ContentBuilder content: () -> Content) {
        self.content = content()
    }
}

extension CardView where Content == VStack<TupleContent<Text, Text>> {
    init(title: String, subtitle: String) {
        self = CardView {
            VStack {
                Text(title)
                Text(subtitle)
            }
        }
    }
}
```

or if your deployment target is lower than any Apple OS 27.0, you can do the equivalent with `TupleView`:

```swift
import SwiftUI

struct CardView<Content: View>: View {
    var content: Content
    var body: some View { content }
    init(@ContentBuilder content: () -> Content) {
        self.content = content()
    }
}

extension CardView where Content == VStack<TupleView<(Text, Text)>> {
    init(title: String, subtitle: String) {
        self = CardView {
            VStack {
                TupleView((
                    Text(title),
                    Text(subtitle)
                ))
            }
        }
    }
}
```

**Reason:**
The unified `@ContentBuilder` produces `TupleContent` rather than `TupleView` as the concrete return type for multi-expression builder blocks. When `TupleView` appears as a nested generic parameter (e.g., `VStack<TupleView<...>>`), the contextual type cannot propagate deep enough to guide the inner builder, causing a type mismatch. Updating the constraint to use `TupleContent`, or explicitly constructing `TupleView` inside the builder, resolves the issue.

