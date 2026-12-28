# Cloudflare deployment

The [BondFX demo](https://simone-ragusini.trail-seahorse.workers.dev/en/projects/bondfx) serves static
assets on Cloudflare. A browser Web Worker loads Pyodide and performs valuation
and Excel normalization on the user's device. The demo runs independently
of FastAPI and has no remote API fallback.

## Build and verify without publishing

Use Python 3.12 with the API requirements, Node 22.19+ and npm. From the repository root:

~~~powershell
npm ci --prefix apps/web
npm ci --prefix deploy/browser --ignore-scripts
npm ci --prefix deploy/cloudflare
python scripts/prepare_cloudflare.py
python deploy/browser/check.py
cd deploy/cloudflare
npm exec wrangler -- deploy --dry-run
npm exec wrangler -- dev --local
~~~

Unset `BONDFX_PUBLIC_API_URL` for the standalone browser build. The generated
directory `.cloudflare-build/public` includes the Next.js export, versioned
runtime, license notices and `_headers`. The latter restricts connections
to the same origin and caches fingerprinted engine assets for a year.
See [browser checks](../browser/README.md) for the numerical test matrix.

## Release and recovery

The public portfolio serves a copy of the static build. Its project page opens
the simulator on demand. The original Cloudflare endpoint redirects visitors
to that page. Keep the redirect when updating the standalone deployment
and refresh the portfolio assets separately.

Record the current **version ID** with `npm exec wrangler -- deployments status`
in this directory. For an approved release run `npm exec wrangler -- deploy`.
Verify the active version, a fresh example run, workbook selection and the
Excel shortcut on the live URL. Check the three cash flows and technical JSON.
If needed, run `npm exec wrangler -- rollback <previous-version-id>`
and verify the restored version and its dependencies.

The optional `--api-base-url` argument to `scripts/prepare_cloudflare.py`
builds a separate HTTP-backed frontend. Never apply the standalone browser
headers to that build. The two profiles share the Python financial logic.
