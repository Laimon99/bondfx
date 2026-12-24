# BondFX in the browser

The local preview runs the guided form and Excel workflow on the visitor's device.
It reuses the repository's Python valuation engine, schema validation and Excel parser.
The preview runs without an API server. The default development build uses
[FastAPI locally](../../apps/api/README.md#run-locally).

## Try it locally

With the generated preview already present, run `python deploy/browser/preview.py`
from the repository root and visit [the local demo](http://127.0.0.1:8796/).
Only the loopback interface is served. Stop the server with Ctrl+C.

- **Run the example** should show an NPV of −1,819.80 USD and three future payments.
- **Excel import → Use example workbooks** should show −2,294.62 USD.
  The example uses the current budget, flat rate and automatic valuation checkbox.
- To test file selection, download the three example workbooks and select them together.
  **Normalize and value** uses the selected files. Uncheck automatic valuation to inspect
  the normalized inputs alone.

## Rebuild and compare

Use Python 3.12 with the API requirements, Node 22.12+ and npm. From the repository root:

```powershell
$py = (Resolve-Path apps/api/.venv/Scripts/python.exe).Path
npm.cmd ci --prefix apps/web
npm.cmd ci --prefix deploy/browser --ignore-scripts
& $py -B deploy/browser/build.py
& $py -B deploy/browser/check.py
& $py -B deploy/browser/preview.py
```

The build downloads eight pinned wheels at build time, verifies their SHA-256 digests and caches
them under `tmp/browser-cache`. It sets `NEXT_PUBLIC_BROWSER_ENGINE` for one Next.js build and
copies the export and versioned runtime into `tmp/browser-preview`. Only the completed preview
contains the required runtime. Rebuild the default web app with `npm run build --prefix apps/web`
before reusing `apps/web/out` for another purpose. The Cloudflare staging directory stays untouched.

The page starts a module Web Worker on demand. The 13.53 MiB runtime (before HTTP compression)
uses same-origin assets and a fingerprinted cache path. The preview restricts network connections
to its own origin. There is no automatic HTTP API fallback. The worker removes temporary in-memory
files after processing, disables persistence and can be terminated on cancellation or timeout.
Excel accepts up to three .xlsx or .xlsm files of 5,000,000 bytes each. A browser-specific guard
rejects archives declaring more than 48,000,000 bytes of uncompressed data in total.

## Local verification · 24 December 2026

- 14 existing API tests passed. TypeScript, preview export and default web build passed.
- Node hosted the exported Pyodide runtime for an independent comparison with FastAPI TestClient.
  Seven scenarios matched on complete financial results, input summaries, warnings, errors and storage.
  The two Excel normalizations also matched. Checks include invalid input, a corrupt workbook,
  size and count limits, disabled persistence and recovery after errors.
- The desktop in-app browser exercised the real Web Worker, cancellation and retry, guided form,
  bundled samples, file picker, normalization alone and the fourth-file rejection.
  The Excel result was checked at 1366 and 390 CSS pixels. No POST requests appeared in the preview log.
- The [Cloudflare package](../cloudflare/README.md) uses the same browser engine.
  The public build includes software notices, same-origin connection restrictions and versioned
  runtime assets. Tests at mobile viewport sizes do not cover physical iOS and Android devices
  or network throttling. External API clients still use the separate FastAPI deployment.
