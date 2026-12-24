"""Build a standalone browser preview. Never call a hosting provider."""
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import urllib.request
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WEB = ROOT / "apps/web"
CACHE = ROOT / "tmp/browser-cache"
PREVIEW = ROOT / "tmp/browser-preview"
RUNTIME = HERE / "node_modules/pyodide"
ASSETS = ("pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "pyodide-lock.json", "python_stdlib.zip")


def wheel(spec):
    path = CACHE / spec["sha256"]
    if path.exists():
        data = path.read_bytes()
    else:
        with urllib.request.urlopen(spec["url"], timeout=45) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != spec["sha256"]:
        raise ValueError(f"Bad wheel checksum for {spec['url']}")
    if not path.exists():
        path.write_bytes(data)
    return io.BytesIO(data)


def bundle():
    CACHE.mkdir(parents=True, exist_ok=True)
    stream = io.BytesIO()
    with ZipFile(stream, "w") as archive:
        def add(name, data):
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)

        for spec in json.loads((HERE / "wheels.json").read_bytes()).values():
            with ZipFile(wheel(spec)) as source:
                for name in sorted(source.namelist()):
                    if not name.endswith("/"):
                        add(name, source.read(name))
        for rel in ("apps/api/app", "services/quant-engine/quant_engine"):
            base = ROOT / rel
            for path in sorted(base.rglob("*.py")):
                if path.name not in {"main.py", "_bundled_contracts.py"}:
                    add(path.relative_to(base.parent).as_posix(), path.read_bytes())
        schemas = {p.name: json.loads(p.read_bytes()) for p in sorted((ROOT / "contracts").glob("*.schema.json"))}
        add("app/_bundled_contracts.py", f"SCHEMAS = {schemas!r}\n")
        add("browser_engine.py", (HERE / "browser_engine.py").read_bytes())
    return stream.getvalue()


def notices():
    sections = [
        "BondFX browser runtime and third-party notices",
        "Pyodide 314.0.7 · Mozilla Public License 2.0\n"
        "Unmodified runtime. Source and build instructions available at\n"
        "https://github.com/pyodide/pyodide/tree/314.0.7\n"
        "CPython 3.14.2 source available at https://github.com/python/cpython/tree/v3.14.2",
    ]
    for label, path in [
        ("BondFX", ROOT / "LICENSE"),
        ("Pyodide", HERE / "licenses/Pyodide.txt"),
        ("Python", HERE / "licenses/Python.txt"),
        ("Next.js", WEB / "node_modules/next/license.md"),
        ("React", WEB / "node_modules/react/LICENSE"),
        ("React DOM", WEB / "node_modules/react-dom/LICENSE"),
    ]:
        sections.append(label + "\n" + path.read_text(encoding="utf-8"))
    for name, spec in json.loads((HERE / "wheels.json").read_bytes()).items():
        with ZipFile(wheel(spec)) as archive:
            for path in sorted(archive.namelist()):
                if ".dist-info/" in path and Path(path).name.upper().startswith(
                    ("LICENSE", "LICENCE", "COPYING", "NOTICE", "AUTHORS")
                ):
                    sections.append(name + " · " + path + "\n" + archive.read(path).decode("utf-8"))
    return "\n\n".join(sections)


def build():
    if not (RUNTIME / "pyodide.mjs").is_file():
        raise SystemExit("Install the runtime with npm ci --prefix deploy/browser")
    archive = bundle()
    digest = hashlib.sha256(archive + (HERE / "worker.mjs").read_bytes())
    for name in ASSETS:
        digest.update((RUNTIME / name).read_bytes())
    version = digest.hexdigest()[:16]
    env = dict(os.environ, NEXT_PUBLIC_BROWSER_ENGINE=version, NEXT_PUBLIC_PUBLIC_DEMO="true",
               NEXT_TELEMETRY_DISABLED="1")
    subprocess.run([shutil.which("npm.cmd" if os.name == "nt" else "npm"), "run", "build"],
                   cwd=WEB, env=env, check=True)
    # Keep preview assets outside the Cloudflare staging directory and public/.
    output = PREVIEW / version
    shutil.copytree(WEB / "out", output, dirs_exist_ok=True)
    (output / "notices.txt").write_text(notices(), encoding="utf-8")
    target = output / "engine" / version
    target.mkdir(parents=True, exist_ok=True)
    for name in ASSETS:
        shutil.copyfile(RUNTIME / name, target / name)
    shutil.copyfile(HERE / "worker.mjs", target / "worker.mjs")
    (target / "engine.zip").write_bytes(archive)
    (PREVIEW / "current.txt").write_text(version, encoding="utf-8")
    print("Local preview:", output)


if __name__ == "__main__":
    build()
