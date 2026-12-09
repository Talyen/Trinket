---
type: execution-plan
status: active
created: 2026-11-17
updated: 2026-12-03
expires: 2026-12-28
---

# Trinket boss lyric trailers

Make one portrait trailer per boss. Open in the fight just before that boss’s first lyric. Keep the original theme and the word-by-word lyric display in sync through a complete opening passage. Native Auto Battle keeps the cards moving while the lyrics develop.

The [launch tracker](LaunchMarketing.md) owns distribution and approvals. The earlier combined combat showcase remains with the November 17 release evidence.

## Matchups

| Boss | Hero | Companion | Encounter |
| --- | --- | --- | --- |
| The Blight Treant | Ranger | Wolf | Serpent Hollow |
| The Iron Bear | Rogue | Panther | Iron Vein |
| The Forge Golem | Wizard | Frost Whelp | Cinder Spire |
| The Frostwarden | Alchemist | Phoenix | Rime Vault |
| The Blood Countess | Warlock | Risen Skeleton | Sanguine Court |
| The Seraph | Knight | Library Owl | Aureate Choir |
| The Stone Titan | Druid | Shield Scarab | Resonance Hall |

Record floor 10 of each named Spire. This covers the seven boss identities in the [enemy manifest](../../ContentManifest/enemies.tsv). Campaign, Voyage and deeper floors can reuse those identities at other levels or with other modifiers.

## Direction

1. Start just ahead of the first sung phrase. Frame the battlefield and preserve the lyric display inside the boss pane.
2. Keep one continuous shot per boss at game speed. Let Auto Battle drive the normal card-play animation and pacing.
3. Use that boss’s original theme. Check the first words and later lyric reveals against the timed lyrics for the corresponding track in [MusicManifest](../../MusicManifest/music.tsv).
4. End after a complete phrase while the fight is still readable. Allow the phrasing and combat to determine each runtime.

## Physical capture

