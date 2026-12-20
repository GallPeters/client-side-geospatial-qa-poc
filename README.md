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

## Integration contract (for the website / backend)

TerraCheck only finds the intersections. Saving the input and the result to the customer account is the host website's job. This section is the interface between the two.

### When it fires
Once per check, when the user presses **הצג חיתוכים** and **every** selected layer has finished (succeeded or failed). Starting a new check, or replacing the input, clears the previous result. While a check runs, `getResult()` returns `null`.

### How to receive it
Pick one; all three deliver the same object.

```js
// 1. Same page: listen for the event
window.addEventListener('terracheck:result', event => {
  const result = event.detail;
  saveToAccount(result);          // your code
});

// 2. Same page: read the latest result at any time (e.g. when the user clicks "Save")
const result = window.TerraCheck.getResult();   // null until a check has finished

// 3. TerraCheck embedded in an <iframe>: load it with ?parentOrigin=<your origin>
//    <iframe src="https://…/index.html?parentOrigin=https://www.example.co.il"></iframe>
window.addEventListener('message', event => {
  if (event.origin !== 'https://…TerraCheck origin…') return;     // always check the sender
  if (event.data?.type === 'terracheck:result') saveToAccount(event.data.result);
});
```

Without `parentOrigin`, nothing is posted to the parent window; results are never sent to `*`.

### What you get
```json
{
  "schemaVersion": 1,
  "status": "partial",
  "checkedAt": "2026-12-20T16:02:11.512Z",
  "input": {
    "name": "שרטוט",
    "source": "DRAWING",
    "featureCount": 1,
    "crs": "EPSG:4326",
    "wkt": "POLYGON ((34.77 32.07, 34.79 32.07, 34.77 32.088, 34.77 32.07))",
    "geojson": { "type": "Polygon", "coordinates": [[[34.77, 32.07], [34.79, 32.07], [34.77, 32.088], [34.77, 32.07]]] }
  },
  "intersections": [
    {
      "providerId": "govmap",
      "providerName": "GOVMAP – המרכז למיפוי ישראל",
      "layers": [
        { "layerKey": "govmap_wfs:parcel_all", "layerId": "parcel_all", "layerName": "חלקות",
          "serviceId": "govmap_wfs", "serviceName": "GOVMAP WFS (mapi)", "featureCount": 3051 }
      ]
    }
  ],
  "summary": { "layersChecked": 13, "layersIntersecting": 9, "providersIntersecting": 1, "layersFailed": 1 },
  "checkedLayerKeys": ["govmap_wfs:parcel_all", "…"],
  "errors": [
    { "providerId": "govmap", "layerKey": "govmap_wfs:layer_240014", "layerName": "נקודות גבול חלקה",
      "message": "השירות מצא 12,621 ישויות – מעל מגבלת הסריקה (12,000). צמצמו את תחום הקלט." }
  ],
  "warnings": [],
  "registry": { "generated": "2026-12-20", "sourceSha256": "53a5…" }
}
```

| Field | Meaning |
|---|---|
| `status` | `complete`: every selected layer was checked. `partial`: some layers failed or returned a warning (see `errors` / `warnings`). `failed`: the check itself did not run (`intersections` is empty and means nothing). |
| `input.wkt` | The user's drawn or uploaded geometry as WKT, in WGS84 (EPSG:4326), lon/lat order. Several input features become one `GEOMETRYCOLLECTION`. |
| `input.geojson` | The same geometry as GeoJSON, if you prefer it. |
| `input.source` | `DRAWING`, `SHAPEFILE`, `DXF` or `GEOJSON`. |
| `intersections` | Only providers and layers that **do** intersect, in registry order. `featureCount` is the number of intersecting features in that layer. |
| `layerKey` / `providerId` | Stable ids from [`layer-registry.yaml`](./layer-registry.yaml) (`<service id>:<layer id>`). Store these, not the names, which may change. |
| `checkedLayerKeys` | Every layer that was checked, so "no intersection" can be told apart from "not checked". |
| `errors` | Layers that could not be checked, with a Hebrew message for the user. |
| `registry` | Which version of the layer registry was used, for auditing saved results later. |

### Rules for the backend
- **Save "no intersection" only when `status` is `complete`.** With `partial`, the layers listed in `errors` are unknown, not empty.
- Store the geometry as-is, for example in PostGIS: `ST_GeomFromText(:wkt, 4326)`.
- Treat the payload as user input: validate it on the server (the browser can be tampered with), and limit its size (an uploaded Shapefile can have thousands of features).
- `schemaVersion` changes only when a field is removed or changes meaning; new fields may be added at any time.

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
