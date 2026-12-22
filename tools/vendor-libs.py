#!/usr/bin/env python3
"""Downloads the browser libraries of details.html into vendor/, so the page needs no public CDN.

Pinned versions: change one here and rerun to upgrade (we decide when).
ES modules from jsDelivr's +esm build are fetched with every module they import,
and their imports are rewritten to local files. LibreDWG is separate: tools/build-libredwg-noeval.sh.
Run: python3 tools/vendor-libs.py
"""
import json, pathlib, re, urllib.request

CDN = 'https://cdn.jsdelivr.net'
ROOT = pathlib.Path(__file__).resolve().parent.parent / 'vendor'

FILES = {  # served path under vendor/ : CDN path
    'ol/ol.js': '/npm/ol@10.6.1/dist/ol.js',
    'ol/ol.css': '/npm/ol@10.6.1/ol.css',
    'ol-mapbox-style/olms.js': '/npm/ol-mapbox-style@12.5.0/dist/olms.js',
    'proj4/proj4.js': '/npm/proj4@2.12.1/dist/proj4.js',
    'geos-wasm/geos.esm.js': '/npm/geos-wasm@3.1.1/build/package/geos.esm.js',
    'geos-wasm/helpers/geos.helpers.esm.js': '/npm/geos-wasm@3.1.1/build/package/helpers/geos.helpers.esm.js',
}
ESM = ['/npm/shpjs@6.1.0/+esm', '/npm/jszip@3.10.1/+esm', '/npm/dxf-parser@1.1.2/+esm']
# Fonts from @fontsource: folder under vendor/fonts/ : (package, CSS files, subsets kept).
# heebo: the page text. noto-sans: basemap labels; olms loads <folder>/<weight><-style>.css (see details.html).
FONTS = {
    'heebo': ('@fontsource/heebo@5.3.1', ('400.css', '600.css', '700.css'), ('hebrew', 'latin', 'latin-ext')),
    'noto-sans': ('@fontsource/noto-sans@5.3.1', ('400.css', '700.css', '400-italic.css'), ('latin', 'latin-ext')),
}
LICENSED = {'ol@10.6.1', 'ol-mapbox-style@12.5.0', 'proj4@2.12.1', 'geos-wasm@3.1.1'} | {p for p, _, _ in FONTS.values()}
FACE = re.compile(r'/\* ([\w-]+) \*/\s*@font-face\s*\{[^}]*\}')

IMPORT = re.compile(r'((?:from|import)\s*\(?\s*")(/npm/[^"]+)(")')
MAP = re.compile(r'\n?//# sourceMappingURL=\S+\s*$')


def get(path):
    with urllib.request.urlopen(CDN + path, timeout=120) as r:
        return r.read()


def put(rel, data):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    print(f'{len(data):>9}  vendor/{rel}')


def esm_name(path):  # /npm/@scope/pkg@1.2.3/+esm -> @scope__pkg@1.2.3.js
    m = re.match(r'/npm/(.+?)(/.*)?$', path)
    pkg = m[1]
    sub = (m[2] or '').replace('/+esm', '').strip('/').replace('/', '__')
    return pkg.replace('/', '__') + ('__' + sub if sub else '') + '.js'


def pkg_of(path):
    return re.match(r'/npm/((?:@[^/]+/)?[^/@]+@[^/]+)', path)[1]


def license(pkg):
    url = f'https://data.jsdelivr.com/v1/packages/npm/{pkg}?structure=flat'
    with urllib.request.urlopen(url, timeout=60) as r:
        meta = json.loads(r.read())
    names = [f['name'] for f in meta['files'] if re.match(r'^/(licen[cs]e|copying)([.-][\w.-]+)?$', f['name'], re.I)]
    if names:
        put(f'LICENSES/{pkg.replace("/", "__")}.txt', get(f'/npm/{pkg}{names[0]}'))
    else:  # e.g. shpjs: no licence file, only the package.json field
        lic = json.loads(get(f'/npm/{pkg}/package.json')).get('license', 'UNKNOWN')
        put(f'LICENSES/{pkg.replace("/", "__")}.txt', f'{pkg}: {lic} (package.json; the package ships no licence file)\n'.encode())


def main():
    for rel, path in FILES.items():
        put(rel, MAP.sub('', get(path).decode()).encode())
    seen, queue, pkgs = set(), list(ESM), set(LICENSED)
    while queue:
        path = queue.pop()
        if path in seen:
            continue
        seen.add(path)
        pkgs.add(pkg_of(path))
        src = MAP.sub('', get(path).decode())
        deps = [m[2] for m in IMPORT.finditer(src)]
        queue += deps
        src = IMPORT.sub(lambda m: m[1] + './' + esm_name(m[2]) + m[3], src)
        put('esm/' + esm_name(path), src.encode())
    for folder, (pkg, sheets, subsets) in FONTS.items():
        for sheet in sheets:
            faces = [m[0] for m in FACE.finditer(get(f'/npm/{pkg}/{sheet}').decode())
                     if any(re.search(rf'-{sub}-\d+-', m[1]) for sub in subsets)]
            css = re.sub(r',\s*url\(\./files/[^)]+\.woff\)\s*format\([^)]*\)', '', '\n'.join(faces))
            for f in sorted(set(re.findall(r'url\(\./files/([^)]+\.woff2)\)', css))):
                put(f'fonts/{folder}/files/{f}', get(f'/npm/{pkg}/files/{f}'))
            put(f'fonts/{folder}/{sheet}', css.encode())
    for pkg in sorted(pkgs):
        license(pkg)


if __name__ == '__main__':
    main()
