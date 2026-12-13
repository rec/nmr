from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

spec = spec_from_file_location(
    "remove_homophones",
    Path(__file__).resolve().parents[1] / "scripts/remove_homophones.py",
)
assert spec is not None and spec.loader is not None
remove_homophones = module_from_spec(spec)
spec.loader.exec_module(remove_homophones)


def test_homophone_filter_retains_the_first_word_in_vocabulary_order() -> None:
    words = ["sea", "keep", "see", "bee", "be"]
    assert remove_homophones.without_homophones(
        words, [["see", "sea"], ["be", "bee", "missing"]]
    ) == [
        "sea",
        "keep",
        "bee",
    ]
