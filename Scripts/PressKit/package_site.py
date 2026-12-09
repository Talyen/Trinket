"""Assemble the public press downloads and offline kit in a staging directory."""
import base64
from html import escape
from pathlib import Path
import shutil
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[2]
# Campaign order, with each boss's song title.
BOSS_SONGS = (
    ("blight_treant", "The Blight Treant", "A Second Scar"),
    ("iron_bear", "The Iron Bear", "A Stronger Shape"),
    ("forge_golem", "The Forge Golem", "Rust Is My Crown"),
    ("frostwarden", "The Frostwarden", "What Freezes You"),
    ("blood_countess", "The Blood Countess", "One More Heartbeat"),
    ("seraph", "The Seraph", "Be Not Afraid"),
    ("stone_titan", "The Stone Titan", "Stone Reclaims"),
)


def song_list(html, prefix, *, downloads):
    marker = "<!-- boss song list -->"
    if html.count(marker) != 1:
        raise ValueError("Expected one boss song list in a fresh page")
    rows = []
    controls_list = "" if downloads else ' controlslist="nodownload"'
    for slug, boss, song in BOSS_SONGS:
        filename = slug.replace("_", "-")
        audio = f"{prefix}music/{filename}.m4a"
        artwork = f"{prefix}previews/bosses/{filename}.webp"
        title = escape(boss)
        subtitle = f"<em>{escape(song)}</em>" if song else ""
        download_link = (
            f'<a href="{audio}" download aria-label="Download M4A for {title}">Download M4A</a>'
            if downloads else ""
        )
        rows.append(
            f'<li><img src="{artwork}" width="750" height="560" alt="{title} boss illustration" loading="lazy" decoding="async">'
            f'<div class="boss-card-body"><div class="song-title">'
            f'<h3 id="song-{slug}">{title}</h3>{subtitle}</div>'
            f'<audio controls{controls_list} preload="none" aria-labelledby="song-{slug}" src="{audio}"></audio>'
            f'{download_link}</div></li>'
        )
    return html.replace(marker, '<ul class="boss-songs">\n' + "\n".join(rows) + '\n</ul>')


def zip_files(target, base, files):
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_STORED) as archive:
        for path in sorted(files):
            archive.write(path, path.relative_to(base))


def package(press, master, preview, *, output=None, homepage=None):
    """Pages serves the archives together. The local builder keeps the full ZIP one level up."""
    page = press / "index.html"
    html = song_list(page.read_text(), "", downloads=True)
    full_marker = "<!-- full kit download -->"
    image_marker = "<!-- image bundle link -->"
    hosted_footer_marker = "<!-- hosted footer only -->"
    if (
        any(html.count(marker) != 1 for marker in (full_marker, image_marker))
        or html.count(hosted_footer_marker) != 2
    ):
        raise ValueError("Prepare downloads in a fresh copy of Website/press")
    before_footer_badge, _, after_footer_badge = html.split(hosted_footer_marker)
    offline_html = before_footer_badge.rstrip() + after_footer_badge
    track_source = 'src="video/Trinket-feature-reel.en.vtt"'
    if track_source in offline_html:
        captions = (press / "video/Trinket-feature-reel.en.vtt").read_bytes()
        encoded_captions = base64.b64encode(captions).decode("ascii")
        offline_html = offline_html.replace(track_source, f'src="data:text/vtt;base64,{encoded_captions}"')

    music = press / "music"
    music.mkdir(exist_ok=True)
    for slug, *_ in BOSS_SONGS:
        source = ROOT / f"Trinket/Media/Music/music_boss_{slug}.m4a"
        shutil.copyfile(source, music / (slug.replace("_", "-") + ".m4a"))

    shutil.copyfile(master, press / "art/trinket-logo.png")
    shutil.copyfile(preview, press / "previews/trinket-logo.png")
    images = [p for folder in ("art", "screenshots") for p in (press / folder).iterdir() if p.is_file()]
    image_zip = press / "Trinket-images.zip"
    zip_files(image_zip, press, images)

    base = output or press
    full = base / "Trinket-Press-Kit.zip"
    full_url = "../" + full.name if output else full.name
    files = [p for p in press.rglob("*") if p.is_file() and p not in (full, image_zip, page)]
    with zipfile.ZipFile(full, "w", compression=zipfile.ZIP_STORED) as archive:
        for path in sorted(files):
            archive.write(path, path.relative_to(base))
        captions_link = '<a href="screenshots/Captions.txt" download>Image descriptions and credits (.txt)</a>'
        offline_page = offline_html.replace(full_marker, "").replace(image_marker, captions_link)
        archive.writestr(str(page.relative_to(base)), offline_page)

    image_link = f'<a href="{image_zip.name}" download>Download images, captions, and credits (.zip, {image_zip.stat().st_size / 1e6:.0f} MB)</a>'
    full_link = f'<a href="{full_url}" download>Download full press kit with video (.zip, {full.stat().st_size / 1e6:.0f} MB)</a>'
    hosted_html = html.replace(full_marker, full_link).replace(image_marker, image_link)
    page.write_text(hosted_html.replace(hosted_footer_marker, ""))
    if homepage is not None:
        homepage.write_text(song_list(homepage.read_text(), "press/", downloads=False))


if __name__ == "__main__":
    press = Path(sys.argv[1])
    package(press, ROOT / "AssetSources/2d Assets/Game Sources/Branding/Trinket-Main-Menu-Logo.png",
            ROOT / "Trinket/LaunchArtwork/main-menu-logo.png", homepage=press.parent / "index.html")
