"""Publish localized landing pages and a linked, searchable game reference in the Pages staging directory."""

import argparse
import json
from html import escape as esc
from pathlib import Path

from guide_data import (
    CARDS,
    CATALOG,
    CONFIG,
    mystery_events,
    spires,
    voyage_regions,
    LANGS,
    ROOT,
    SOURCES,
    SYMBOLS,
    TABLE,
    UNIQUE,
    artwork,
    effects,
    localized,
)

SITE = "https://trinketrpg.com"
STORE = "https://apps.apple.com/app/trinket/id6811284921?pt=129447770&ct=trinket-guide&mt=8"
SECTIONS = {
    "heroes": "heroes",
    "companions": "companions",
    "abilities": "abilities",
    "enemies": "enemies",
    "campaign": "campaign",
    "equipment": "guide.gear",
    "uniques": "uniques",
    "affixes": "guide.affixes",
    "homestead": "homestead",
    "modes": "guide.modes",
}
ROSTER = {r["id"]: r for r in TABLE["combatants"]}
BASES = {r["id"]: r for r in TABLE["item_bases"]}
TIERS = ("basic", "skill", "ultimate")


def url(lang, suffix):
    return ("/" if lang == "en" else "/" + lang.lower() + "/") + suffix


def alternates(suffix):
    return "\n".join(
        f'<link rel="alternate" hreflang="{tag}" href="{SITE}{url(lang, suffix)}">'
        for tag, lang in [*((l, l) for l in LANGS), ("x-default", "en")]
    )


def languages(suffix, current):
    return (
        '<nav class="languages">'
        + "".join(
            f'<a href="{url(lang, suffix)}" lang="{lang}" hreflang="{lang}"'
            + (' aria-current="page"' if lang == current else "")
            + f">{label}</a>"
            for lang, label in LANGS.items()
        )
        + "</nav>"
    )


def schema(lang, meta):
    data = {
        "@context": "https://schema.org",
        "@type": ["VideoGame", "MobileApplication"],
        "name": "Trinket!",
        "url": SITE + url(lang, ""),
        "inLanguage": lang,
        "description": meta["promotionalText"],
        "operatingSystem": ["iOS", "iPadOS"],
        "image": SITE + "/press-share.jpg",
        "installUrl": STORE.split("?")[0],
        "applicationCategory": "GameApplication",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
    }
    return (
        '<script type="application/ld+json">'
        + json.dumps(data, ensure_ascii=False).replace("<", "&lt;")
        + "</script>"
    )


def grid(items, css=""):
    return f'<div class="grid {css}">' + "".join(items) + "</div>"


