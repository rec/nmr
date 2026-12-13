import re
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile

import pytest

from nmr.browser_build import build_browser

spec = spec_from_file_location(
    "deploy", Path(__file__).resolve().parents[1] / "scripts/deploy.py"
)
assert spec is not None and spec.loader is not None
deploy = module_from_spec(spec)
spec.loader.exec_module(deploy)


def test_unrelated_files_stay_out_of_releases(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from shutil import copytree

    import nmr.browser_build

    package = tmp_path / "package"
    copytree(Path("nmr/web"), package / "web")
    (package / "web/recording.mp4").write_bytes(b"private")
    monkeypatch.setattr(
        nmr.browser_build, "__file__", str(package / "browser_build.py")
    )
    page = build_browser(tmp_path / "web")
    assert not page.with_name("recording.mp4").exists()
    (package / "web/app.js").write_bytes(b'import "./missing.mjs";')
    with pytest.raises(ValueError, match="missing.mjs"):
        build_browser(page.parent)
    assert page.is_file()


def test_interrupted_upload_never_replaces_public_index(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    commands = []

    def interrupt(command: list[str], check: bool) -> None:
        commands.append(command)
        if command[0] == "rsync":
            assert (Path(command[-2]) / "python.zip").is_file()
            raise OSError("upload interrupted")

    monkeypatch.setattr(deploy, "run", interrupt)
    with pytest.raises(OSError, match="upload interrupted"):
        deploy.Deploy().run()
    assert not any("index.html" in i[-1] for i in commands)


def test_browser_bundles_the_actual_core_and_pure_python_dependencies(
    tmp_path: Path,
) -> None:
    page = build_browser(tmp_path / "web")
    assert page.is_file()
    assert page.with_name("worker.js").is_file()
    assert page.with_name("truename-editor.mjs").is_file()
    assert page.with_name("music-notation.mjs").is_file()
    assert 'src="vexflow.js?v=' in page.read_bytes().decode()
    for name in [
        "vexflow.js",
        "vexflow-LICENSE.txt",
        "bravura-OFL.txt",
        "academico-OFL.txt",
    ]:
        assert page.with_name(name).read_bytes() == Path("nmr/web", name).read_bytes()
    assert (
        page.with_name(".htaccess").read_bytes()
        == Path("nmr/web/.htaccess").read_bytes()
    )
    with ZipFile(page.with_name("python.zip")) as archive:
        assert archive.read("nmr/nmr.py") == Path("nmr/nmr.py").read_bytes()
        assert archive.read("nmr/words.txt") == Path("nmr/words.txt").read_bytes()
        assert "chess/__init__.py" in archive.namelist()
        assert "chess/pgn.py" in archive.namelist()
        assert "chess/syzygy.py" not in archive.namelist()
        assert "semver/__init__.py" in archive.namelist()
        assert "phonenumbers/__init__.py" in archive.namelist()
        assert "phonenumbers/data/region_GB.py" in archive.namelist()
        assert "phonenumbers/shortdata/__init__.py" in archive.namelist()
        assert "phonenumbers/shortdata/region_GB.py" not in archive.namelist()
        assert not any(
            i.startswith("phonenumbers/geodata/") for i in archive.namelist()
        )
        assert "licenses/nmr/LICENSE" in archive.namelist()


def test_browser_supports_a_deployment_asset_base(tmp_path: Path) -> None:
    page = build_browser(tmp_path / "web", base_path="/nmr/")
    assert '<base href="/nmr/"' in page.read_bytes().decode()
    local = build_browser(tmp_path / "local")
    assert '<base href="./"' in local.read_bytes().decode()


def test_browser_assets_share_one_build_revision(tmp_path: Path) -> None:
    page = build_browser(tmp_path / "web")
    match = re.search(r"app\.js\?v=([0-9a-f]{16})", page.read_bytes().decode())
    assert match is not None
    revision = match.group(1)
    assert f"style.css?v={revision}" in page.read_bytes().decode()
    assert (
        f'preload" as="image" href="world-map.svg?v={revision}'
        in page.read_bytes().decode()
    )
    assert (
        page.with_name("world-map.svg").read_bytes()
        == Path("nmr/web/world-map.svg").read_bytes()
    )
    app = page.with_name("app.js").read_bytes().decode()
    assert f"./truename-editor.mjs?v={revision}" in app
    assert f"./tune.js?v={revision}" in app
    assert f"runtime.js?v={revision}" in app
    assert f"presentation.mjs?v={revision}" in app
    assert (
        f"worker.js?v={revision}" in page.with_name("runtime.js").read_bytes().decode()
    )
    worker = page.with_name("worker.js").read_bytes().decode()
    assert f"python.zip?v={revision}" in worker
    assert f"bridge.py?v={revision}" in worker
    assert 'id="workspace"' in page.read_bytes().decode()
    for name in ["clock-time.mjs", "count-runner.mjs", "value-display.mjs"]:
        assert f"{name}?v={revision}" in app
    display = page.with_name("value-display.mjs").read_bytes().decode()
    assert f"world-map.svg?v={revision}" in display
    with ZipFile(page.with_name("python.zip")) as archive:
        assert "nmr/web/value_display.py" in archive.namelist()


def test_changing_a_shipped_editor_changes_its_build_url(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    page = build_browser(tmp_path / "before")
    before = page.read_bytes().decode()
    assert build_browser(tmp_path / "same").read_bytes().decode() == before

    def copy_changed_editor(source: Path, destination: Path) -> None:
        copyfile(source, destination)
        if source.name == "truename-editor.mjs":
            destination.write_text(
                destination.read_bytes().decode() + "\n// Changed editor\n"
            )

    monkeypatch.setattr("nmr.browser_build.copyfile", copy_changed_editor)
    after = build_browser(tmp_path / "after")
    assert before != after.read_bytes().decode()
