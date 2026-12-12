"""Build a static browser tool containing the same Python codecs as the CLI."""

import re
from hashlib import sha256
from html import escape
from importlib import metadata, util
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile


def build_browser(destination: Path, base_path: str = "./") -> Path:
    destination.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination) as folder:
        stage = Path(folder)
        build_assets(stage, base_path)
        for name in (*ASSETS, "python.zip", "index.html"):
            (stage / name).replace(destination / name)
    return destination / "index.html"


def build_assets(destination: Path, base_path: str) -> None:
    package = Path(__file__).parent
    sources = [package / "web" / i for i in (*ASSETS, "index.html")]
    for source in sources:
        copyfile(source, destination / source.name)
    page = destination / "index.html"
    page.write_bytes(
        page.read_bytes().replace(
            b'<base href="./"', f'<base href="{escape(base_path)}"'.encode()
        )
    )
    archive_path = destination / "python.zip"
    with ZipFile(archive_path, "w", compression=ZIP_DEFLATED) as archive:
        for name, distribution_name in [
            ("nmr", "nmr"),
            ("chess", "chess"),
            ("semver", "semver"),
            ("phonenumbers", "phonenumberslite"),
        ]:
            spec = util.find_spec(name)
            if spec is None or spec.origin is None:
                raise ValueError(f"Missing browser dependency: {name}")
            root = Path(spec.origin).parent
            files = (
                [root / i for i in CORE]
                if name == "nmr"
                else sorted(root.rglob("*.py"))
            )
            for source in files:
                # The browser handles standard games and international numbers.
                # Keep the shortdata initializer imported by phonenumbers, but
                # omit its lazy regional tables for emergency and service codes.
                if name == "phonenumbers" and source.match("shortdata/region_*.py"):
                    continue
                if name == "chess" and source.name in {
                    "gaviota.py",
                    "syzygy.py",
                    "polyglot.py",
                }:
                    continue
                archive.write(source, Path(name) / source.relative_to(root))
            distribution = metadata.distribution(distribution_name)
            for entry in distribution.files or []:
                if "license" in entry.name.lower() or "copying" in entry.name.lower():
                    archive.write(
                        str(distribution.locate_file(entry)),
                        Path("licenses") / name / entry.name,
                    )
    assets = [destination / i.name for i in sources]
    digest = sha256(archive_path.read_bytes())
    for asset in assets:
        digest.update(asset.name.encode())
        digest.update(asset.read_bytes())
    revision = digest.hexdigest()[:16]
    for asset in assets:
        if asset.suffix not in {".html", ".js", ".mjs"} or asset.name == "vexflow.js":
            continue
        text = asset.read_bytes().decode()
        for name in REFERENCES.findall(text):
            if not (destination / name).is_file():
                raise ValueError(f"{asset.name} references missing asset {name}")
        revised = REFERENCES.sub(lambda m: m[0][:-1] + f'?v={revision}"', text)
        if revised != text:
            asset.write_bytes(revised.encode())


REFERENCES = re.compile(r'"(?:\./)?([\w.-]+\.(?:m?js|zip|py|css|svg|md))"')
ASSETS = """
.htaccess academico-OFL.txt app.js bravura-OFL.txt bridge.py clock-time.mjs
count-runner.mjs description.mjs help.js help.md music-notation.mjs presentation.mjs
runtime.js style.css truename-editor.mjs tune.js value-display.mjs vexflow-LICENSE.txt
vexflow-NOTICE.txt vexflow.js volume.js worker.js world-map.svg
""".split()
CORE = """
__init__.py category.py count_words.py nmr.py pack_numbers.py recognition.py
registry.py type_name.py words.py words.txt types/__init__.py types/bounded.py
types/cards.py types/chess.py types/chord.py types/color.py types/fraction.py
types/go.py types/identifiers.py types/integer.py types/ip_address.py types/lat_long.py
types/phone_number.py types/sem_ver.py types/string.py types/temporal.py types/tune.py
types/tune_count.py types/uuid.py web/__init__.py web/music_notation.py
web/value_display.py
""".split()
