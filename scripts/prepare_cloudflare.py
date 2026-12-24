"""Build the assets-only Cloudflare frontend for the public demo."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys


REPO_ROOT = Path(__file__).resolve().parents[1]
BUILD_ROOT = REPO_ROOT / ".cloudflare-build"
PUBLIC_ROOT = BUILD_ROOT / "public"
BROWSER = REPO_ROOT / "deploy/browser"
PREVIEW = REPO_ROOT / "tmp/browser-preview"


def copy_tree(source: Path, destination: Path) -> None:
    shutil.copytree(
        source,
        destination,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "tests"),
    )


def remove_readonly(func, path, _exc_info) -> None:
    """Allow replacement of generated files on Windows/OneDrive workspaces."""
    os.chmod(path, stat.S_IWRITE)
    func(path)


def build_web(api_base_url: str) -> None:
    env = os.environ.copy()
    env.pop("NEXT_PUBLIC_BROWSER_ENGINE", None)
    env["NEXT_PUBLIC_API_BASE_URL"] = api_base_url
    env["NEXT_PUBLIC_PUBLIC_DEMO"] = "true"
    npm = shutil.which("npm")
    if npm is None:
        raise SystemExit("npm is required to build the Cloudflare demo.")
    subprocess.run([npm, "run", "build"], cwd=REPO_ROOT / "apps" / "web", env=env, check=True)


def prepare(*, skip_web_build: bool, api_base_url: str | None) -> None:
    if not skip_web_build:
        if api_base_url:
            build_web(api_base_url)
        else:
            subprocess.run([sys.executable, str(BROWSER / "build.py")], check=True)

    web_output = REPO_ROOT / "apps" / "web" / "out"
    if not web_output.is_dir():
        raise SystemExit("Missing apps/web/out. Run without --skip-web-build first.")

    version = None
    if not api_base_url:
        version = (PREVIEW / "current.txt").read_text(encoding="utf-8").strip()
        if not re.fullmatch(r"[a-f0-9]{16}", version):
            raise SystemExit("Invalid browser bundle version")
        if (web_output / "index.html").read_bytes() != (PREVIEW / version / "index.html").read_bytes():
            raise SystemExit("Rebuild without --skip-web-build to synchronize the browser engine.")
    elif "In-browser Python" in (web_output / "index.html").read_text(encoding="utf-8"):
        raise SystemExit("Rebuild the API frontend without --skip-web-build.")

    if BUILD_ROOT.exists():
        resolved_build_root = BUILD_ROOT.resolve()
        if resolved_build_root.parent != REPO_ROOT.resolve():
            raise SystemExit(f"Refusing to replace unexpected path: {resolved_build_root}")
        shutil.rmtree(resolved_build_root, onexc=remove_readonly)
    copy_tree(web_output, PUBLIC_ROOT)
    if version:
        bundle = PREVIEW / version
        copy_tree(bundle / "engine" / version, PUBLIC_ROOT / "engine" / version)
        shutil.copyfile(bundle / "notices.txt", PUBLIC_ROOT / "notices.txt")
        shutil.copyfile(REPO_ROOT / "deploy/cloudflare/_headers", PUBLIC_ROOT / "_headers")

    file_count = sum(1 for path in BUILD_ROOT.rglob("*") if path.is_file())
    print(f"Prepared {file_count} static files in {BUILD_ROOT}")
    print(f"Frontend API target: {api_base_url}" if api_base_url else f"Browser engine: {version}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-web-build", action="store_true")
    parser.add_argument(
        "--api-base-url",
        default=os.getenv("BONDFX_PUBLIC_API_URL"),
    )
    args = parser.parse_args()
    prepare(skip_web_build=args.skip_web_build, api_base_url=args.api_base_url)
