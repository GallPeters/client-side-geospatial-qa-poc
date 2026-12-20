# TerraCheck

**Client-side GIS quality checks and spatial intersection analysis.**

[Open the app](https://gallpeters.github.io/client-side-geospatial-qa-poc/)


<img width="1920" height="1048" alt="image" src="https://github.com/user-attachments/assets/9ca87e00-ee69-4ce3-b5cd-5d6ae9e85783" />

<img width="1374" height="966" alt="image" src="https://github.com/user-attachments/assets/7d45d840-386f-43b6-be93-6ad951214f9f" />



## Tech stack

- [HTML, CSS & JavaScript](https://developer.mozilla.org/en-US/docs/Web) — static browser app; no application backend.
- [OpenLayers 10.6.1](https://openlayers.org/) — interactive map, vector layers, drawing and feature inspection.
- [ol-mapbox-style 12.5.0](https://openlayers.org/ol-mapbox-style/) — renders the OpenFreeMap basemap style.
- [Turf.js 7.4.0](https://turfjs.org/) — geometry QA and fallback spatial predicates.
- [GEOS WASM 3.1.1](https://github.com/chrispahm/geos-wasm) — prepared geometries, validity repair and precise intersection checks.
- [Proj4js 2.12.1](https://proj4js.org/) — coordinate transformations, including ITM (EPSG:2039).
- [shpjs 6.1.0](https://github.com/calvinmetcalf/shapefile-js) + [JSZip 3.10.1](https://stuk.github.io/jszip/) — Shapefile ZIP import.
- [dxf-parser 1.1.2](https://github.com/gdsestimating/dxf-parser) — DXF parsing and GeoJSON conversion.
- [OpenFreeMap](https://openfreemap.org/) · [Nominatim](https://nominatim.org/) — basemap tiles and place search.
- [GOVMAP WFS](https://www.govmap.gov.il/api/data/mapi/wfs) · [XPLAN ArcGIS REST](https://ags.iplan.gov.il/arcgisiplan/rest/services/PlanningPublic/Xplan/MapServer) — public feature layers for spatial analysis.

## Workflow

```mermaid
flowchart TD
    subgraph Browser["TerraCheck · browser"]
        A["1 · Input<br/>Upload or draw"] --> B{"Input format"}
        B --> C["Shapefile ZIP<br/>shpjs + JSZip"]
        B --> D["DXF<br/>dxf-parser + CRS selection"]
        B --> E["GeoJSON"]
        A --> F["Draw geometry<br/>OpenLayers"]
        C --> G["Parse · validate CRS · reproject<br/>Proj4js → EPSG:4326"]
        D --> G
        E --> G
        G --> H["OpenLayers map<br/>and vector layers"]
        F --> H
        H --> I["2 · Geometry QA<br/>Turf.js"]
        I --> J["QA report<br/>Errors · warnings · zoom to feature"]
        J --> K["3 · Select remote layers<br/>GOVMAP WFS · XPLAN ArcGIS REST"]
        K --> L["BBOX requests<br/>Fetch candidate features"]
        H --> M["Prepare input geometries<br/>GEOS WASM"]
        L --> N["Exact spatial intersection<br/>GEOS WASM · Turf fallback"]
        M --> N
        N --> O["Intersection layers<br/>and results report"]
        O --> P["4 · Print map<br/>Title · legend · PDF"]
    end

    Q["OpenFreeMap<br/>Basemap tiles"] -.-> H
    R["Nominatim<br/>Place search"] -.-> H
```

*Supported input: Shapefile (ZIP with PRJ), DXF and GeoJSON; features can also be drawn directly on the map.*
