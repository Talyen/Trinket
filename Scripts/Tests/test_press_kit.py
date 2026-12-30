from datetime import timedelta
import base64
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.error import URLError
import zipfile

from script_test_support import ROOT, temporary_path

sys.path.insert(0, str(ROOT / "Scripts/PressKit"))
from package_site import package
from site_launch import (
    APP_ID, FEATURE_REEL, LAUNCH_REEL, LOOKUP, PRODUCT, RELEASE, RELEASED, SITE,
    STATUS_FILE, VERSION, choose_phase, prepare, site_revision,
)


class PressLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.files = set()
        self.players = []
        self.downloads = set()
        self.tracks = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "audio" and "controls" in attributes:
            self.players.append(attributes["src"])
        if tag == "track":
            self.tracks.append(attributes["src"])
        if tag == "a" and "download" in attributes and "href" in attributes:
            self.downloads.add(attributes["href"])
        for key, value in attrs:
            if key in ("href", "src", "poster") and not value.startswith(("#", "https:", "mailto:", "data:")):
                self.files.add(value.partition("#")[0])


class PublicPressKitTests(unittest.TestCase):
    def test_offline_and_hosted_downloads_resolve(self):
        source = ROOT / "Website/press"
        with tempfile.TemporaryDirectory() as temp:
            press = Path(temp) / "press"
            press.mkdir()
            home = press.parent / "index.html"
            home.write_bytes((source.parent / "index.html").read_bytes())
            # Hosted script checks leave the large videos out of their checkout, so ask Git for names.
            names = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                                   cwd=source, check=True, capture_output=True, text=True).stdout
            for name in filter(None, names.split("\0")):
                target = press / name
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.name == "index.html":
                    target.write_bytes((source / name).read_bytes())
                else:
                    target.touch()
            logo = press.parent / "test-logo.png"
            logo.write_bytes(b"test logo")
            captions = b"WEBVTT\n\n00:00:00.000 --> 00:00:01.000\nA caption.\n"
            (press / "video/Trinket-feature-reel.en.vtt").write_bytes(captions)
            package(press, logo, logo, homepage=home)
            expected = {
                f"music/{path.stem.removeprefix('boss_').replace('_', '-')}.m4a"
                for path in (ROOT / "MusicManifest/lyrics").glob("boss_*.json")
            }
            artwork = {f"previews/bosses/{Path(name).stem}.webp" for name in expected}
            self.assertTrue(all((press / name).is_file() for name in artwork))
            landing = PressLinks()
            landing.feed(home.read_text())
            self.assertCountEqual(landing.players, ["press/" + name for name in expected])
            self.assertTrue(set(landing.players).isdisjoint(landing.downloads))
            self.assertTrue({"press/" + name for name in artwork} <= landing.files)
            links = PressLinks()
            hosted_html = (press / "index.html").read_text()
            links.feed(hosted_html)
            self.assertCountEqual(links.players, expected)
            self.assertTrue(expected <= links.downloads)
            self.assertTrue(artwork <= links.files)
            self.assertIn("https://api.pixelpicked.com/api/badges/", hosted_html)
            self.assertIn("Trinket-Press-Kit.zip", links.files)
            self.assertTrue(all((press / name).is_file() for name in links.files))
            with zipfile.ZipFile(press / "Trinket-Press-Kit.zip") as kit:
                offline = PressLinks()
                offline_html = kit.read("index.html").decode()
                offline.feed(offline_html)
                self.assertEqual(links.tracks, ["video/Trinket-feature-reel.en.vtt"] * 2)
                self.assertEqual(len(offline.tracks), 2)
                for track in offline.tracks:
                    prefix = "data:text/vtt;base64,"
                    self.assertTrue(track.startswith(prefix))
                    self.assertEqual(base64.b64decode(track.removeprefix(prefix)), captions)
                self.assertIn("video/Trinket-feature-reel.en.srt", offline.downloads)
                self.assertEqual(offline.players, links.players)
                self.assertTrue(expected <= offline.downloads)
                self.assertTrue(artwork <= offline.files)
                self.assertNotIn("pixelpicked.com", offline_html)
                self.assertTrue(offline.files <= set(kit.namelist()))
                self.assertIn("Trinket-images.zip", links.files)
                self.assertNotIn("Trinket-images.zip", kit.namelist())
                with zipfile.ZipFile(press / "Trinket-images.zip") as images:
                    self.assertTrue(expected.isdisjoint(images.namelist()))
                    self.assertIn("screenshots/Captions.txt", images.namelist())
                    self.assertTrue(set(images.namelist()) <= set(kit.namelist()))
                self.assertEqual(kit.read("art/trinket-logo.png"), b"test logo")


