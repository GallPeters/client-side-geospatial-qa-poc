# libredwg-web 0.9.10, rebuilt without `eval`

DWG reader for `details.html`. GPL-3.0 ([COPYING](COPYING)).

| Folder | What |
|---|---|
| `dist/` | Unchanged from npm `@mlightcad/libredwg-web@0.9.10` |
| `wasm/` | Rebuilt from [source](https://github.com/mlightcad/libredwg-web/tree/v0.9.10) with `-sDYNAMIC_EXECUTION=0` |

**Why:** the npm build uses `new Function`, so the page CSP needed `'unsafe-eval'`. This build does not.

**Rebuild:** `tools/build-libredwg-noeval.sh`
