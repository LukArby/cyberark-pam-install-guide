#!/usr/bin/env python3
"""Repository checks: links and anchors resolve, only example values are used, the
diagrams are up to date."""
import importlib.util
import re
import sys
import xml.dom.minidom
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
errors = []

# 1. relative Markdown links (and their #anchors) resolve
def anchors(md):
    out = set()
    for line in md.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            title = line.lstrip("#").strip().lower()
            out.add(re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", title)))
    return out


for md in ROOT.rglob("*.md"):
    if ".git" in md.parts:
        continue
    for target, anchor in re.findall(r"\]\(([^)#\s]*)(#[^)\s]*)?\)", md.read_text(encoding="utf-8")):
        if re.match(r"^[a-z]+://", target) or target.startswith("mailto:"):
            continue
        dest = (md.parent / target) if target else md
        if not dest.exists():
            errors.append(f"{md.relative_to(ROOT)}: broken link -> {target}")
        elif anchor and dest.suffix == ".md" and anchor[1:] not in anchors(dest):
            errors.append(f"{md.relative_to(ROOT)}: no heading for {target}{anchor}")


# 2. only documentation address ranges and example names
private = re.compile(r"\b(?:192\.168|10\.\d+|172\.(?:1[6-9]|2\d|3[01]))\.\d+\.\d+\b")
for f in ROOT.rglob("*"):
    if not f.is_file() or ".git" in f.parts or f.suffix in {".svg", ".drawio", ".pyc"} or f.name == "check_repo.py":
        continue
    for n, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if private.search(line):
            errors.append(f"{f.relative_to(ROOT)}:{n}: private address, use 192.0.2.x")

# 3. the diagrams are what tools/make_diagrams.py produces
spec = importlib.util.spec_from_file_location("make_diagrams", ROOT / "tools" / "make_diagrams.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
for d in mod.DIAGRAMS:
    for ext, render in ((".svg", mod.svg), (".drawio", mod.drawio)):
        f = ROOT / "docs" / "images" / (d["name"] + ext)
        if not f.exists() or f.read_text(encoding="utf-8") != render(d):
            errors.append(f"docs/images/{f.name}: out of date, run tools/make_diagrams.py")
        else:
            xml.dom.minidom.parse(str(f))

for e in errors:
    print("ERROR:", e)
print("check_repo:", "FAILED" if errors else "ok")
sys.exit(1 if errors else 0)
