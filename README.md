#  <img src="./terracheck-icon.png" width="38" height="38" alt="" align="absmiddle" /> TerraCheck

**[TerraCheck](https://gallpeters.github.io/client-side-geospatial-qa-poc/)** — draw or upload GIS data, check its geometry, and find intersections with Israeli government and municipal layers. **[Sample print](./terracheck-print-result.pdf)**.

<kbd>
<img src="https://github.com/user-attachments/assets/9ca87e00-ee69-4ce3-b5cd-5d6ae9e85783" alt="TerraCheck workspace" />
</kbd>

## Tech stack

| Library | Role |
|---|---|
| [OpenLayers 10.6.1](https://openlayers.org/) · [ol-mapbox-style 12.5.0](https://github.com/openlayers/ol-mapbox-style) | Map, drawing, basemap |
| [GEOS WASM 3.1.1](https://github.com/chrispahm/geos-wasm) | Exact intersections (in Web Workers) |
| [Turf.js 7.4.0](https://turfjs.org/) | Geometry QA, fallback engine |
| [Proj4js 2.12.1](https://proj4js.org/) | Reprojection (incl. ITM, EPSG:2039) |
| [shpjs 6.1.0](https://github.com/calvinmetcalf/shapefile-js) · [JSZip 3.10.1](https://stuk.github.io/jszip/) · [dxf-parser 1.1.2](https://github.com/gdsestimating/dxf-parser) | Shapefile and DXF import |
| [OpenFreeMap](https://openfreemap.org/) · [Nominatim](https://nominatim.org/) | Basemap, place search |
| WFS · ArcGIS REST | Remote layers |

Plain HTML/JS, no backend. Input: Shapefile (ZIP with PRJ), DXF, GeoJSON, or drawing.

## Layer registry

- [`layer-registry.yaml`](./layer-registry.yaml) — every remote layer, by provider and service (source of truth).
- `layer-registry.json` — compact copy the app loads.
- Refresh both: `python3 tools/discover_registry.py`
- After editing the YAML by hand: `python3 tools/registry_json.py`

## Performance

- Per-server request limits; one query per ArcGIS service; tiles for capped WFS answers.
- Long or irregular inputs query a footprint, not the bounding box.
- GEOS runs in Web Workers; the page never freezes.
- [`sw.js`](./sw.js) caches the app for offline use — never GIS answers.

## Integration contract

When a check finishes, TerraCheck publishes **one result object**. The website saves it to the customer account.

**Receive it** (all three give the same object):

```js
// 1. Event
window.addEventListener('terracheck:result', e => save(e.detail));

// 2. On demand (null while a check runs or before the first one)
save(window.TerraCheck.getResult());

// 3. In an iframe: <iframe src="…/index.html?parentOrigin=https://your.site">
window.addEventListener('message', e => {
  if (e.origin === 'https://<terracheck origin>' && e.data?.type === 'terracheck:result') save(e.data.result);
});
```

**The object:**

```json
{
  "schemaVersion": 1,
  "status": "partial",
  "checkedAt": "2026-12-20T16:02:11.512Z",
  "input": {
    "name": "שרטוט", "source": "DRAWING", "featureCount": 1, "crs": "EPSG:4326",
    "wkt": "POLYGON ((34.77 32.07, 34.79 32.07, 34.77 32.088, 34.77 32.07))",
    "geojson": { "type": "Polygon", "coordinates": [[[34.77, 32.07], [34.79, 32.07], [34.77, 32.088], [34.77, 32.07]]] }
  },
  "intersections": [
    { "providerId": "govmap", "providerName": "GOVMAP – המרכז למיפוי ישראל",
      "layers": [ { "layerKey": "govmap_wfs:parcel_all", "layerId": "parcel_all", "layerName": "חלקות",
                    "serviceId": "govmap_wfs", "serviceName": "GOVMAP WFS (mapi)", "featureCount": 3051 } ] }
  ],
  "summary": { "layersChecked": 13, "layersIntersecting": 9, "providersIntersecting": 1, "layersFailed": 1 },
  "checkedLayerKeys": ["govmap_wfs:parcel_all", "…"],
  "errors": [ { "providerId": "govmap", "layerKey": "govmap_wfs:layer_240014", "layerName": "נקודות גבול חלקה", "message": "…" } ],
  "warnings": [],
  "registry": { "generated": "2026-12-20", "sourceSha256": "53a5…" }
}
```

| Field | Meaning |
|---|---|
| `status` | `complete` — all layers checked · `partial` — see `errors`/`warnings` · `failed` — check did not run |
| `input.wkt` / `input.geojson` | User geometry, WGS84 lon/lat. Several features → `GEOMETRYCOLLECTION` |
| `intersections` | Only providers/layers that intersect |
| `layerKey`, `providerId` | Stable ids — store these, not names |
| `checkedLayerKeys` | All layers checked |
| `errors` | Layers that could not be checked |

**Backend rules**

- Save "no intersection" only if `status` is `complete`.
- PostGIS: `ST_GeomFromText(:wkt, 4326)`.
- Validate and size-limit the payload on the server.
- New fields may appear; `schemaVersion` changes only on breaking changes.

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
    REG["`**layer-registry.json**
    Providers · layers`"]
    WFS["`**WFS**
    Query near input`"]
    ARC["`**ArcGIS REST**
    Query near input`"]
    GEOS["`**GEOS WASM**
    Exact intersections
    Web Workers`"]
    RESULTS["`**Results**
    By provider`"]
    SITE["`**Website**
    terracheck:result`"]
    PRINT["`**Print**
    Map · legend · PDF`"]

    UPLOAD --> SHP --> PROJ
    UPLOAD --> DXF --> PROJ
    UPLOAD --> GEOJSON --> PROJ
    PROJ --> MAP
    OFM --> STYLE --> MAP
    NOM --> MAP

    MAP --> TURF
    REG --> WFS
    REG --> ARC
    MAP --> WFS
    MAP --> ARC
    WFS --> GEOS
    ARC --> GEOS
    GEOS -. fallback .-> TURF
    GEOS --> RESULTS
    RESULTS --> SITE
    RESULTS --> PRINT
```
