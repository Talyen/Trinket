# Website-local guide

Static marketing site and press kit; no build step. Player-facing copy follows the
root product guardrails, and `translations.json` carries localized strings.
[Release](../Docs/Platform/Release.md) owns the publishing checks for support and privacy.

Pages run 25-55 KB, and `press/index.html` inlines its stylesheet. Read slices:
`python3 Scripts/agent-read.py Website/<file> --match <selector-or-id>` from the repository root, then `--lines START:END`.

Visual checks are optional ([Verification](../Docs/Platform/Verification.md#visual-inspection)).
For layout questions, measure with page JavaScript (`getBoundingClientRect`,
`scrollWidth > clientWidth`) and read text with page text tools before taking screenshots.
Take screenshots at reduced scale and only to confirm appearance, one per breakpoint.
