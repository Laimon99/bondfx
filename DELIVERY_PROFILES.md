# Delivery profiles

BondFX keeps the valuation core independent from its delivery channel.

## Hosted web profile

Cloudflare serves the Next.js export and versioned Pyodide assets. A Web
Worker runs the Python engine in the visitor's browser. Guided inputs and
Excel files stay on the device, and the demo saves no run history.

The separate FastAPI service on Render remains available to API clients.
See the [Cloudflare build guide](deploy/cloudflare/README.md) for the
browser build and optional HTTP-backed profile. The API configuration
is in [render.yaml](render.yaml).

## Local web profile (recommended for development)

The reproducible local stack is:

~~~powershell
docker compose up --build
~~~

- Web UI: http://localhost:3000
- API: http://localhost:8000
- API docs: http://localhost:8000/docs
- Persistence: in memory by default

This is the reproducible path documented in the root README and exercised by
the public smoke test.

## Desktop profile (optional)

The Electron shell is an optional Windows packaging experiment. It reuses the
same static web application and FastAPI service; it does not contain a second
valuation implementation.

For development, start the web profile, then:

~~~powershell
cd apps/desktop
npm ci
$env:TOOL_BOND_WEB_URL="http://localhost:3000"
npm start
~~~

Node.js 22.12 or newer is required. The standalone Windows build is outside the
primary public quality gate and should be treated as an experimental artifact.
