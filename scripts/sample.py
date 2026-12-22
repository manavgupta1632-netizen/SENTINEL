"""Fetch just the optional Santoku test fixture. See docs/DATASET.md for attribution."""

from urllib.request import Request, urlopen
from hashlib import sha256
from backend.app.vision.objects import SAMPLE, SAMPLE_SHA

if __name__ == "__main__":
    url = "https://upload.wikimedia.org/wikipedia/commons/5/58/Santoku_knife.jpg"
    if SAMPLE.exists():
        data = SAMPLE.read_bytes()
    else:
        request = Request(
            url,
            headers={"User-Agent": "SentinelAcademicDemo/1.0 (local research fixture)"},
        )
        with urlopen(request, timeout=60) as response:
            data = response.read(3000000)
    if sha256(data).hexdigest() != SAMPLE_SHA:
        raise ValueError(
            "Unexpected sample checksum. Existing files were left untouched."
        )
    if not SAMPLE.exists():
        with SAMPLE.open("xb") as output:
            output.write(data)
    print("Verified Santoku knife by Plonk420, CC BY-SA 2.5", SAMPLE)
