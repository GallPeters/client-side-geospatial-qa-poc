# vendor/

Every library and font `details.html` uses, served from this repo: no public CDN. Licences in [LICENSES/](LICENSES/).

| Folder | What | Update |
|---|---|---|
| `ol/`, `ol-mapbox-style/`, `proj4/` | Map, basemap style, coordinates | `tools/vendor-libs.py` |
| `geos-wasm/`, `esm/` | Geometry checks; SHP, ZIP, DXF readers (+ their imports) | `tools/vendor-libs.py` |
| `fonts/` | Heebo (page), Noto Sans (basemap labels) | `tools/vendor-libs.py` |
| `libredwg-web/` | DWG reader, rebuilt without `eval` | `tools/build-libredwg-noeval.sh` |

To upgrade, change the version in the script and rerun it.
