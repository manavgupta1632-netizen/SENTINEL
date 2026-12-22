"""Optional public test data. Only fetch the byte ranges needed for the documented excerpts."""

from pathlib import Path
from urllib.request import Request, urlopen
import gzip

ROOT = Path(__file__).resolve().parents[1] / "datasets/cctv"
BASE = "https://homepages.inf.ed.ac.uk/rbf/CAVIARDATA"
DASCI = "https://raw.githubusercontent.com/ari-dasci/OD-WeaponDetection/master/Knife_detection/"


def fetch(url, relative, region=None):
    dest = ROOT / relative
    dest.parent.mkdir(parents=True, exist_ok=True)
    if (
        dest.exists()
        and dest.stat().st_size
        and (not region or dest.stat().st_size >= region[1] - region[0] + 1)
    ):
        return
    if dest.exists():
        raise ValueError(f"Check incomplete local file before retrying: {dest}")
    headers = (
        {"Accept-Encoding": "gzip"} if not region else {"Range": "bytes=%d-%d" % region}
    )
    with urlopen(Request(url, headers=headers), timeout=240) as response:
        data = response.read()
        if response.headers.get("Content-Encoding") == "gzip":
            data = gzip.decompress(data)
        if region:
            start, end = region
            if response.status == 200:
                data = data[start : end + 1]
            elif not response.headers.get("Content-Range", "").startswith(
                f"bytes {start}-"
            ):
                raise ValueError("Unrecognized range")
            if len(data) != end - start + 1:
                raise ValueError(f"Truncated response for {relative}")
        with dest.open("xb") as f:
            f.write(data)
        print(relative, len(data), flush=True)


def main():
    for scene, annotation, series, end in [
        ("Walk1", "wk1gt", 1, 1599999),
        ("Browse2", "br2gt", 1, 1699999),
        ("OneLeaveShopReenter1front", "folsr1gt", 2, 2301406),
    ]:
        base = f"{BASE}{series}/{scene}/"
        fetch(base + annotation + ".xml", "ref-" + annotation + ".xml")
        fetch(
            base + scene + ".mpg",
            "whole-shop.mpg" if series == 2 else "ref-" + scene + ".mpg",
            (0, end),
        )
    fetch(BASE + "1/Browse2/Browse2.mpg", "Browse2-6000000.part", (6000000, 7999999))
    names = [
        f"KravMagaTraining{i:03d}.jpg"
        for i in [0, 19, 49, 51, 55, 76, 94, 105, 115, 119, 139, 156, 167]
    ]
    names.extend(f"DSC_000{i}{suffix}.JPG" for i in (1, 2, 3) for suffix in ("", "1"))
    for name in names:
        label = Path(name).stem + ".xml"
        fetch(DASCI + "Images/" + name, "dasci/" + name)
        fetch(DASCI + "annotations/" + label, "dasci/" + label)


if __name__ == "__main__":
    main()
