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
flowchart TD
    APP["`**HTML · CSS · JavaScript**
    Upload · draw · interface`"]

    SHP["`**shpjs · JSZip**
    Shapefile ZIP`"]
    DXF["`**dxf-parser**
    DXF parsing`"]
    GEOJSON["`**GeoJSON**
    Feature input`"]
    CRS["`**Proj4js**
    CRS · reproject`"]
    MAP["`**OpenLayers**
    Map · draw · inspect`"]

    QA["`**Turf.js**
    Geometry QA · fallback`"]
    GEOS["`**GEOS WASM**
    Prepare · intersect`"]
    GOV["`**GOVMAP WFS**
    Discover · query`"]
    XPLAN["`**XPLAN ArcGIS REST**
    Discover · query`"]

    BASE["`**OpenFreeMap**
    Basemap tiles`"]
    STYLE["`**ol-mapbox-style**
    Apply map style`"]
    SEARCH["`**Nominatim**
    Place search`"]

    OUTPUT["`**HTML · CSS · JavaScript**
    Reports · results · PDF`"]

    APP --> SHP --> CRS
    APP --> DXF --> CRS
    APP --> GEOJSON --> CRS
    APP --> MAP
    CRS --> MAP

    MAP --> QA --> OUTPUT
    MAP --> GEOS
    GOV --> GEOS
    XPLAN --> GEOS
    GEOS --> OUTPUT
    GEOS -. fallback .-> QA

    BASE --> STYLE --> MAP
    SEARCH --> MAP
```

*Supported input: Shapefile (ZIP with PRJ), DXF and GeoJSON; features can also be drawn directly on the map.*
