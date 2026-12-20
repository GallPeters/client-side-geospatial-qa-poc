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
- **[GOVMAP WFS](https://www.govmap.gov.il/api/data/mapi/wfs) · [XPLAN ArcGIS REST](https://ags.iplan.gov.il/arcgisiplan/rest/services/PlanningPublic/Xplan/MapServer)** — public planning layers.
- **[js-yaml 4.1.0](https://github.com/nodeca/js-yaml)** — reads [`layer-registry.yaml`](./layer-registry.yaml), the single source of truth for every remote service and layer (WFS and ArcGIS REST).

## Layer registry

[`layer-registry.yaml`](./layer-registry.yaml) lists each provider → service → layer with URL, layer ID, geometry, CRS, query capability, CORS result, status and verification date. Layers marked `usage: analysis` on `operational` services can be selected for intersection; visualization-only, download-only, CORS-blocked, token-protected and unavailable entries stay listed with their status.

Refresh it with `python3 tools/discover_registry.py` (standard library only). It re-reads the seed list in [`tools/registry-sources.json`](./tools/registry-sources.json), enumerates every service and layer, and checks CORS. Serve the app over HTTP (for example GitHub Pages or `python3 -m http.server`), because browsers block `fetch` of the registry from `file://`.

## Workflow

```mermaid
%%{init: {"flowchart": {"htmlLabels": false, "markdownAutoWrap": false, "nodeSpacing": 34, "rankSpacing": 42}, "themeVariables": {"fontSize": "14px"}}}%%
flowchart TD
    UI["`**HTML · CSS · JS**
    Interface · controls
    Reports · PDF print`"]
    INPUT["`**Input**
    Upload · draw`"]

    SHP["`**shpjs · JSZip**
    Shapefile ZIP`"]
    DXF["`**dxf-parser**
    DXF import`"]
    GEOJSON["`**GeoJSON**
    Vector input`"]
    CRS["`**Proj4js**
    CRS · reproject`"]
    MAP["`**OpenLayers**
    Map · layers
    Draw · inspect`"]

    QA["`**Turf.js**
    Geometry QA
    Spatial predicates`"]
    GEOS["`**GEOS WASM**
    Prepare geometry
    Exact intersections`"]
    GOV["`**GOVMAP WFS**
    Find layers
    Query features`"]
    XPLAN["`**XPLAN ArcGIS**
    **REST**
    Find layers · query`"]

    BASE["`**OpenFreeMap**
    Basemap tiles`"]
    STYLE["`**ol-mapbox-style**
    Render map style`"]
    SEARCH["`**Nominatim**
    Place search`"]
    REPORT["`**Reports**
    QA · intersections
    Highlight · zoom`"]
    PRINT["`**Print**
    Title · legend
    PDF export`"]

    UI --> INPUT
    INPUT --> SHP --> CRS
    INPUT --> DXF --> CRS
    INPUT --> GEOJSON --> CRS
    INPUT --> MAP
    CRS --> MAP

    MAP --> QA
    MAP --> GEOS
    GOV --> GEOS
    XPLAN --> GEOS
    GEOS -. fallback .-> QA
    QA --> REPORT
    GEOS --> REPORT
    REPORT --> PRINT

    BASE --> STYLE --> MAP
    SEARCH --> MAP
```


*Supported input: Shapefile (ZIP with PRJ), DXF and GeoJSON; features can also be drawn directly on the map.*
