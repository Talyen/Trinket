"""Build a private review gallery from untouched simulator PNGs and reviewed store copy."""
import argparse
import hashlib
from html import escape
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[2]
DEVICES = {'phone': (1320, 2868), 'pad': (2064, 2752)}
ORDER = ('companion-fox', 'battle', 'hero-rogue', 'hero-ranger', 'companion-wolf')


def gallery(folder):
    config = json.loads((ROOT / 'Localization/config.json').read_text())
    pages, seen = {}, {}
    for language, locales in config['storeLocales'].items():
        files = {}
        for device, size in DEVICES.items():
            shots = []
            if language != 'en':
                for scene in ORDER:
                    path = folder / device / f'{language}_{scene}.png'
                    data = path.read_bytes()
                    if data[:8] != b'\x89PNG\r\n\x1a\n' or struct.unpack('>II', data[16:24]) != size:
                        raise ValueError(f'Expected {size} PNG at {path}')
                    digest = hashlib.sha256(data).hexdigest()
                    if digest in seen and not (scene == seen[digest][1] == 'battle'):
                        raise ValueError(f'Unexpected repeat of {seen[digest][0]} in {path}')
                    seen[digest] = path, scene
                    shots.append(dict(file=path.relative_to(folder).as_posix(), sha256=digest))
            files[device] = shots
        for locale in [locales] if isinstance(locales, str) else locales:
            info = json.loads((ROOT / f'Localization/Generated/AppStore/{locale}.json').read_text())
            words = info['keywords'].split(',')
            if len(info['keywords']) > 100 or any(not w or w != w.strip() for w in words) or len(set(
                    w.casefold() for w in words)) != len(words):
                raise ValueError(f'Invalid or repeated keywords in {locale}')
            pages[locale] = {**{k: info[k] for k in ('name', 'subtitle', 'keywords')}, **files}
    return pages


def render(pages):
    html = ['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Trinket! · Store review</title>
<style>
body{background:#101517;color:#fff7e8;font:16px/1.5 system-ui;margin:auto;max-width:1500px;padding:2vw}
h1,h2{font-family:Georgia}h1{font-size:2.2rem}a,small{color:#f1c979}a{margin-right:1em}
section{border-top:1px solid #495554;margin:2rem 0}p{overflow-wrap:anywhere;color:#cbd6d6}
div{display:grid;grid-template-columns:repeat(5,minmax(150px,1fr));overflow:auto}img{width:100%;height:auto}
</style><h1>Trinket! · Store review</h1>
<p>Next release candidates · Select any capture to inspect the original. Existing English gallery and trailers unchanged.</p>''']
    html.extend(f'<a href="#{locale}">{locale}</a>' for locale in pages)
    for locale, page in pages.items():
        keys = page['keywords']
        html.append(f'<section id="{locale}"><h2>{locale} · {escape(page["name"])} · {escape(page["subtitle"])}</h2>'
                    f'<small>{len(keys)} / 100 characters · {len(keys.split(","))} entries</small><p>{escape(keys)}</p>')
        for device, (width, height) in DEVICES.items():
            if not page[device]:
                continue
            html.append(f'<h3>{"iPhone" if device == "phone" else "iPad"} · {width} × {height}</h3><div>')
            for item, scene in zip(page[device], ORDER):
                path = escape(item['file'])
                html.append(f'<a href="{path}"><img loading="lazy" width="{width}" height="{height}" '
                            f'src="{path}" alt="{locale} {scene}"></a>')
            html.append('</div>')
        html.append('</section>')
    return '\n'.join(html)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    folder = parser.parse_args().folder.resolve()
    if folder.is_relative_to(ROOT):
        parser.error('Keep capture evidence outside the checkout')
    pages = gallery(folder)
    (folder / 'store-review.json').write_text(json.dumps(pages, ensure_ascii=False, indent=2) + '\n')
    (folder / 'store-review.html').write_text(render(pages))