The packaged Debug build accepts the Spire and two roster IDs through `-boss-capture`. It opens an in-memory save at the selected floor with an unlocked roster. The Spire coordinator launches the real encounter with its normal combat engine, cards, artwork, and modifiers. The capture argument is scoped to development builds. With `--boss-lyrics`, the fixture enables ordinary Auto Battle and live lyrics in isolated capture preferences. It uses the game’s existing music resume clock to cue each theme a few seconds before its first lyric. The runner verifies the three combatants and records the display and internal audio together. [ScreenCaptureKit audio configuration](https://developer.apple.com/documentation/ScreenCaptureKit/SCStreamConfiguration/capturesAudio)

Use the paired physical iPhone and keep the recorder running through the seven app launches. Cut the launches, approval UI and transitions between encounters from the picture.

~~~sh
python3 "${CODEX_HEAVY_LANE_HELPER:-$HOME/Developer/.coordination/heavy_lane.py}" \
  --owner "$THREAD_ID" --wait 900 --timeout 900 -- \
  ./Scripts/install-device.sh --device 'Ryan’s iPhone 14 Pro' --no-launch

python3 "${CODEX_HEAVY_LANE_HELPER:-$HOME/Developer/.coordination/heavy_lane.py}" \
  --owner "$THREAD_ID" --wait 900 --timeout 600 -- \
  python3 Scripts/capture-launch-trailer.py --device 'Ryan’s iPhone 14 Pro' \
  --boss-lyrics --output-dir "$TAKE"
~~~

Keep the original, `handles.json`, and the route log. The November 17 capture shows the live lyrics and its audio track is silent. Match the first visible words and later reveals to the song’s timed lyrics. Use that alignment as `--music-offset` and pass the matching master as `--soundtrack` to `Scripts/edit-launch-trailer.py`. Use one interval per export, the fixed iPhone viewport and `--videotoolbox`. Review the first displayed words against the export clock and check the last frame for live battle.

## Review and release

- [x] Verify seven independently playable 60 fps clips against their corresponding songs.
- [x] Review the lyric lead-in and final phrase in each clip.
- [ ] Review the clips and promotional music rights before publication.

To review or recut the seven iPhone 14 Pro exports, restore the November 17
source folder using the [press materials instructions](LaunchMarketing.md#press-materials).
Open `boss-lyric-trailers/` inside the restored folder.
Each runs 14–17 seconds in a single shot. The vocals start about 0.65 seconds
in, with a 0.19-second lead on The Blight Treant. The retained take, edit cue
maps and `verification.json` cover the source, 60 fps motion and soundtrack match.

## Channel exports

The November 17 `channel-edits/` folder next to the boss masters contains four review exports.

| Placement | Export and use |
| --- | --- |
| App Store and Apple Ads search results | The Forge Golem, 17 seconds, 886 × 1920 at 30 fps. Use the poster frame at 0.30 seconds and finish on combat. Use this preview on the listing and the planned combat custom product page. |
| Organic social and off-store ads | Forge Golem and Blight Treant, 1080 × 1920 at 60 fps. Each ends with the game title and Apple’s download badge for 1.8 seconds. Use the launch cuts once the U.S. listing is live. Compare store visits from equivalent organic posts before considering spend. |
| Press and creators | 93.1-second portrait reel. Follow the Wizard and Frost Whelp to the Blood Countess in Sanguine Court. The Countess fight runs 26.8 seconds in one physical iPhone shot. Her song carries across the dissolve to the launch card. The distribution cuts include burned-in English captions with gold highlights timed to the narration. Optional captions and a separate SRT are also available. |

### Gameplay feature reel

The owner selected George’s narration for the Wizard and Frost Whelp reel. The declined feature stories and casting auditions remain in the archived `channel-edits/feature-stories/` and `channel-edits/direction-auditions/` folders. The new master plays his speech at 1.25× with pitch preserved. The game animations, boss music and sung lyrics run at their original speed. Time each line to the visible card or building.

| Start | Picture | Spoken line |
| --- | --- | --- |
| 0.2s | Select the Wizard | I'm taking the Wizard to the Sanguine Court. |
| 2.9s | Select the Frost Whelp | Come on, little guy. You're with me. |
| 5.3s | Open Ray of Frost | Ray of Frost. Two hits for one card. |
| 7.9s | Twin Casting staff | Empower Ray of Frost with this staff and you draw a Burn card. |
| 11.7s | Frozen Pocketwatch held still | And this little watch can keep them frozen for another turn. |
| 15.9s | Open the Herb Garden | I keep meaning to get that herb garden going. |
| 20.5s | Open the Wheat Field | A wheat field gives the hero more health. |
| 23.5s | Open the Chicken Coop | The chicken coop does the same for your companion. |
| 26.6s | Forest Campaign | There's the Treant. I'll come back for him. |
| 30.3s | Recruit the Bear | A Recruit event. That bear can join the party. |
| 35.1s | Bear’s Sunder skill | The Bear’s Sunder halves the enemy’s Block before it hits. |
| 39.7s | Knight’s Blessed Aegis ultimate | The Knight’s ultimate, Blessed Aegis, gives her Block, heals an ally, and deals Holy damage. |
| 45.4s | Goblin contract | The goblin pays extra hide. |
| 48.1s | Mud Elemental on the same board | The Mud Elemental drops an amulet. |
| 50.6s | Desert Voyage itinerary | A voyage through the Desert. You can check the route before you embark. |
| 55.0s | Enter Sanguine Court | Sanguine Court. Let's go meet the Countess. |

At 57.8s the Wizard and Frost Whelp meet the Blood Countess. Enter just before the first lyric. At 1:24, as “I have dressed myself for you” resolves, dissolve to the launch card over 0.6s. The same recording continues through the question “Does it beat so fast for me?” Fade the music in the instrumental breath before the chorus. The end card stays visible for 9.1s including the dissolve. The Trinket! logo shows the Ranger and Fox on charcoal. Center “Start playing for free”, “Unlock the full game with one purchase.” and the App Store badge together in the bottom third.

**Recording.** Use `Scripts/capture-launch-trailer.py --device <paired-iPhone-UDID> --press-pickups <route> --output-dir <new-directory>` under the physical-device lane. The `countess` route holds the Pocketwatch still, opens the three farming buildings, visits Sanguine Court, then records the boss with the original party. The `roster` route recruits Bear, inspects a Voyage, then opens the Bear and Knight ability details. Match Voyage copy to the destination actually recorded. For Contracts, the original motion take contains one uninterrupted scroll from Goblin’s bonus Hide to Mud Elemental’s amulet.

The prelaunch press reel uses the same musical ending and centers “Coming to iOS” above “December 21, 2026”, followed by the free start and one-purchase copy. The branded master is `Trinket-Ambush-Launch/Trailers/Trinket-Press-Feature-Reel.mp4` in Release deliverables. The [Pages workflow](../../.github/workflows/pages.yml) switches the website and press kit to the captioned 60 fps download-badge cut once the U.S. listing is live.

The press kit’s 952 × 1920 feature reel runs at 60 fps. Its 17 gameplay shots come from the original variable-rate iPhone recordings. The edit list uses 30 fps frame numbers for timing. The press exporter converts those numbers to timestamps and copies the approved narration, music and subtitle streams from the reviewed master. The feature export sets a continuous AAC packet clock. The November 21 audit removed timestamp gaps at 0:55 and 1:30 in both feature cuts and at 0:11.9 in the short press reel. The corrected clips retain the original encoded picture, audio frames and captions. Review evidence is in `Feature-Reel-Audio-Nov21/`.

**Branded exports.** Run `python3 Scripts/PressKit/brand.py <LaunchMarketing-Nov17> <new-output-directory>` to render both 60 fps web feature reels, their end cards, and all seven boss social cuts. The App Store preview ends on gameplay. To record the real loading screen, use `Scripts/capture-launch-trailer.py --loading-screen --device <iPhone-UDID> --output-dir <fresh-take>` over Wi-Fi.

**New logo renders.** The December 9 render with the new Trinket! logo is in the Release folder `Trinket-New-Logo-Renders-Dec09/`. Its `Trinket-Forge-Golem-Social-Launch.mp4` and `Trinket-Blight-Treant-Social-Launch.mp4` replace the launch-post clips in `LaunchMarketing-Nov17/channel-edits/`, which end on the app icon.

**Review files.** Use the staged 60 fps launch cut for the website. Open `Trinket-Ambush-Launch/Trinket-iPhone-14-Pro-Launch.mp4` in Release deliverables for the Wi-Fi iPhone recording. The November 17 evidence folder retains the original layout, picture windows and English SRT in `channel-edits/countess-launch-card/`. The November 19 extended iPhone take, music alignment and narration are in `channel-edits/countess-ending/`. George retains the 1.25× delivery. On the contract board, end on the Mud Elemental’s amulet reward before the native Back transition begins.

Build 15 is published to the December 21 pre-order. Hold the social cuts
and evergreen web reel until downloads are verified in the intended storefront.
Follow the [launch-day distribution checklist](LaunchMarketing.md#launch-day-and-the-first-month)
for the press page and both ZIPs. [Apple preview specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/app-preview-specifications) · [Apple badge guidelines](https://developer.apple.com/app-store/marketing/guidelines/)
