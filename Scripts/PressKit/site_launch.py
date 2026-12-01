"""Select and prepare the public Pages release using Apple's U.S. storefront."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from uuid import uuid4


APP_ID = "6811284921"
VERSION = "1.1.0"
STORE = "us"
# Apple's U.S. storefront lists the pre-order release at this instant.
RELEASE = datetime(2026, 12, 21, 8, tzinfo=timezone.utc)
STATUS_FILE = "launch-status.json"
RELEASED = {"appId": APP_ID, "version": VERSION, "storefront": STORE, "available": True}
SITE = "https://trinketrpg.com"
PRODUCT = f"https://apps.apple.com/{STORE}/app/trinket/id{APP_ID}"
LOOKUP = f"https://itunes.apple.com/lookup?id={APP_ID}&country={STORE}"
LAUNCH_REEL = "Trinket-launch-feature-reel.mp4"
FEATURE_REEL = "Trinket-feature-reel.mp4"


def get(url):
    request = Request(url + ("&" if "?" in url else "?") + f"launch_check={uuid4().hex}",
                      headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"})
    with urlopen(request, timeout=15) as response:
        return response.geturl(), response.read().decode()


def json_objects(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from json_objects(child)
    elif isinstance(value, list):
        for child in value:
            yield from json_objects(child)


def public_offer_is_live(html):
    match = re.search(r'<script\b[^>]*\bid="serialized-server-data"[^>]*>(.*?)</script>', html, re.S)
    if match is None:
        return False

    offers = [
        offer for node in json_objects(json.loads(match[1]))
        if isinstance(offer := node.get("offerDisplayProperties"), dict)
        and str(offer.get("adamId")) == APP_ID and offer.get("offerType") == "app"
    ]
    return bool(offers) and all(
        offer.get("isFree") is True and offer.get("isPreorder") is False
        and offer.get("hasInAppPurchases") is True
        for offer in offers
    )


def live_version(metadata):
    results = metadata.get("results") if isinstance(metadata, dict) else None
    return isinstance(results, list) and any(
        isinstance(app, dict) and str(app.get("trackId")) == APP_ID
        and app.get("version") == VERSION for app in results
    )


def choose_phase(now, scheduled, fetch=get):
    if now < RELEASE:
        return "skip" if scheduled else "preorder"

    try:
        _, status = fetch(f"{SITE}/{STATUS_FILE}")
        if json.loads(status) == RELEASED:
            return "skip" if scheduled else "released"
    except (URLError, OSError, ValueError) as error:
        print(f"Deployed launch status unavailable: {error}")

    try:
        url, html = fetch(PRODUCT)
        page = urlsplit(url)
        if (page.hostname == "apps.apple.com" and page.path.startswith(f"/{STORE}/")
                and page.path.endswith(f"/id{APP_ID}") and public_offer_is_live(html)):
            _, metadata = fetch(LOOKUP)
            if live_version(json.loads(metadata)):
                return "released"
    except (URLError, OSError, ValueError) as error:
        print(f"Apple storefront check will retry: {error}")

    # Keep the previous deployment while Apple propagates or is unreachable.
    return "skip"


def replace_copy(text, before, after, count=1):
    if text.count(before) != count:
        raise ValueError(f"Expected {count} launch substitution(s) for {before!r}")
    return text.replace(before, after)


def released_html(path, *, press):
    html = path.read_text(encoding="utf-8")
    html = replace_copy(html, "Coming to iPhone and iPad on December 21, 2026.",
                        "Available on the App Store for iPhone and iPad.", 2)
    html = replace_copy(
        html, 'app-store-preorder.svg" width="121" height="41" alt="Pre-order on the App Store"',
        'app-store-download.svg" width="120" height="40" alt="Download on the App Store"',
        1 if press else 2,
    )
    if press:
        html = replace_copy(html, "December 21, 2026 across 173 App Store storefronts",
                            "Available on the App Store")
    else:
        html = replace_copy(html, "Coming December 21, 2026 to iPhone and iPad, free to start",
                            "Available on iPhone and iPad, free to start")
        html = replace_copy(html, "<span>December 21, 2026</span>", "<span>Available now</span>")
        html = replace_copy(html, "Launching December 21, 2026 in 8 languages across 173 App Store storefronts.",
                            "Available on the App Store in 8 languages.")
    html, tracks = re.subn(
        r'^ *<track\s+kind="captions"\s+label="English"\s+srclang="en"\s+'
        r'src="(?:press/)?video/Trinket-feature-reel\.en\.vtt"\s*/?>\n',
        "", html, flags=re.M,
    )
    if tracks != (2 if press else 1):
        raise ValueError(f"Unexpected feature-reel caption tracks in {path}")
    return html


def prepare(site, phase):
    """Update a freshly staged site before building the online and offline kits."""
    media = site / "launch-media"
    reel = media / LAUNCH_REEL
    if phase == "released":
        home, press, facts = (site / name for name in (
            "index.html", "press/index.html", "press/Trinket-fact-sheet.txt",
        ))
        home_html = released_html(home, press=False)
        press_html = released_html(press, press=True)
        fact_sheet = replace_copy(
            facts.read_text(encoding="utf-8"),
            "Release: December 21, 2026 across 173 App Store storefronts\nApp Store pre-order:",
            "Release: Available on the App Store\nApp Store:",
        )
        reel.replace(site / "press/video" / FEATURE_REEL)
        home.write_text(home_html, encoding="utf-8")
        press.write_text(press_html, encoding="utf-8")
        facts.write_text(fact_sheet, encoding="utf-8")
        (site / STATUS_FILE).write_text(json.dumps(RELEASED) + "\n", encoding="utf-8")
    else:
        reel.unlink()
    media.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    state = commands.add_parser("state")
    state.add_argument("--scheduled", action="store_true")
    state.add_argument("--output", type=Path, required=True)
    render = commands.add_parser("prepare")
    render.add_argument("site", type=Path)
    render.add_argument("phase", choices=("preorder", "released"))
    args = parser.parse_args()
    if args.command == "state":
        phase = choose_phase(datetime.now(timezone.utc), args.scheduled)
        with args.output.open("a", encoding="utf-8") as output:
            output.write(f"phase={phase}\n")
        print(f"Pages launch phase: {phase}")
    else:
        prepare(args.site, args.phase)


if __name__ == "__main__":
    main()
