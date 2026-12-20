#  <img src="./terracheck-icon.png" width="38" height="38" alt="" align="absmiddle" /> TerraCheck

**[TerraCheck](https://gallpeters.github.io/client-side-geospatial-qa-poc/)** is a browser-based GIS app for importing or drawing spatial data, checking geometry quality, and finding intersections with public GOVMAP and XPLAN layers. View a **[sample print result](./terracheck-print-result.pdf)**.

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

## Workflow

```mermaid
%%{init: {"htmlLabels": false, "flowchart": {"htmlLabels": false, "wrappingWidth": 1000, "useMaxWidth": false, "nodeSpacing": 30, "rankSpacing": 38}}}%%
flowchart TD
    UI["<b>HTML · CSS</b><br/><b>JavaScript</b><br/>App · UI<br/>Reports · print"]
    INPUT["Input<br/>Upload · draw"]

    SHP["<b>shpjs · JSZip</b><br/>Shapefile ZIP"]
    DXF["<b>dxf-parser</b><br/>DXF import"]
    GEOJSON["<b>GeoJSON</b><br/>Vector input"]
    CRS["<b>Proj4js</b><br/>CRS transform"]
    MAP["<b>OpenLayers</b><br/>Map · draw<br/>Inspect"]

    QA["<b>Turf.js</b><br/>Geometry QA"]
    GEOS["<b>GEOS WASM</b><br/>Prepare<br/>Spatial test"]
    GOV["<b>GOVMAP WFS</b><br/>Catalog<br/>Query"]
    XPLAN["<b>XPLAN ArcGIS</b><br/><b>REST</b><br/>Catalog<br/>Query"]

    BASE["<b>OpenFreeMap</b><br/>Basemap tiles"]
    STYLE["<b>ol-mapbox-style</b><br/>Map styling"]
    SEARCH["<b>Nominatim</b><br/>Place search"]
    REPORT["<b>Reports</b><br/>QA · spatial<br/>Highlight<br/>Zoom"]
    PRINT["<b>Print</b><br/>Title · legend<br/>PDF export"]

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