class LaunchSwitchTests(unittest.TestCase):
    revision = "pending-site-revision"

    def test_launch_requires_both_public_signals_and_never_downgrades(self):
        product_url = f"{SITE}/{STATUS_FILE}"
        metadata = json.dumps({"results": [{"trackId": int(APP_ID), "version": VERSION}]})

        def offer(*, preorder=False, paid=False, purchases=True):
            properties = {"adamId": APP_ID, "offerType": "app", "isFree": not paid,
                          "isPreorder": preorder, "hasInAppPurchases": purchases}
            data = json.dumps({"offerDisplayProperties": properties})
            return f'<script id="serialized-server-data" type="application/json">{data}</script>'

        def fail_if_called(url):
            self.fail(f"Unexpected network request to {url}")

        before = RELEASE - timedelta(seconds=1)
        self.assertEqual(choose_phase(before, True, self.revision, fail_if_called), "skip")
        self.assertEqual(choose_phase(before, False, self.revision, fail_if_called), "preorder")

        cases = (
            ("pre-order", PRODUCT, offer(preorder=True), metadata, "skip"),
            ("paid offer", PRODUCT, offer(paid=True), metadata, "skip"),
            ("missing purchase indicator", PRODUCT, offer(purchases=False), metadata, "skip"),
            ("other storefront", PRODUCT.replace("/us/", "/jp/"), offer(), metadata, "skip"),
            ("missing version", PRODUCT, offer(), '{"results":[]}', "skip"),
            ("old version", PRODUCT, offer(), metadata.replace(VERSION, "1.1.0"), "skip"),
            ("malformed version results", PRODUCT, offer(), '{"results":null}', "skip"),
            ("live", PRODUCT, offer(), metadata, "released"),
        )
        for name, url, html, lookup, phase in cases:
            with self.subTest(name=name):
                def fetch(request):
                    if request == product_url:
                        raise URLError("status unavailable")
                    return {PRODUCT: (url, html), LOOKUP: (LOOKUP, lookup)}[request]

                self.assertEqual(choose_phase(RELEASE, True, self.revision, fetch), phase)

        def already_released(url):
            self.assertEqual(url, product_url)
            return url, json.dumps({**RELEASED, "siteRevision": self.revision})

        self.assertEqual(choose_phase(RELEASE, True, self.revision, already_released), "skip")
        self.assertEqual(choose_phase(RELEASE, False, self.revision, already_released), "released")

    def test_schedule_retries_a_change_missed_during_an_outage(self):
        after_launch = RELEASE + timedelta(days=60)

        def unavailable(url):
            raise URLError("temporary outage")

        self.assertEqual(choose_phase(after_launch, False, self.revision, unavailable), "skip")
        for previous in (RELEASED, {**RELEASED, "siteRevision": "previous-site-revision"}):
            with self.subTest(previous=previous):
                def restored(url):
                    self.assertEqual(url, f"{SITE}/{STATUS_FILE}")
                    return url, json.dumps(previous)

                self.assertEqual(choose_phase(after_launch, True, self.revision, restored), "released")

    def test_site_revision_tracks_only_pages_inputs(self):
        with temporary_path() as root:

            def git(*args):
                subprocess.run(
                    ["git", "-c", "core.hooksPath=/dev/null", "-c", "user.name=Pages Test",
                     "-c", "user.email=pages@example.test", "-c", "commit.gpgsign=false", *args],
                    cwd=root, check=True, capture_output=True,
                )

            def commit_file(name):
                file = root / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(name)
                git("add", "--", name)
                git("commit", "-m", name)

            git("init", "--quiet")
            commit_file("Website/index.html")
            original = site_revision(root)
            commit_file("Trinket/Media/Music/music_menu_1.m4a")
            self.assertEqual(site_revision(root), original)
            commit_file("Trinket/Media/Music/music_boss_test.m4a")
            self.assertNotEqual(site_revision(root), original)

    def test_both_deployments_package_the_correct_assets(self):
        for phase in ("preorder", "released"):
            with self.subTest(phase=phase), temporary_path() as site:
                source = ROOT / "Website"
                for name in ("index.html", "press/index.html", "press/Trinket-fact-sheet.txt"):
                    dest = site / name
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes((source / name).read_bytes())
                press = site / "press"
                for folder in ("video", "art", "previews", "screenshots"):
                    (press / folder).mkdir()
                (press / "screenshots/Captions.txt").write_text("Suggested credit: Trinket!\n")
                (press / "video" / FEATURE_REEL).write_bytes(b"pre-order reel")
                (press / "video/Trinket-feature-reel.en.vtt").write_text("WEBVTT\n\n")
                (site / "launch-media").mkdir()
                (site / "launch-media" / LAUNCH_REEL).write_bytes(b"released reel")
                logo = site / "test-logo.png"
                logo.write_bytes(b"test logo")

                prepare(site, phase, self.revision)
                package(press, logo, logo, homepage=site / "index.html")
                released = phase == "released"
                art = "app-store-download.svg" if released else "app-store-preorder.svg"
                metadata = "Available on the App Store" if released else "Coming to iPhone and iPad"
                video = b"released reel" if released else b"pre-order reel"
                self.assertFalse((site / "launch-media").exists())
                self.assertEqual((site / STATUS_FILE).exists(), released)
                if released:
                    self.assertEqual(json.loads((site / STATUS_FILE).read_text()), {**RELEASED, "siteRevision": self.revision})
                for page in (site / "index.html", press / "index.html"):
                    content = page.read_text()
                    self.assertIn(art, content)
                    self.assertIn(metadata, content)
                    self.assertEqual("Trinket-feature-reel.en.vtt" in content, not released)
                self.assertEqual((press / "video" / FEATURE_REEL).read_bytes(), video)
                with zipfile.ZipFile(press / "Trinket-Press-Kit.zip") as full:
                    self.assertIn(art, full.read("index.html").decode())
                    self.assertIn(b"App Store:" if released else b"App Store pre-order:",
                                  full.read("Trinket-fact-sheet.txt"))
                    self.assertEqual(full.read("video/" + FEATURE_REEL), video)
                    self.assertNotIn(LAUNCH_REEL, full.namelist())
                with zipfile.ZipFile(press / "Trinket-images.zip") as images:
                    self.assertEqual(images.read("screenshots/Captions.txt"), b"Suggested credit: Trinket!\n")
