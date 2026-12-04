# Trinket

Portrait-first **iOS 18+** native fantasy turn-based card combat (deckbuilder). Built with **SwiftUI** and **SwiftData**.

## Player loop

Choose Campaign or Explore from Play; bring a Hero and
Companion into three-card-hand combat; then carry rewards back into Collection
loadouts and Homestead upgrades. Collection owns the party's equipment and
talents, Homestead turns gathered resources into permanent progress, and Options
holds device preferences without gating play or progress behind an account.

## Start here

- To play locally, follow [Setup](#setup) and [First Run](#first-run).
- For agent work, start with the [workspace workflow](AGENTS.md#workspace-and-workflow) and [scoped briefing commands](Docs/AgentContext/README.md#quickstart).
- For game design, see [product decisions](Docs/Product/Decisions.md), [game surfaces](Docs/Product/Overview.md), and [art direction](Docs/Product/ArtworkStyleGuide.md).

## Requirements

- Xcode 27+ with Swift 6.4+ and an installed supported iOS simulator runtime
- Swift 6 language mode; package toolchain minimums live in `Packages/*/Package.swift`
- [Platform support](Docs/Platform/ApplePlatformReference.md#platform-support) distinguishes the iOS deployment target from the build toolchain; [toolchain selection](Scripts/Reference.md#toolchain-ladder) explains local and CI selection
- Pinned XcodeGen, SwiftFormat, SwiftLint, ripgrep, and xcbeautify via `./Scripts/ensure-ci-tools.sh` (versions in [tool-versions.env](Scripts/tool-versions.env))
- Python 3.9+ (repository tooling and content codegen)
- Node.js (isolated worktree/Git safety helpers and script syntax checks)

## Setup

Select your installed Xcode for this shell, then install the pinned tools.

```sh
export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
xcodebuild -version
sudo env DEVELOPER_DIR="$DEVELOPER_DIR" xcodebuild -runFirstLaunch
./Scripts/ensure-ci-tools.sh
```

Enable the repository’s [Git hooks](Docs/Platform/Development.md#local-hooks-and-push-discipline).

```sh
git config core.hooksPath .githooks
```

## First Run

The simulator launcher prepares generated inputs, builds Trinket, and opens the game on the Trinket Run simulator.

```sh
./Scripts/run-simulator.sh
```

For content edits, use `./Scripts/generate.sh`. For art, music, or
SFX edits, include the asset pipelines:

```sh
./Scripts/generate.sh --assets
```

## Docs

Use the [documentation map](Docs/README.md) to find the owner for a topic and the [script index](Scripts/README.md) to find a command.

- Repo map and module DAG: [Architecture.md](Docs/Platform/Architecture.md)
- Verification and testing: [Verification.md](Docs/Platform/Verification.md) and [Testing.md](Docs/Platform/Testing.md)
- Content and media: [content](ContentManifest/README.md), [art](ArtManifest/README.md), [music](MusicManifest/README.md), and [sound](SoundManifest/README.md)
- Design system: [TrinketDesignSystem](Packages/TrinketDesignSystem/README.md)
- Release: [Release.md](Docs/Platform/Release.md)
- Audits: [Audits](Docs/Audits/README.md)
- License: [LICENSE.md](LICENSE.md)
