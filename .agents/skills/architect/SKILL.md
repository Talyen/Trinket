---
name: architect
description: Choose ownership and the smallest usable contract when adding or changing public Swift types, protocols, or schemas under Packages/*/Sources/. Use for package boundary decisions, not routine private helpers.
---

# Choose the owner before the API

Use the [architecture map](../../../Docs/Platform/Architecture.md) for package
dependency rules and hub containment, and the owning package guide for its
extension points.

When adding or changing a public surface:

- Check package `Package.swift` dependencies and `Scripts/check-module-boundaries.sh`
  before designing a new cross-package API so you don't violate layer direction.
- Check whether an existing type or operation already covers the behavior, and
  prefer simplifying or deleting an existing surface over adding a parallel one.
  Avoid piling new domain logic onto hub types (`AppState`, `BattleState`) when
  a dedicated domain owner or registry fits.
- Keep visibility as narrow as the consumer needs—a new type doesn't need to be
  `public` by default, and a single implementation rarely needs a protocol.
- Look at the call site as well as the declaration so the consumer gets what it
  needs without forwarding wrappers or access to unrelated state. When changing
  a public signature, inspect all callers (including tests and shared fixtures)
  and migrate them in the same change instead of leaving compatibility shims or
  forwarding overloads behind.
- For serialized schemas, check all readers and writers and follow the root
  guide's preservation and migration rules.
- If considering a package split, check
  [deferred seams](../../../Docs/Platform/Architecture.md#deferred-architecture-seams)
  first.