class Guide:
    def __init__(self, folder, lang, images):
        self.folder, self.lang, self.images = folder, lang, images
        self.home = url(lang, "")
        self.base = self.home + "guide/"
        self.index, self.paths = [], []
        self.effects = effects(lang)
        codes = CONFIG["storeLocales"][lang]
        code = codes if isinstance(codes, str) else codes[0]
        self.meta = json.loads((ROOT / f"Localization/Generated/AppStore/{code}.json").read_text())

    def t(self, key):
        return esc(localized(key, self.lang), quote=False)

    def field(self, group, ident, field="name"):
        return self.t(f'{group}.{ident.lower().replace("-", "_")}.{field}')

    def image(self, kind, ident, eager=False):
        name, w, h = self.images[kind, ident]
        loading = "eager" if eager else "lazy"
        return f'<img src="/guide/art/{name}" alt="" loading="{loading}" width="{w}" height="{h}">'

    def add(self, name, target, extra=""):
        self.index.append([name, self.base + target, extra])

    def page(self, slug, title, body, desc="", parent=None):
        landing = slug is None
        suffix = "" if landing else "guide/" + (slug + "/" if slug else "")
        path = url(self.lang, suffix)
        self.paths.append(path)
        t = self.t
        subtitle = esc(self.meta["subtitle"])
        heading = f"Trinket! · {subtitle}" if landing else f"{title} · Trinket!"
        if parent:
            heading = f"{title} · {t(parent)} · Trinket!"
        desc = desc or esc(self.meta["promotionalText"])
        dest = self.folder / path.strip("/")
        dest.mkdir(exist_ok=True, parents=True)
        if landing and self.lang == "en":
            source = (self.folder / "index.html").read_text()
            if "<!-- localized navigation -->" not in source:
                raise ValueError("Expected original landing page in staging directory")
            source = source.replace("<!-- localized navigation -->", languages("", "en"))
            source = source.replace("</head>", alternates("") + schema("en", self.meta) + "</head>")
            (dest / "index.html").write_text(source)
            return
        crumb = f'<a href="{self.base}">{t("guide.guide")}</a>' if slug or landing else ""
        if parent:
            crumb += f'<a href="{self.base}{parent}/">{t(parent)}</a>'
        search = (
            ""
            if landing
            else f"""<div class="finder" hidden>
          <input type="search" placeholder="{t('guide.search')}" aria-label="{t('guide.search')}" autocomplete="off">
          <div id="matches" data-empty="{t('guide.none')}" aria-live="polite"></div></div>"""
        )
        document = f"""<!doctype html>
<html lang="{self.lang}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{heading}</title><meta name="description" content="{desc.replace('"', '&quot;')}">
<link rel="canonical" href="{SITE}{path}">
{alternates(suffix)}
<meta name="apple-itunes-app" content="app-id=6811284921">
<meta property="og:title" content="{heading}"><meta property="og:type" content="website">
<meta property="og:url" content="{SITE}{path}"><meta property="og:image" content="{SITE}/press-share.jpg">
<link rel="icon" href="/press/previews/trinket-icon.jpg"><link rel="stylesheet" href="/guide.css">
{schema(self.lang, self.meta) if landing else f'<script src="/guide.js" data-index="{self.base}search.json" defer></script>'}
</head><body><header><nav><a class="brand" href="{self.home}"><img src="/press/previews/trinket-icon.jpg" width="36" height="36" alt="">Trinket!</a>{crumb}</nav>{search}</header>
<main>{body}</main><footer><a class="cta" href="{esc(STORE)}">{t('guide.download')}</a>
{languages(suffix, self.lang)}
<nav><a href="/support.html?lang={self.lang}">{t('support')}</a><a href="/privacy.html?lang={self.lang}">{t('privacy')}</a></nav>
<p>{t('guide.art')}</p></footer></body></html>"""
        (dest / "index.html").write_text(document)

    def section(self, slug, content, description):
        title = self.t(SECTIONS[slug])
        self.add(title, slug + "/")
        if slug in ("equipment", "affixes", "abilities"):
            keys = TIERS if slug == "abilities" else ("weapon", "armor", "accessory", "trinket")
            content = "<nav>" + "".join(f'<a href="#{k}">{self.t(k)}</a>' for k in keys) + "</nav>" + content
        self.page(slug, title, f"<h1>{title}</h1>" + content, description)

    def intro(self):
        t = self.t
        meta = self.meta
        lead = f'<p class="intro">{esc(meta["description"].split(chr(10))[0])}</p>'
        paragraphs = meta["description"].split("\n\n")
        story = "".join(f"<h2>{esc(p)}</h2>" if len(p) < 42 else f"<p>{esc(p)}</p>" for p in paragraphs[1:])
        hero = f"""<div class="hero">{self.image("combatant", "fox", True)}
          <div><h1>Trinket!</h1><h2>{esc(meta['subtitle'])}</h2>{lead}
          <a class="cta" href="{esc(STORE)}">{t('guide.download')}</a></div></div>"""
        panels = [
            ("combatant", "ranger"),
            ("combatant", "frost_whelp"),
            ("ability", "fire-arrow"),
            ("combatant", "the_blood_countess"),
            ("combatant", "the_blight_treant"),
            ("item", "greatsword-astral"),
            ("item", "blood_channel"),
            ("item", "ruby_ring-astral"),
            ("resource", "wood"),
            ("combatant", "wizard"),
        ]
        links = grid(
            [
                f'<a class="tile" href="{self.base}{key}/">{self.image(*art)}<b>{t(label)}</b></a>'
                for (key, label), art in zip(SECTIONS.items(), panels)
            ],
            "tiles",
        )
        self.page(
            None,
            "",
            hero
            + f'<h2><a href="{self.base}">{t("guide.guide")}</a></h2>'
            + links
            + f'<section class="story">{story}</section>',
        )
        self.page("", t("guide.guide"), f'<h1>{t("guide.guide")}</h1>' + lead + links)
        details = f'<p class="intro">{esc(paragraphs[1])}</p>'
        for mode in ("spires", "contracts", "voyage", "labyrinth"):
            self.add(t(mode), "modes/" if mode == "labyrinth" else "modes/#" + mode, t("guide.modes"))
        towers = []
        for key, element, pool in spires():
            title = t("spire." + key + ".title")
            self.add(title, "modes/#" + key, t("spires"))
            enemies = " · ".join(f'<a href="{self.base}enemies/#{e}">{self.field("enemies",e)}</a>' for e in pool)
            towers.append(
                f'<article id="{key}"><h3>{title}</h3>{t("spire."+key+".epithet")}'
                f'<p>{t("keyword.name."+element)}</p>{enemies}</article>'
            )
        details += f'<h2 id="spires">{t("spires")}</h2>' + grid(towers)
        for mode in ("contracts", "voyage"):
            details += (
                f'<h2 id="{mode}">{t(mode)}</h2><p>'
                + " · ".join(t(k) for k in SOURCES if k.startswith("difficulty." + mode.rstrip("s") + "."))
                + "</p>"
            )
        voyages = []
        for region, enemies in voyage_regions():
            name = self.field("stages", region, "chapter_title")
            links = " · ".join(f'<a href="{self.base}enemies/#{e}">{self.field("enemies",e)}</a>' for e in enemies)
            voyages.append(f"<article><h3>{name}</h3>{links}</article>")
        details += grid(voyages)
        self.section(
            "modes",
            details + f'<section class="story">{esc(paragraphs[3])}</section>',
            esc(paragraphs[1].split(".")[0]),
        )

    def card(self, key):
        name = self.field("ability", key)
        return (
            f'<a class="card" href="{self.base}abilities/#{key}">{self.image("ability",key)}'
            f"<div><b>{name}</b><p>{esc(self.effects[key])}</p></div></a>"
        )

    def stats(self, r):
        return " · ".join(
            self.t(key) + " " + r["max_" + key] for key in ("health", "mana") if int(r.get("max_" + key, 0))
        )

    def characters(self):
        t = self.t
        users = {k: [] for k in self.effects}
        for role, slug in [("hero", "heroes"), ("companion", "companions")]:
            tiles, names = [], []
            for key, row in ROSTER.items():
                if role != row["role"]:
                    continue
                name = self.field("combatants", key)
                names.append(name)
                path = slug + "/" + key.replace("_", "-")
                self.add(name, path + "/", t(slug))
                tiles.append(
                    f'<a class="portrait" href="{self.base}{path}/">{self.image("combatant",key)}'
                    f"<b>{name}</b><small>{self.stats(row)}</small></a>"
                )
                body = f'<div class="hero">{self.image("combatant",key,True)}<div><h1>{name}</h1><p>{self.stats(row)}</p><nav>'
                body += "".join(f'<a href="#{k}">{t(k)}</a>' for k in (*TIERS, "talents")) + "</nav></div></div>"
                for tier in TIERS:
                    keys = [SYMBOLS[s] for s in row[tier + "s"].split(",")]
                    for card in keys:
                        users[card].append(f'<a href="{self.base}{path}/">{name}</a>')
                    body += f'<h2 id="{tier}">{t(tier)}</h2>' + grid(map(self.card, keys))
                body += f'<h2 id="talents">{t("talents")}</h2>'
                talents = []
                for talent in TABLE["talents"]:
                    ident = talent["id"]
                    if ident.startswith(key + "_"):
                        label = self.field("talents", ident)
                        self.add(label, path + "/#" + ident, name)
                        talents.append(
                            f'<article id="{ident}"><h3>{label}</h3>{self.field("talents",ident,"description")}</article>'
                        )
                self.page(
                    path,
                    name,
                    body + grid(talents),
                    f'{name} · {self.stats(row)} · {t("abilities")} · {t("talents")}',
                    slug,
                )
            self.section(slug, grid(tiles, "portraits"), " · ".join(names))
        content = ""
        for tier in TIERS:
            cards = []
            for row in CARDS:
                if row["tier"] == tier:
                    key = row["id"]
                    self.add(self.field("ability", key), "abilities/#" + key, t(tier))
                    cards.append(f'<article id="{key}">{self.card(key)}<nav>{"".join(users[key])}</nav></article>')
            content += f'<h2 id="{tier}">{t(tier)}</h2>' + grid(cards)
        rules = []
        for key in CATALOG:
            if key.startswith("keyword.rules."):
                keyword = key.split(".")[-1]
                name = t("keyword.name." + keyword)
                self.add(name, "abilities/#rule-" + keyword, t("abilities"))
                art = "deathsDoor" if keyword == "deathsdoor" else keyword
                picture = self.image("talent", art) if ("talent", art) in self.images else ""
                rules.append(f'<article id="rule-{keyword}">{picture}<h3>{name}</h3><p>{t(key)}</p></article>')
        content += "<hr>" + grid(rules)
        self.section("abilities", content, " · ".join(t(k) for k in (*TIERS, "heroes", "companions")))

    def encounters(self):
        t, field = self.t, self.field
        groups = {"true": [], "false": []}
        for r in TABLE["enemies"]:
            key = r["id"]
            name = field("enemies", key)
            self.add(name, "enemies/#" + key, t("enemies"))
            links = " · ".join(
                f'<a href="{self.base}abilities/#{SYMBOLS[c]}">{field("ability",SYMBOLS[c])}</a>'
                for c in r["abilities"].split(",")
            )
            traits = ""
            for trait in r["trait_ids"].split(","):
                title = field("traits", trait)
                self.add(title, "enemies/#" + key, name)
                traits += f'<p><strong>{title}</strong> · {field("traits",trait,"description")}</p>'
            groups[r["is_boss"]].append(
                f'<article id="{key}"><div class="unit">{self.image("combatant",key)}'
                f"<div><h3>{name}</h3><small>{self.stats(r)}</small></div></div><p>{links}</p>{traits}</article>"
            )
        self.section(
            "enemies",
            f'<h2>{t("guide.bosses")}</h2>'
            + grid(groups["true"])
            + f'<h2>{t("enemies")}</h2>'
            + grid(groups["false"]),
            " · ".join(field("enemies", r["id"]) for r in TABLE["enemies"] if r["is_boss"] == "true"),
        )
        chapters = []
        for ident in dict.fromkeys(r["chapter_id"] for r in TABLE["stages"]):
            name = field("stages", ident, "chapter_title")
            self.add(name, "campaign/#" + ident, t("campaign"))
            stages = ""
            for stage in TABLE["stages"]:
                if stage["chapter_id"] != ident:
                    continue
                kind, target = stage["encounter"], stage["enemy_id"]
                label = t("guide.random" if kind == "random_battle" else kind)
                if kind == "battle":
                    label = f'<a href="{self.base}enemies/#{target}">{field("enemies",target)}</a>'
                elif target.startswith("recruit-"):
                    key = target[8:].replace("-", "_")
                    group = "heroes" if ROSTER[key]["role"] == "hero" else "companions"
                    label += f' · <a href="{self.base}{group}/{target[8:]}/">{field("combatants",key)}</a>'
                stages += f'<li value="{stage["stage_number"]}">{label}</li>'
            chapters.append(f'<article id="{ident}"><h3>{name}</h3><ol>{stages}</ol></article>')
        mysteries = []
        for key, title, choices in mystery_events():
            self.add(t(title), "campaign/#" + key, t("mystery"))
            options = "".join(f"<li>{t(n)}</li>" for n, _ in choices)
            mysteries.append(
                f'<article id="{key}">{self.image("encounter",key)}<h3>{t(title)}</h3><ul>{options}</ul></article>'
            )
        self.add(t("mystery"), "campaign/#mystery")
        self.section(
            "campaign",
            grid(chapters) + f'<h2 id="mystery">{t("mystery")}</h2>' + grid(mysteries),
            " · ".join(dict.fromkeys(field("stages", r["chapter_id"], "chapter_title") for r in TABLE["stages"])),
        )

    def items(self):
        t, field = self.t, self.field
        gear, mods = "", ""
        for slot in ("weapon", "armor", "accessory", "trinket"):
            cards, rules = [], []
            for key, row in BASES.items():
                if row["slot"] != slot:
                    continue
                name = field("item_bases", key)
                self.add(name, "equipment/#" + key, t(slot))
                if slot == "trinket":
                    detail = f'<p>{field("affixes",key,"title")} · {field("affixes",key,"astral_description")}</p>'
                    img = self.image("item", key)
                else:
                    equivalent = [
                        f'<a href="{self.base}uniques/#{u}">{t(n)}</a>' for u, n, _, b in UNIQUE if b == key
                    ]
                    detail = " · ".join(equivalent)
                    img = self.image("item", key + "-basic")
                cards.append(f'<article class="unit" id="{key}">{img}<div><h3>{name}</h3>{detail}</div></article>')
            gear += f'<h2 id="{slot}">{t(slot)}</h2>' + grid(cards)
            for r in TABLE["affixes"]:
                if r["slot"] != slot or (slot == "trinket" and r["id"] not in BASES):
                    continue
                key = r["id"]
                title = field("affixes", key, "title")
                self.add(title, "affixes/#" + key, t(slot))
                text = field("affixes", key, "basic_description")
                other = field("affixes", key, "astral_description")
                if other != text:
                    text = f'<p><strong>{t("basic")}</strong> · {text}</p><p><strong>{t("astral")}</strong> · {other}</p>'
                rules.append(f'<article id="{key}"><h3>{title}</h3>{text}</article>')
            mods += f'<h2 id="{slot}">{t(slot)}</h2>' + grid(rules)
        unique = []
        for key, name, desc, base in UNIQUE:
            self.add(t(name), "uniques/#" + key, t("uniques"))
            art = self.image("item", key) if ("item", key) in self.images else ""
            unique.append(
                f'<article id="{key}">{art}<h3>{t(name)}</h3>'
                f'<a href="{self.base}equipment/#{base}">{field("item_bases",base)}</a><p>{t(desc)}</p></article>'
            )
        slots = " · ".join(t(k) for k in ("weapon", "armor", "accessory", "trinket"))
        self.section("equipment", gear, slots)
        self.section("affixes", mods, t("guide.affixes") + " · " + slots)
        self.section("uniques", grid(unique), " · ".join(t(n) for _, n, _, _ in UNIQUE[:7]))

    def homestead(self):
        content = ""
        for row in TABLE["homestead_nodes"]:
            key = row["node_id"]
            tier = row["tier"]

            def get(k):
                return self.field("homestead_nodes", key + "." + tier, k)

            if tier == "1":
                if content:
                    content += "</div>"
                title = get("title")
                self.add(title, "homestead/#" + key, self.t("homestead"))
                content += f'<h2 id="{key}">{title}</h2><p>{get("summary")}</p><div class="grid">'
            cost = ""
            for pair in row["cost"].split("|"):
                resource, count = pair.split(":")
                cost += f'<span>{self.image("resource",resource)} {self.t(resource)} {int(count)}</span>'
            content += (
                f'<article><h3>{tier} · {get("stage_name")}</h3><div class="cost">{cost}</div>'
                f'<strong>{get("bonus_title")}</strong><p>{get("bonus_description")}</p></article>'
            )
        self.section(
            "homestead",
            content + "</div>",
            " · ".join(
                self.field("homestead_nodes", r["node_id"] + ".1", "title")
                for r in TABLE["homestead_nodes"][:24]
                if r["tier"] == "1"
            ),
        )

    def render(self):
        self.add(self.t("guide.guide"), "")
        self.intro()
        self.characters()
        self.encounters()
        self.items()
        self.homestead()
        (self.folder / self.base.strip("/") / "search.json").write_text(json.dumps(self.index, ensure_ascii=False))
        return self.paths


def build(folder):
    images = artwork(folder / "guide/art")
    paths = ["/support.html", "/privacy.html", "/press/"]
    if set(LANGS) != {"en", *CONFIG["locales"]}:
        raise ValueError("Missing language navigation")
    for lang in LANGS:
        paths.extend(Guide(folder, lang, images).render())
    entries = "\n".join(f"<url><loc>{SITE}{path}</loc></url>" for path in paths)
    (folder / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{entries}\n</urlset>\n'
    )
    (folder / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    (folder / ".nojekyll").touch()
    print(f"Built {len(paths)} URLs across {len(LANGS)} languages")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    build(parser.parse_args().folder)
