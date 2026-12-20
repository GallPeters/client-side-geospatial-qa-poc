#  <img src="./terracheck-icon.png" width="38" height="38" alt="" align="absmiddle" /> TerraCheck

**[TerraCheck](https://gallpeters.github.io/client-side-geospatial-qa-poc/)** is a browser-based GIS app for importing or drawing spatial data, checking geometry quality, and finding intersections with public Israeli government and municipal layers (GOVMAP, XPLAN, Planning Administration, ministries and municipalities). View a **[sample print result](./terracheck-print-result.pdf)**.

<kbd>
<img src="https://github.com/user-attachments/assets/9ca87e00-ee69-4ce3-b5cd-5d6ae9e85783" alt="TerraCheck workspace" />
</kbd>


## Tech stack

- **[HTML, CSS & JavaScript](https://developer.mozilla.org/en-US/docs/Web)** — browser app; no application backend.
- **[OpenLayers 10.6.1](https://openlayers.org/)** — interactive map, layers, drawing and feature inspection.
- **[ol-mapbox-style 12.5.0](https://github.com/openlayers/ol-mapbox-style)** — OpenFreeMap style rendering.
- **[Turf.js 7.4.0](https://turfjs.org/)** — geometry QA and spatial-predicate fallback.
- **[GEOS WASM 3.1.1](https://github.com/chrispahm/geos-wasm)** — prepared geometries and precise intersections.
- **[Proj4js 2.12.1](https://proj4js.org/)** — coordinate transformation, including ITM (EPSG:2039).
- **[shpjs 6.1.0](https://github.com/calvinmetcalf/shapefile-js) · [JSZip 3.10.1](https://stuk.github.io/jszip/)** — Shapefile ZIP import.
- **[dxf-parser 1.1.2](https://github.com/gdsestimating/dxf-parser)** — DXF parsing.
- **[GeoJSON](https://geojson.org/)** — vector data input format.
- **[OpenFreeMap](https://openfreemap.org/) · [Nominatim](https://nominatim.org/)** — basemap and place search.
- **[js-yaml 4.1.0](https://github.com/nodeca/js-yaml)** — reads the layer registry.
- **WFS · ArcGIS REST** — public government and municipal layers listed in [`layer-registry.yaml`](./layer-registry.yaml).

## Layer registry

[`layer-registry.yaml`](./layer-registry.yaml) lists every remote layer the app can intersect, grouped by provider and service. Services that need a token or that the browser blocks are listed but not selectable. To refresh it, run `python3 tools/discover_registry.py`. The app loads a compact copy, `layer-registry.json`, which the discovery tool regenerates; after editing the YAML by hand, run `python3 tools/registry_json.py`.

## Performance

- **Fetching** — requests are limited per server, so slow servers don't hold up fast ones. ArcGIS FeatureServer layers of one service share a single candidate query, and long inputs (lines, L-shapes) are sent as a footprint polygon instead of a bounding box. WFS answers capped by the server are split into tiles near the input.
- **Exact test** — GEOS runs in a pool of Web Workers, so large layers are checked in parallel without freezing the page.
- **Offline** — a service worker ([`sw.js`](./sw.js)) caches the app and its pinned libraries, never the GIS service answers.

## Workflow

```mermaid
%%{init: {"flowchart": {"htmlLabels": false, "markdownAutoWrap": false, "nodeSpacing": 30, "rankSpacing": 40}, "themeVariables": {"fontSize": "14px"}}}%%
flowchart TD
    UPLOAD["`**Upload**
    Shapefile · DXF
    GeoJSON`"]
    SHP["`**shpjs · JSZip**
    Read Shapefile ZIP`"]
    DXF["`**dxf-parser**
    Read DXF`"]
    GEOJSON["`**GeoJSON**
    Read features`"]
    PROJ["`**Proj4js**
    Reproject`"]

    OFM["`**OpenFreeMap**
    Basemap tiles`"]
    STYLE["`**ol-mapbox-style**
    Render basemap`"]
    NOM["`**Nominatim**
    Place search`"]
    MAP["`**OpenLayers**
    Map · draw
    Inspect`"]

    TURF["`**Turf.js**
    Geometry QA
    Intersection fallback`"]
    YAML["`**layer-registry.yaml**
    Providers · layers`"]
    JSYAML["`**js-yaml**
    Read registry`"]
    WFS["`**WFS**
    Query by extent`"]
    ARC["`**ArcGIS REST**
    Query by extent`"]
    GEOS["`**GEOS WASM**
    Exact intersections`"]
    RESULTS["`**Results**
    Input first
    By provider`"]
    PRINT["`**Print**
    Map · legend · PDF`"]

    UPLOAD --> SHP --> PROJ
    UPLOAD --> DXF --> PROJ
    UPLOAD --> GEOJSON --> PROJ
    PROJ --> MAP
    OFM --> STYLE --> MAP
    NOM --> MAP

    MAP --> TURF
    YAML --> JSYAML
    JSYAML --> WFS
    JSYAML --> ARC
    MAP --> WFS
    MAP --> ARC
    WFS --> GEOS
    ARC --> GEOS
    GEOS -. fallback .-> TURF
    GEOS --> RESULTS --> PRINT
```


*Supported input: Shapefile (ZIP with PRJ), DXF and GeoJSON; features can also be drawn directly on the map.*
