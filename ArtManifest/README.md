# Art Pipeline

Trinket keeps raw art and app-ready art separate.

## Folders

- `AssetSources/`: tracked raw masters, outside Xcode target membership.
- `ArtManifest/app-icon.tsv`: Icon Composer package selection relative to `AssetSources/`.
- `ArtManifest/curated-assets.tsv`: source-of-truth manifest for selected art.
- Art direction: [Docs/Product/ArtworkStyleGuide.md](../Docs/Product/ArtworkStyleGuide.md).
- `Trinket/Assets.xcassets`: generated app-ready image assets.
- `Packages/TrinketContent/Sources/TrinketContent/Generated/ArtCatalog.generated.swift`: generated Swift lookup table for curated assets.

Launch PNG layers and BattleFeature boss MP4s are authored resources outside this
manifest and its preparation pipeline. Their ownership and update path live in
[authored animation resources](../Docs/AgentContext/content-and-manifests.md#authored-animation-resources).

## Manifest Format

`ArtManifest/curated-assets.tsv` is tab-separated:

```text
kind	id	asset_name	source_path	focal_x	focal_y
```

- `kind`: `combatant`, `ability`, `item`, `slot_background`, `background`, `portrait_background`, `encounter`, `resource`, or `talent`.
- `id`: unique within its `kind`. Combatant, ability, item, and encounter entries use
  the corresponding game model ID, such as `knight` or `fire_elemental`.
  `slot_background` uses an `ItemSlot` case (`weapon`, `armor`, `accessory`, or
  `trinket`); `talent` uses a supported `Keyword` case, such as `burn`, rather than
  a talent node ID. [The pipeline validator](../Scripts/prepare-media.py) owns the
  accepted keyword set. Background, portrait-background, and resource IDs are
  selected by their content consumers.
- `asset_name`: stable asset catalog name used by SwiftUI `Image`.
- `source_path`: path to the raw source file relative to repository `AssetSources/`.
- `focal_x` and `focal_y`: normalized focal point from `0.0` to `1.0`.

For combatants, the subject name must match the game entity name. Descriptive
variant suffixes such as facing direction or resolution are allowed; they select
a distinct master without renaming the entity. Do not map near-synonyms or
temporary stand-ins. Artwork folders describe subjects, not game ownership.

Focal points are intentionally lightweight. They let hero headers bias a 3:4 portrait image toward the face or upper body when the layout crops the image with `scaledToFill`.
Background focal points are also emitted into `BackgroundArtReference` so cinematic landscape headers and thumbnails can share a curated crop anchor. Resource entries use the same six-column row shape for pipeline consistency; their focal point should normally be `0.50, 0.50`.

## Output Format: HEIC + Kind-Aware Variants

The pipeline writes **HEIC** (HEVC-based) images per manifest row. Which variants ship depends on `kind`:

| Kind | Full (`<asset_name>`) | Thumb (`<asset_name>_thumb`) |
|------|-----------------------|------------------------------|
| `combatant` | yes (default `1320`) | yes (`ART_THUMB_DIMENSION`, default `480`) |
| `ability`, `item` | yes (default `960`) | yes (`ART_THUMB_DIMENSION`, default `480`) |
| `talent` | yes (default `960`) | yes (`ART_THUMB_DIMENSION`, default `480`) |
| `encounter` | yes (default `1320`) | yes (`ART_THUMB_DIMENSION`, default `480`) |
| `background` | yes (default `1600`) | yes (`ART_THUMB_DIMENSION`, default `480`) |
| `portrait_background` | yes (default `2752`) | yes (`ART_PORTRAIT_THUMB_DIMENSION`, default `960`) |
| `resource` | yes (default `256`) | no |
| `slot_background` | yes (default `720`) | no |

HEIC is Apple's native image format, ~30–50% smaller than JPEG at the same perceptual quality, with hardware-accelerated decode on iOS. Each output is stripped of EXIF/XMP/ICC metadata.

`CombatantArtReference`, `AbilityArtReference`, `ItemArtReference`, `EncounterArtReference`, and `BackgroundArtReference` expose both `imageName` (full) and `thumbnailImageName`. Callers select the right variant at the call site (see `CombatantArtwork.Variant` in [CombatantArtwork.swift](../Packages/TrinketFeatureSupport/Sources/TrinketFeatureSupport/Shared/Cards/CombatantArtwork.swift)): large surfaces (battle hand, detail heroes, stage/spire encounter art, cinematic backgrounds) use `imageName`; grid and mode cards use `thumbnailImageName`. Resource callers always use the full `imageName`.

[Artwork provenance](provenance.md) records sources and usage rights for the XP resource and the externally supplied campaign regions.

Portrait backgrounds use `ArtCatalog.portraitBackgroundArtByID` with the same node
IDs as landscape backgrounds. They preserve the portrait source resolution for
full-screen building details; landscape references and thumbnails remain available
for overview/category/list surfaces. `ART_PORTRAIT_BACKGROUND_DIMENSION` controls
the full portrait export independently; `ART_PORTRAIT_THUMB_DIMENSION` defaults to
960 for the two-column building gallery. Both kinds participate in prepared-artwork
lookup and memory reporting. Full portraits are prepared and pinned by their owning
category/detail surface, rather than decoded during whole-catalog launch warmup.
Their gallery thumbnails participate in launch-priority preparation. Focal points choose the visible horizontal crop on
taller phones; do not stretch images to the viewport ratio.

## Generate Curated Assets

Entry point and verification routing: [content-and-manifests.md](../Docs/AgentContext/content-and-manifests.md); `prepare-art-assets.sh` is the focused debugging entry point.

The art preparation script verifies source files, converts selected images through
macOS `sips` (HEIC with quality 80), writes the kind-appropriate `.imageset` folders,
strips unused variants, and regenerates the Swift art catalog using the kind defaults
from the table above. Encoding settings participate in the generated digest, so
dimension or quality changes automatically regenerate affected assets without
`FORCE_ASSET_REENCODE`.

Reconvert is **content-and-output-settings-hash based** (not mtime). Digests live in `Packages/TrinketContent/Sources/TrinketContent/Generated/ArtSourceHashes.generated.tsv`. Exporters that preserve stale timestamps (for example Darkroom) still invalidate when pixel bytes change.

### Environment Overrides

| Variable | Default | Description |
|----------|---------|-------------|
| `ART_HEIC_QUALITY` | `80` | Lossy quality 0–100 |
| `ART_MAX_DIMENSION` | kind default | Fallback full-image max dimension when no kind-specific override is set |
| `ART_<KIND>_DIMENSION` | `ART_MAX_DIMENSION`, otherwise table above | Override one full-image category, such as `ART_ABILITY_DIMENSION`; takes precedence over `ART_MAX_DIMENSION` |
| `ART_THUMB_DIMENSION` | `480` | Thumbnail max dimension except portrait backgrounds |
| `ART_PORTRAIT_THUMB_DIMENSION` | `960` | Portrait-background gallery thumbnail max dimension, independent of `ART_THUMB_DIMENSION` |
| `FORCE_ASSET_REENCODE` | `0` | When `1`, re-encode all curated art even when source hashes match |

## Decoded Memory Report

Compressed HEIC file size does not describe runtime bitmap residency. Report the
catalog's estimated RGBA footprint, grouped by art kind and variant, with:

```sh
./Scripts/report-art-memory.sh
```

The default full-catalog ceiling is 1024 MiB. Override it while investigating with
`ART_CATALOG_DECODED_MEMORY_BUDGET_MIB=<MiB>`. Pass `--enforce` to return a failure
when the generated catalog exceeds the configured ceiling. This is a full-catalog
sizing check for manifest-listed images, excluding launch PNGs, boss video buffers,
and other framework/GPU allocations. It does not measure launch decoding or
simultaneous residency. Resident/process diagnostic thresholds and device verification:
[Memory and energy](../Docs/Platform/PerformanceInvestigationPlaybook.md#memory-and-energy).

## Adding Art

1. Add one manifest row with a stable `asset_name`.
2. Pick a starting focal point; for portrait combatant art, `0.50	0.34` is a good first pass.
3. Run the asset pipeline (`./Scripts/generate.sh --assets`; routing in [content-and-manifests.md](../Docs/AgentContext/content-and-manifests.md)), build, and visually inspect the affected screens.
4. Adjust `focal_x`/`focal_y` and regenerate if the crop misses the important subject.
