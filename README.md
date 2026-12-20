# <img src="./terracheck-icon.png" width="20" height="20" alt="" /> TerraCheck

**[TerraCheck](https://gallpeters.github.io/client-side-geospatial-qa-poc/)** is a browser-based GIS app for importing or drawing spatial data, checking geometry quality, and finding intersections with public GOVMAP and XPLAN layers. View a [sample print result (PDF)](./terracheck-print-result.pdf).

## Screenshots

<img src="https://github.com/user-attachments/assets/9ca87e00-ee69-4ce3-b5cd-5d6ae9e85783" alt="TerraCheck workspace" width="100%" />

<img src="https://github.com/user-attachments/assets/7d45d840-386f-43b6-be93-6ad951214f9f" alt="TerraCheck intersection results" width="75%" />

## Tech stack

- **[HTML, CSS & JavaScript](https://developer.mozilla.org/en-US/docs/Web)** — browser app; no application backend.
- **[OpenLayers 10.6.1](https://openlayers.org/)** — interactive map, layers, drawing and feature inspection.
- **[ol-mapbox-style 12.5.0](https://github.com/openlayers/ol-mapbox-style)** — OpenFreeMap style rendering.
- **[Turf.js 7.4.0](https://turfjs.org/)** — geometry QA and spatial-predicate fallback.
- **[GEOS WASM 3.1.1](https://github.com/chrispahm/geos-wasm)** — prepared geometries and precise intersections.
- **[Proj4js 2.12.1](https://proj4js.org/)** — coordinate transformation, including ITM (EPSG:2039).
- **[shpjs 6.1.0](https://github.com/calvinmetcalf/shapefile-js) · [JSZip 3.10.1](https://stuk.github.io/jszip/)** — Shapefile ZIP import.
- **[dxf-parser 1.1.2](https://github.com/gdsestimating/dxf-parser)** — DXF parsing.
- **[OpenFreeMap](https://openfreemap.org/) · [Nominatim](https://nominatim.org/)** — basemap and place search.
- **[GOVMAP WFS](https://www.govmap.gov.il/api/data/mapi/wfs) · [XPLAN ArcGIS REST](https://ags.iplan.gov.il/arcgisiplan/rest/services/PlanningPublic/Xplan/MapServer)** — public planning layers.

## Workflow

```mermaid
flowchart TD
    A["<b>Input</b><br/>Upload · draw"] --> B["<b>Import</b><br/>Shapefile · DXF · GeoJSON"]
    B --> C["<b>Proj4js</b><br/>CRS · reproject"]
    C --> D["<b>OpenLayers</b><br/>Map · draw · inspect"]
    D --> E["<b>Turf.js</b><br/>Geometry QA"]
    E --> F["<b>QA report</b><br/>Errors · warnings · locate"]
    F --> G["<b>GOVMAP WFS · XPLAN REST</b><br/>Discover · select · query"]
    G --> H["<b>GEOS WASM</b><br/>Prepare · intersect"]
    H --> I["<b>Intersection report</b><br/>List · highlight · zoom"]
    I --> J["<b>Print</b><br/>Title · legend · PDF"]
    A --> D
    D --> H
    BASE["<b>OpenFreeMap</b><br/>Basemap"] -.-> D
    SEARCH["<b>Nominatim</b><br/>Place search"] -.-> D
```

*Supported input: Shapefile (ZIP with PRJ), DXF and GeoJSON; features can also be drawn directly on the map.*
