"""Cross-check the exported Pyodide bundle with local FastAPI, without a network API."""
from copy import deepcopy
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi.testclient import TestClient

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
os.environ.update(ALLOW_RUN_PERSISTENCE="false", PERSISTENCE_BACKEND="memory")
sys.path.insert(0, str(ROOT / "apps/api"))
from app.main import app

api = TestClient(app)
tests = ROOT / "apps/api/tests"
golden = json.loads((tests / "golden_cases.json").read_bytes())["cases"]
versions = ROOT / "tmp/browser-preview"
version = (versions / "current.txt").read_text().strip()
engine = versions / version / "engine" / version
names = ["Curve_swap.xlsx", "bond_storico.xlsx", "Bond_tURCO.xlsx"]
books = [(name, (ROOT / "examples/demo-data" / name).read_bytes()) for name in names]
requests = [case["request"] for case in golden]
demo = deepcopy(requests[0])
demo["valuation"]["spot_usdtry"] = 43.76
requests.append(demo)
custom = deepcopy(demo)
custom["valuation"]["options"].update(fx_rate_side="mid", include_breakdown=False, rounding_decimals=4)
custom["valuation"]["fx_forward_curve"]["interpolation"] = "loglinear"
requests.append(custom)
persist = deepcopy(demo)
persist["valuation"]["options"]["persist_run"] = True
requests.append(persist)
for budget, rate in [(100000, 0.05), (40000, 0.03)]:
    response = api.post("/import/excel", files=[("files", book) for book in books],
                        data={"usd_budget": budget, "usd_flat_rate": rate})
    assert response.status_code == 200
    requests.append(response.json()["normalized_request"])

for case, payload in zip(golden, requests):
    value = api.post("/run-valuation", json=payload).json()["result"]["npv_usd"]
    assert abs(value - case["expected"]["npv_usd"]) <= 1e-6

with BytesIO() as data:
    with ZipFile(data, "w", compression=ZIP_DEFLATED) as expanded:
        expanded.writestr("synthetic", bytes(48_000_001))
    (versions / "expanded.xlsx").write_bytes(data.getvalue())

response = subprocess.run(["node", str(HERE / "check.mjs"), str(engine)], check=True,
                          input=json.dumps(requests), text=True, stdout=subprocess.PIPE)
checks = json.loads(response.stdout)
for i, (payload, result) in enumerate(zip(requests, checks["values"], strict=True)):
    reference = api.post("/run-valuation", json=payload)
    assert reference.status_code == result["status"] == 200
    for key in ["result", "input_summary", "errors", "warnings", "storage"]:
        assert result["json"][key] == reference.json()[key], (i, key)
    assert not result["json"]["storage"]["persisted"]
    print(f"PASS {i + 1} - NPV {result['json']['result']['npv_usd']} USD, complete result matches")
for local, expected in zip(checks["imports"], requests[-2:], strict=True):
    assert local["status"] == 200
    assert local["json"]["normalized_request"]["valuation"] == expected["valuation"]
print("PASS 2 Excel normalizations, schema rejection, workbook guards and recovery")
