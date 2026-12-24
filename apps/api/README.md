# BondFX API

FastAPI transport, validation, Excel normalization and orchestration for the
BondFX educational PoC.

## Run locally

From the repository root, run these commands in PowerShell with Python 3.12
and port 8000 available.

~~~powershell
cd apps/api
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:PERSISTENCE_BACKEND="memory"
python -m uvicorn app.main:app --reload --port 8000
~~~

Interactive documentation is available at http://localhost:8000/docs.

## Endpoints

- GET /health
- GET /meta
- POST /run-valuation
- GET /runs/{run_id}
- POST /import/excel

The Excel endpoint accepts modern .xlsx and .xlsm files and maps supported demo
layouts to RunValuationRequest.

## Tests

~~~powershell
$env:PERSISTENCE_BACKEND="memory"
.venv\Scripts\python.exe -m unittest discover -s tests -v
~~~

The suite uses only synthetic fixtures from ../../examples/demo-data.

## Deployment

The public demo runs the Python engine in the browser. The separate Render
service is suspended. The [Render configuration](../../render.yaml) is
retained for reference. It uses in-memory storage and disables run persistence.
