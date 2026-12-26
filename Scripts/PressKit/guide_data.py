"""Read shipped game content and reviewed String Catalogs for the static guide."""

import csv
import json
import os
import re
import sys
from pathlib import Path

from PIL import Image
from pillow_heif import register_heif_opener

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Scripts"))
from internal.localization_sources import content_sources, numeric_source

SHIPPED = Path(os.getenv("TRINKET_GUIDE_SOURCE", ROOT)).resolve()
CONTENT = SHIPPED / "Packages/TrinketContent/Sources/TrinketContent"
CONFIG = json.loads((ROOT / "Localization/config.json").read_text())
LANGS = {
    "en": "English",
    "de": "Deutsch",
    "es": "Español",
    "fr": "Français",
    "ja": "日本語",
    "ko": "한국어",
    "pt-BR": "Português (Brasil)",
    "zh-Hant": "繁體中文",
}
SOURCES = content_sources(SHIPPED)


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


TABLE = {p.stem: rows(p) for p in (SHIPPED / "ContentManifest").glob("*.tsv")}
CARDS = rows(CONTENT / "Generated/AbilityInventory.generated.tsv")
SYMBOLS = {}
for path in (CONTENT / "Abilities").glob("AbilityCatalog+*.swift"):
    SYMBOLS.update(re.findall(r'static let (\w+) = Ability\(\s*id: "([^"]+)"', path.read_text()))
if set(SYMBOLS.values()) != {r["id"] for r in CARDS}:
    raise ValueError("Refresh the ability inventory before publishing")


def uniques():
    keys = {v["text"]: k for k, v in SOURCES.items() if "/UniqueCatalog" in v["context"]}
    for path in sorted((CONTENT / "Equipment").glob("UniqueCatalog*.swift")):
        for entry in re.split(r'\bunique\(\s*(?=id: ")', path.read_text())[1:]:
            fields = {
                k: json.loads(s)
                for k, s in re.findall(r'\b(id|name|base|description): ("(?:[^"\\]|\\.)*")', entry.split(") {")[0])
            }
            yield fields["id"], keys[fields["name"]], keys[fields["description"]], fields["base"]


UNIQUE = list(uniques())
LABELS = (
    "heroes companions abilities enemies uniques talents traits campaign homestead basic skill "
    "ultimate health mana weapon armor accessory trinket shop battle recruit mystery support "
    "privacy astral spires labyrinth voyage contracts wood iron gems gold food hide herbs stone"
).split()
CATALOG = {}
for filename in CONFIG["catalogs"]:
    directory = ROOT if filename.startswith("Localization/Web/") else SHIPPED
    for key, entry in json.loads((directory / filename).read_text())["strings"].items():
        values = entry["localizations"]
        word = values["en"].get("stringUnit", {}).get("value", "").lower()
        if word in LABELS:
            CATALOG[word] = values
        if filename == CONFIG["contentCatalog"] or key.startswith(("guide.", "keyword.name.", "keyword.rules.")):
            CATALOG[key] = values


def localized(key, lang):
    entry = CATALOG[key][lang]
    numbers = re.findall(r"\d+", numeric_source(SOURCES[key]["text"])) if key in SOURCES else []
    if "variations" in entry:
        forms = entry["variations"]["plural"]
        one = int(numbers[0]) == 1 or (int(numbers[0]) == 0 and lang in ("fr", "pt-BR"))
        entry = forms.get("one", forms["other"]) if one else forms["other"]
    text = re.sub("<[^>]+>", "", entry["stringUnit"]["value"])
    text = re.sub(r"%(\d+)\$lld", lambda m: numbers[int(m[1]) - 1], text)
    if "$" in text:
        raise ValueError(f"Unresolved format {lang} {key}: {text}")
    return text.replace("%%", "%")


def effects(lang):
    result = {}
    for start in range(0, len(CARDS), 10):
        group = CARDS[start : start + 10]
        key = f"guide.effects{start//10}"
        original = [r["summary"].replace("\\n", " • ") for r in group]
        if localized(key, "en").splitlines() != original:
            raise ValueError(f"Update and review {key} against the current card summaries")
        translated = localized(key, lang).splitlines()
        if len(translated) != len(group):
            raise ValueError(f"{lang} {key}: expected one effect per ability")
        for card, effect in zip(group, translated):
            result[card["id"]] = effect
    return result


def artwork(folder):
    register_heif_opener()
    folder.mkdir(exist_ok=True, parents=True)
    images = {}
    for row in rows(SHIPPED / "ArtManifest/curated-assets.tsv"):
        kind, identity, name = row["# kind"], row["id"], row["asset_name"]
        if kind not in ("combatant", "ability", "item", "encounter", "talent", "resource"):
            continue
        source = SHIPPED / f"Trinket/Assets.xcassets/{name}.imageset/{name}.heic"
        target = folder / (name + ".webp")
        if not target.exists() or source.stat().st_mtime > target.stat().st_mtime:
            with Image.open(source) as im:
                im.thumbnail((480, 640) if kind == "combatant" else (288, 384))
                im.save(target, quality=85)
        with Image.open(target) as im:
            images[kind, identity] = (target.name, im.width, im.height)
    return images


def mystery_events():
    labels = {v["text"]: k for k, v in SOURCES.items() if "MysteryEventPool" in v["context"]}
    source = (CONTENT / "Encounters/Mystery/MysteryEventPool+Events.swift").read_text()
    for event in source.split("makeEvent(")[1:]:
        identity, title = re.search(r'id: "([^"]+)", title: "([^"]+)"', event).groups()
        choices = re.findall(r'lootChoice\(\s*"[^"]+", "([^"]+)", base: "([^"]+)"', event)
        if len(choices) != 2:
            raise ValueError(f"Check the reward options for {identity}")
        override = re.search(r'artID: "([^"]+)"', event)
        yield override[1] if override else "mystery-" + identity, labels[title], [
            (labels[n], item) for n, item in choices
        ]
    yield "destination-corruption-altar", labels["Corruption Altar"], [
        (labels[n], None) for n in ("Corrupt an Item", "Leave")
    ]


def spires():
    source = (CONTENT / "Encounters/SpireCatalog.swift").read_text()
    pools = dict(re.findall(r"^        \.(\w+): (\[.*?\]),", source, re.M))
    for key, element in re.findall(r'spire\(\.(\w+), "[^"]+", "[^"]+", \.(\w+)\)', source):
        yield key.lower(), element, json.loads(pools[element])


def voyage_regions():
    source = (CONTENT / "Encounters/Voyage.swift").read_text().split("public enum VoyageCatalog {")[1]
    pools = re.findall(r'case "(chapter-\d+)": (\[".*?\])', source)
    bosses = dict(re.findall(r'case "(chapter-\d+)": "(\w+)"', source))
    if not pools or set(k for k, _ in pools) != bosses.keys():
        raise ValueError("Verify Voyage bosses and regional enemies")
    for key, group in pools:
        yield key, [*json.loads(group), bosses[key]]
