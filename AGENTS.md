# Trinket agent guide

Portrait-first iOS fantasy turn-based card combat. SwiftUI + SPM under `Packages/`;
Xcode project generated from `project.yml`; [toolchain ladder](Scripts/Reference.md#toolchain-ladder) owns Xcode selection.
[Scripts](Scripts/README.md) owns commands, nested `AGENTS.md` files add local constraints, and [Docs](Docs/README.md) owns policy precedence and documentation editing. Load [knowledge](.agents/knowledge/index.md) only for its concern, and log recurring guidance friction in [.agents/FRICTION_LOG.md](.agents/FRICTION_LOG.md).

## Workspace and workflow

- **Isolate implementation work**: Use one task worktree (`node Scripts/agent-worktree.mjs create --task <slug>`) and `codex/` branch per implementation chat; keep the primary checkout on `main` for locked integration (`integrate`). Never discard, overwrite, or stash unrelated work, or run destructive Git commands against a dirty tree. [Development](Docs/Platform/Development.md#isolated-chat-workflow) owns flags, locking, evidence preservation, and recovery.
- **Brief before editing**: Run `python3 Scripts/agent-brief.py --status --read --paths <files...>` to load scoped contracts and check overlapping dirty diffs.
- **Read live code and fix root causes**: Inspect the owning implementation, callers, and tests before editing rather than inferring behavior from docs or symbol names. Fix broken invariants at the owner instead of adding guards, retries, or parallel state to mask symptoms.
- **Edit authored inputs only**: Never edit generated code/resources, `.DerivedData/`, `.tools/`, or the Xcode project; use `./Scripts/generate.sh` to regenerate. Never kill foreign Xcode/Simulator processes ([Verification](Docs/Platform/Verification.md)).
- **Static-first verification**: Run `./Scripts/handoff.sh --quiet` for the complete task. Task-related [local checks](Docs/Platform/Verification.md#execution-limits), including compilation, package tests, UI suites, performance and release verification, need no separate permission. Prefer the smallest useful scope and use managed host admission. When a check fails, diagnose the root cause and fix all related errors before rerunning rather than retrying blindly or weakening checks. Visual inspection is optional unless requested ([Verification](Docs/Platform/Verification.md#visual-inspection)).
- **Authorization**: Implementation tasks authorize task-scoped commits, verified local integration into `main`, and pushing reviewed, ready changes unless restricted. Pull requests and release publication require explicit authorization ([Release](Docs/Platform/Release.md#local-testflight-deployment)).

## Product guardrails

- **Design judgment**: Before changing or reviewing anything visible, use the `design-judgment` skill. Trinket's guides win where they differ.
- **Clarity through layout**: Avoid taglines, helper text, and secondary labels; fix the layout instead ([Design principles](Docs/Product/DesignPrinciples.md#clarity-through-layout)).
- **No em dashes in public-facing text**: Do not use em dashes in player-facing UI copy, store metadata, release notes, or other public-facing text.
- **Perceptible feedback**: Every supported player action needs prompt, perceptible feedback ([Design principles](Docs/Product/DesignPrinciples.md)); existing visible responses count.
- **First-party SwiftUI**: Follow the [platform policy](Docs/Platform/ApplePlatformReference.md#platform-support). The deployment target is a floor, not an adoption ceiling; avoid legacy compatibility frameworks and UIKit feature chrome.
- **Artwork budgets**: Preserve launch/imminent artwork pins and first-screen prepared artwork; do not replace them with on-demand `Image(name)` or lower [artwork budgets](Docs/Platform/PerformanceInvestigationPlaybook.md) without product approval.
- **Data compatibility**: Preserve or migrate saves, serialized identifiers, manifests, and live schemas unless the consumer window is proven closed or a break is approved.
- **Localization**: Player-facing text changes must complete [localization](Docs/Platform/Localization.md#agent-workflow) in the same task via `python3 Scripts/localization.py run` (every configured language plus an independent AI review; never copy English or fabricate review records).
- **Visual revisions**: Inspect supplied screenshots or annotations directly. Preserve unmarked details on targeted edits. When captures are available, compare the same device size, locale and game state. Call out any timing or interaction claims that still need a live check. The static-first rules above still apply.
- **Test restraint**: Add tests only for consequential gaps in existing protection ([Testing](Docs/Platform/Testing.md#coverage-decision-new-and-changed-behavior)); verification does not require new test code.

## Scope and communication

- **Stay scoped and autonomous**: Work through implementation, verification, and fixes caused by the change without extra approval checkpoints. Adopt adjacent defects only when clearly in scope and reversible. Ask concisely, with a concrete recommendation, only when product intent, live compatibility, dependencies, or broad architecture is genuinely ambiguous or unresolved.
- **Public announcements**: Refer to the owner as the developer of Trinket! and omit their real name. Omit statements about AI helping write the announcement. Check outlet rules and drop announcements for outlets that prohibit AI or require disclosure about AI use in drafting. Provide required AI disclosures for the game and any linked media.
- **Player-facing reporting**: Lead with the outcome, written concisely for someone who knows Trinket as a game. Distinguish verified behavior from inference, report what checks ran alongside any skips or blockers ([completion states](Docs/Platform/Verification.md#completion-states)), and avoid narrating routine tool steps or restating full diffs.
- **Marketing**: Start with `python3 Scripts/marketing.py` for the current handoff and targeted evidence. Use cached reports or [live summaries](Scripts/README.md#marketing-reports) before opening dashboards. In Safari, batch related reads, return matching rows or changes, and crop screenshots to the relevant placement when possible. Keep full visual QA where needed.
- **Safari cleanup**: Close finished task tabs promptly to conserve MacBook memory. Preserve unrelated tabs, unsaved work, and tabs still needed for a user handoff.
- **Independent chats**: Only message another chat for a concrete unresolved dependency or conflict that cannot be answered from the repository. Do not send status broadcasts, acknowledgments, or wake completed chats.
