"""Compare revisions with python -m scripts.measure_resources in a fresh process."""

import json
import tracemalloc
from pathlib import Path
from tempfile import TemporaryDirectory
from time import process_time
from zipfile import ZipFile

from nmr.browser_build import build_browser
from nmr.web import bridge


def main() -> None:
    request = json.dumps({"value": "156066964"})
    name = json.loads(bridge.count(request))["truename"]
    preview = json.dumps({"value": name, "absolute": True})
    tracemalloc.start()
    start = process_time()
    bridge.preview_truename(preview)
    elapsed = process_time() - start
    retained, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"First preview (traced) {elapsed:.4f}s CPU, {retained=} {peak=} bytes")

    start = process_time()
    for index in range(156066964, 156067164):
        item = json.loads(bridge.count(json.dumps({"value": str(index)})))
        bridge.preview_truename(json.dumps({"value": item["truename"]}))
    print(f"200 Count conversions and previews {process_time() - start:.4f}s CPU")

    with TemporaryDirectory() as directory:
        start = process_time()
        folder = Path(directory)
        build_browser(folder)
        elapsed = process_time() - start
        size = sum(i.stat().st_size for i in folder.iterdir())
        with ZipFile(folder / "python.zip") as archive:
            unpacked = sum(i.file_size for i in archive.infolist())
        print(
            f"Build {elapsed:.4f}s CPU, {size} bytes, unpacked Python {unpacked} bytes"
        )


if __name__ == "__main__":
    main()
