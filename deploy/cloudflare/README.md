# Cloudflare deployment

This package deploys the statically exported Next.js interface as an assets-only
Cloudflare Worker. The public FastAPI service runs on Render Free, where run
persistence is disabled and uploaded workbooks are processed in memory.

Use Node.js 22.19.0 or newer for Wrangler. From the repository root, build
the frontend and check the deployment without publishing it.

~~~powershell
npm ci --prefix apps/web
python scripts/prepare_cloudflare.py
cd deploy/cloudflare
npm ci
npm audit --audit-level=high
npm exec wrangler -- deploy --dry-run
~~~

To publish the prepared assets, run `npm exec wrangler -- deploy` in
`deploy/cloudflare`.

Override the API endpoint with `--api-base-url` or `BONDFX_PUBLIC_API_URL` when
needed. The default is the public Render service declared in `render.yaml`.
The generated frontend is staged under `.cloudflare-build/`.
