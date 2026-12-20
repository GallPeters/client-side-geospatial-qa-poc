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
- **[OpenFreeMap](https://openfreemap.org/) · [Nominatim](https://nominatim.org/)** — basemap and place search.
- **[GOVMAP WFS](https://www.govmap.gov.il/api/data/mapi/wfs) · [XPLAN ArcGIS REST](https://ags.iplan.gov.il/arcgisiplan/rest/services/PlanningPublic/Xplan/MapServer)** — public planning layers.

## Workflow

```mermaid
flowchart TD
    APP["`**HTML · CSS · JavaScript**
    Browser interface`"]
    INPUT["`**Input**
    Upload · draw`"]

    SHP["`**shpjs · JSZip**
    Unzip · read Shapefile`"]
    DXF["`**dxf-parser**
    Read DXF`"]
    GEOJSON["`**GeoJSON**
    Load features`"]
    CRS["`**Proj4js**
    CRS · reproject`"]
    MAP["`**OpenLayers**
    Map · draw · inspect`"]
    QA["`**Turf.js**
    Geometry QA · fallback predicates`"]
    QAREPORT["`**QA report**
    Errors · warnings · locate`"]

    GOVMAP["`**GOVMAP WFS**
    Discover · query`"]
    XPLAN["`**XPLAN ArcGIS REST**
    Discover · query`"]
    GEOS["`**GEOS WASM**
    Prepare · intersect`"]
    RESULTS["`**Intersection report**
    List · highlight · zoom`"]
    PRINT["`**Print output**
    Title · legend · PDF`"]

    OPENFREEMAP["`**OpenFreeMap**
    Basemap tiles`"]
    OLMAPBOX["`**ol-mapbox-style**
    Apply map style`"]
    NOMINATIM["`**Nominatim**
    Place search`"]

    APP --> INPUT
    INPUT --> SHP
    INPUT --> DXF
    INPUT --> GEOJSON
    SHP --> CRS
    DXF --> CRS
    GEOJSON --> CRS
    CRS --> MAP
    INPUT -. Draw .-> MAP

    MAP --> QA --> QAREPORT
    QAREPORT --> GOVMAP
    QAREPORT --> XPLAN
    MAP --> GEOS
    GOVMAP --> GEOS
    XPLAN --> GEOS
    GEOS --> RESULTS --> PRINT
    GEOS -. fallback .-> QA

    OPENFREEMAP --> OLMAPBOX --> MAP
    NOMINATIM --> MAP
```

*Supported input: Shapefile (ZIP with PRJ), DXF and GeoJSON; features can also be drawn directly on the map.*
