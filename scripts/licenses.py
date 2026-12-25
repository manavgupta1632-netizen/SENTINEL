"""Inventory locked package declarations from a synced Python environment."""
import csv
import json
import tomllib
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def declaration(name, version):
    try:
        info = metadata.metadata(name)
    except metadata.PackageNotFoundError:
        return "Not installed on this platform"
    if info["Version"] != version:
        raise ValueError(f"Sync locked environment for {name}")
    license_id = info.get("License-Expression") or info.get("License", "").strip()
    if license_id and len(license_id) < 100 and "\n" not in license_id:
        return license_id
    return " | ".join(
        c.split(" :: ")[-1]
        for c in info.get_all("Classifier", [])
        if c.startswith("License :: ") and not c.endswith("Approved")
    ) or "Review distribution notices"


def inventory():
    for pkg in tomllib.loads((ROOT / "uv.lock").read_text("utf8"))["package"]:
        if "registry" in pkg["source"]:
            name, version = pkg["name"], pkg["version"]
            yield "Python", name, version, declaration(name, version)
    packages = json.loads((ROOT / "frontend/package-lock.json").read_text("utf8"))
    for path, pkg in packages["packages"].items():
        if path:
            yield "npm", path.split("node_modules/")[-1], pkg["version"], pkg.get("license", "Review package notices")


if __name__ == "__main__":
    rows = sorted(set(inventory()))
    with (ROOT / "docs/DEPENDENCIES.csv").open("w", newline="", encoding="utf8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["ecosystem", "package", "version", "declared license or review status"])
        writer.writerows(rows)
    print(len(rows), "locked package versions")
