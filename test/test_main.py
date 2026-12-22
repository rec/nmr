import io
from pathlib import Path

import pytest
from pytest import MonkeyPatch

from nmr._main import Browse, Decode, Encode, Main, main


def test_export_preserves_original_and_existing_files(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    source = tmp_path / "source"
    source.write_bytes(b"# original\na\nb\n")
    target = tmp_path / "alias"
    target.hardlink_to(source)
    for path in (source, target):
        with pytest.raises(ValueError, match="input vocabulary"):
            Main(word_file=source, word_count=1, export_words=path).run(
                io.StringIO(), io.StringIO(), io.StringIO()
            )
    assert source.read_bytes() == b"# original\na\nb\n"
    old = tmp_path / "export"
    old.write_bytes(b"old")

    def fail(path: Path, data: bytes) -> None:
        path.write_text("partial")
        raise OSError("disk full")

    monkeypatch.setattr(Path, "write_bytes", fail)
    with pytest.raises(OSError, match="disk full"):
        Main(word_file=source, export_words=old).run(
            io.StringIO(), io.StringIO(), io.StringIO()
        )
    assert old.read_bytes() == b"old"


def test_streams_preserve_hashes_and_report_each_error() -> None:
    output, errors = io.StringIO(), io.StringIO()
    status = Main(command=Encode(), type_name="frac").run(
        io.StringIO("1/2\nbad#input\n0/0\n"), output, errors
    )
    assert status == 1
    assert len(output.getvalue().splitlines()) == 2
    assert "ERROR:" in errors.getvalue()


def test_inferred_decoding_requires_a_canonical_name() -> None:
    output, errors = io.StringIO(), io.StringIO()
    assert Main().run(io.StringIO("pure:to\n"), output, errors) == 1
    assert output.getvalue() == ""


def test_list_types_prints_truenames_without_parent_categories() -> None:
    output = io.StringIO()
    assert Main(list_types=True).run(io.StringIO(), output, io.StringIO()) == 0
    names = [i.split("\t", 1)[0] for i in output.getvalue().splitlines()]
    assert "chess" in names
    assert all(":" not in i for i in names)


def test_tune_cli_encodes_and_decodes_the_exact_phrase() -> None:
    output, errors = io.StringIO(), io.StringIO()
    assert (
        Main(command=Encode(), type_name="tune", value=["@1 2@1/2 r@1/3 -1@2/3"]).run(
            io.StringIO(), output, errors
        )
        == 0
    )
    truename = output.getvalue().strip()
    decoded = io.StringIO()
    assert (
        Main(command=Decode(), value=[truename]).run(io.StringIO(), decoded, errors)
        == 0
    )
    assert decoded.getvalue().strip() == "@1 2@1/2 r@1/3 -1@2/3"
    assert errors.getvalue() == ""


def test_vocabulary_export_and_info(tmp_path: Path) -> None:
    import json

    from nmr.words import Words

    output, errors = io.StringIO(), io.StringIO()
    assert Main(vocabulary_info=True).run(io.StringIO(), output, errors) == 0
    info = json.loads(output.getvalue())
    assert info["words"] == 1628
    target = tmp_path / "words.txt"
    assert Main(export_words=target).run(io.StringIO(), output, errors) == 0
    assert Words(target).words == Words().words
    assert Words(target).identifier != info["identifier"]


def test_json_pipeline_exposes_canonical_value_and_type() -> None:
    import json

    output, errors = io.StringIO(), io.StringIO()
    status = Main(
        command=Encode(), type_name="date", value=["2000-02-29"], json_output=True
    ).run(io.StringIO(), output, errors)
    assert status == 0
    result = json.loads(output.getvalue())
    assert result["value"] == "2000-02-29"
    assert result["type"] == "date"
    assert result["canonical"] is True
    assert result["center_on_zoot"] is True
    assert result["truename"] == "date:or music"
    assert "name" not in result


def test_json_output_records_uncentered_dates() -> None:
    import json

    output = io.StringIO()
    status = Main(
        command=Decode(), value=["date:the"], json_output=True, center_on_zoot=False
    ).run(io.StringIO(), output, io.StringIO())
    assert status == 0
    result = json.loads(output.getvalue())
    assert result["value"] == "0001-01-01"
    assert result["center_on_zoot"] is False


def test_browsing_prints_canonical_truename_to_stderr() -> None:
    output, errors = io.StringIO(), io.StringIO()
    assert (
        Main(command=Browse(), value=["pure:to"]).run(io.StringIO(), output, errors)
        == 0
    )
    assert output.getvalue().strip() == "0"
    assert "Canonical truename: pure:the" in errors.getvalue()


@pytest.mark.parametrize(
    "args",
    [
        ["encode", "--type", "chess", "e4", "e5", "Nf3"],
        ["encode", "chess:", "e4", "e5", "Nf3"],
        ["encode", "chess:e4", "e5", "Nf3"],
        ["--type", "chess", "e4", "e5", "Nf3"],
        ["chess:e4", "e5", "Nf3"],
        ["e4", "e5", "Nf3"],
    ],
)
def test_chess_encoding_accepts_a_type_flag_prefix_or_unique_match(
    args: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(args) == 0
    result = capsys.readouterr()
    assert result.out == "chess:in here\n"
    assert result.err == ""


@pytest.mark.parametrize(
    "args,diagnostic",
    [
        (["zzqx"], "No matching type"),
        (["e4", "e5"], "Multiple matching types: chess, go"),
        (["chess:in", "in"], "A truename cannot repeat words"),
    ],
)
def test_inference_reports_invalid_and_ambiguous_inputs(
    args: list[str], diagnostic: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(args) == 1
    result = capsys.readouterr()
    assert result.out == ""
    assert diagnostic in result.err


def test_inference_uses_the_selected_vocabulary(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    words = tmp_path / "words.txt"
    words.write_text("encode\ndecode\nbrowse\nbuild\n")
    assert main(["--word-file", str(words), "int:encode"]) == 0
    assert capsys.readouterr().out == "0\n"


def test_a_command_word_after_the_first_positional_is_part_of_the_value(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["--type", "string", "-1", "encode"]) == 0
    name = capsys.readouterr().out.strip()
    assert main([name]) == 0
    assert capsys.readouterr().out == "-1 encode\n"


def test_build_rejects_positional_input(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["build", "example"]) == 1
    assert "Use --destination" in capsys.readouterr().err


def test_conversion_commands_join_positional_arguments(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["encode", "--type", "chess", "e4", "e5", "Nf3"]) == 0
    assert capsys.readouterr().out == "chess:in here\n"
    assert main(["decode", "chess:in", "here"]) == 0
    assert capsys.readouterr().out == "e2e4 e7e5 g1f3\n"
    assert main(["chess:in", "here"]) == 0
    assert capsys.readouterr().out == "e2e4 e7e5 g1f3\n"
    assert main(["browse", "pure:to"]) == 0
    result = capsys.readouterr()
    assert result.out == "0\n"
    assert result.err == "Canonical truename: pure:the\n"
    assert main(["decode", "missing:the"]) == 1
    assert "Unknown" in capsys.readouterr().err


@pytest.mark.parametrize("value", ["", "  word  # tag  ", "--flag"])
def test_encode_preserves_a_single_positional_argument(
    value: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["encode", "--type", "string", "--", value]) == 0
    name = capsys.readouterr().out.rstrip("\n")
    assert main(["decode", name]) == 0
    assert capsys.readouterr().out == value + "\n"
