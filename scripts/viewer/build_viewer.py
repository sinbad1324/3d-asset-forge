#!/usr/bin/env python3
"""Build a self-contained offline HTML 3D viewer for a rigged ant GLB + spec JSON.

Usage:
    python build_viewer.py <rigged.glb> <spec.json> <out.html> [title]
"""

import base64
import html
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


def run_cmd(cmd_args, cwd: Path) -> None:
    is_win = os.name == "nt"
    cmd = subprocess.list2cmdline(cmd_args) if is_win else cmd_args
    subprocess.run(cmd, cwd=str(cwd), shell=is_win, check=True)


def main() -> int:
    if len(sys.argv) < 4 or len(sys.argv) > 5:
        print("Usage: python build_viewer.py <rigged.glb> <spec.json> <out.html> [title]", file=sys.stderr)
        return 2

    glb_path = Path(sys.argv[1]).resolve()
    spec_path = Path(sys.argv[2]).resolve()
    out_path = Path(sys.argv[3]).resolve()
    title = sys.argv[4] if len(sys.argv) == 5 else f"{glb_path.stem} - Ant Rig Viewer"

    script_dir = Path(__file__).resolve().parent
    viewer_src = script_dir / "viewer_main.js"
    limits_src = script_dir / "joint_limits.js"

    for label, p in [
        ("GLB", glb_path),
        ("spec JSON", spec_path),
        ("viewer_main.js", viewer_src),
        ("joint_limits.js", limits_src),
    ]:
        if not p.is_file():
            print(f"Error: {label} not found: {p}", file=sys.stderr)
            return 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    work_dir = out_path.parent / "_viewer_build"
    work_dir.mkdir(parents=True, exist_ok=True)

    # Downloads three + esbuild once (about 60 MB: ask the user first) if node_modules is missing
    node_modules = work_dir / "node_modules"
    if not (node_modules / "three").is_dir() or not (node_modules / "esbuild").is_dir():
        if not (work_dir / "package.json").is_file():
            run_cmd(["npm", "init", "-y"], work_dir)
        run_cmd(["npm", "install", "three@0.187.0", "esbuild@0.28.2"], work_dir)

    # Copy viewer_main.js and sibling ES modules (e.g. joint_limits.js) into _viewer_build
    # so esbuild resolves both local imports and node_modules cleanly
    for js_file in script_dir.glob("*.js"):
        shutil.copy2(js_file, work_dir / js_file.name)

    esbuild_rel = r".\node_modules\.bin\esbuild.cmd" if os.name == "nt" else "./node_modules/.bin/esbuild"
    run_cmd(
        [
            esbuild_rel,
            "viewer_main.js",
            "--bundle",
            "--format=iife",
            "--minify",
            "--outfile=bundle.js",
        ],
        work_dir,
    )

    bundle_js = (work_dir / "bundle.js").read_text(encoding="utf-8")
    glb_b64 = base64.b64encode(glb_path.read_bytes()).decode("ascii")
    spec_obj = json.loads(spec_path.read_text(encoding="utf-8"))

    # Escape sequences that could close an inline <script> tag prematurely
    spec_json = (
        json.dumps(spec_obj, separators=(",", ":"))
        .replace("</", "<\\/")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )
    safe_bundle = re.sub(r"</(script)", r"<\/\1", bundle_js, flags=re.IGNORECASE)
    safe_title = html.escape(title, quote=True)

    html_doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{safe_title}</title>
<style>
html, body {{ margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; background: #23252a; color: #e6e8ec; }}
canvas {{ display: block; width: 100%; height: 100%; }}
</style>
</head>
<body>
<script>
window.__GLB_B64__ = "{glb_b64}";
window.__SPEC__ = {spec_json};
</script>
<script>
{safe_bundle}
</script>
</body>
</html>
"""

    out_path.write_text(html_doc, encoding="utf-8")
    size_kb = out_path.stat().st_size / 1024.0
    print(f"Wrote {out_path} ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
