from html.parser import HTMLParser
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

from script_test_support import ROOT

sys.path.insert(0, str(ROOT / "Scripts/PressKit"))
from package_site import package


class PressLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.files = set()
        self.players = []
        self.downloads = set()

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "audio" and "controls" in attributes:
            self.players.append(attributes["src"])
        if tag == "a" and "download" in attributes and "href" in attributes:
            self.downloads.add(attributes["href"])
        for key, value in attrs:
            if key in ("href", "src", "poster") and not value.startswith(("#", "https:", "mailto:")):
                self.files.add(value.partition("#")[0])


class PublicPressKitTests(unittest.TestCase):
    def test_offline_and_hosted_downloads_resolve(self):
        source = ROOT / "Website/press"
        with tempfile.TemporaryDirectory() as temp:
            press = Path(temp) / "press"
            press.mkdir()
            home = press.parent / "index.html"
            home.write_bytes((source.parent / "index.html").read_bytes())
            for path in source.rglob("*"):
                relative = path.relative_to(source)
                if path.is_dir():
                    (press / relative).mkdir(exist_ok=True)
                elif path.name == "index.html":
                    (press / relative).write_bytes(path.read_bytes())
                else:
                    (press / relative).touch()
            logo = press.parent / "test-logo.png"
            logo.write_bytes(b"test logo")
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
