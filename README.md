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

[`layer-registry.yaml`](./layer-registry.yaml) is the app's only list of remote layers, organized as provider → service → layer. It contains only layers that can be queried for intersections. Services that need a token (`auth_required`) or that the browser blocks (`cors_blocked`) are listed but can't be selected.

To refresh it, run `python3 tools/discover_registry.py`. It checks every service in [`tools/registry-sources.json`](./tools/registry-sources.json) and drops unavailable ones. Serve the app over HTTP (for example `python3 -m http.server`); it can't load the registry from `file://`.

## Workflow

```mermaid
%%{init: {"flowchart": {"htmlLabels": false, "markdownAutoWrap": false, "nodeSpacing": 34, "rankSpacing": 42}, "themeVariables": {"fontSize": "14px"}}}%%
flowchart TD
    FILES["`**Upload**
    Shapefile ZIP · DXF · GeoJSON`"]
    PARSE["`**shpjs · dxf-parser · Proj4js**
    Parse · reproject`"]
    MAP["`**OpenLayers**
    Draw · display · inspect`"]
    BASE["`**OpenFreeMap · Nominatim**
    Basemap · place search`"]

    QA["`**Turf.js**
    Geometry QA report`"]
    REG["`**layer-registry.yaml**
    Providers · services · layers`"]
    QUERY["`**WFS · ArcGIS REST**
    Query selected layers by extent`"]
    GEOS["`**GEOS WASM**
    Exact intersections
    Turf fallback`"]
    REPORT["`**Results**
    Input first · grouped by provider`"]
    PRINT["`**Print**
    Map · legend · PDF`"]

    FILES --> PARSE --> MAP
    BASE --> MAP
    MAP --> QA
    REG --> QUERY
    MAP --> QUERY --> GEOS --> REPORT --> PRINT
```


*Supported input: Shapefile (ZIP with PRJ), DXF and GeoJSON; features can also be drawn directly on the map.*
