# Website-local guide

Static marketing site and press kit. Pages stages the release copy and downloads,
then runs `Scripts/PressKit/guide.py` on the staged folder, never on this checkout.
Use the pinned Pages game revision for content and art. Advance it after a release.
Web guide text lives in `Localization/Web/Guide.xcstrings`, localized landing copy
in the store catalog, and support and privacy strings in `translations.json`.
Use the root localization workflow for new guide text. When abilities change,
refresh the matching effects block from the inventory, keeping one card per line.
[Release](../Docs/Platform/Release.md) owns the publishing checks for support and privacy.

The landing and press pages are large, and `press/index.html` combines an inline stylesheet
with `landing.css` and `music.css`. Read slices:
`python3 Scripts/agent-read.py Website/<file> --match <selector-or-id>` from the repository root, then `--lines START:END`.

Visual checks are optional ([Verification](../Docs/Platform/Verification.md#visual-inspection)).
For layout questions, measure with page JavaScript (`getBoundingClientRect`,
`scrollWidth > clientWidth`) and read text with page text tools before taking screenshots.
Take screenshots at reduced scale and only to confirm appearance, one per breakpoint.
