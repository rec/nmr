"""Refresh published names only after an intentional vocabulary change."""

import json
from pathlib import Path

from nmr.nmr import Nmr


def main() -> None:
    path = Path(__file__).parents[1] / "test" / "format.json"
    fixture = json.loads(path.read_bytes())
    engine = Nmr()
    fixture["vocabulary"] = engine.identifier
    for case in fixture["cases"]:
        result = engine.encode(case["input"], case["type"], case["scope"])
        if result.value != case["value"]:
            raise ValueError(f"Unexpected value change for {case['input']}")
        case["truename"] = result.truename
    path.write_bytes(
        (json.dumps(fixture, indent=2, ensure_ascii=False) + "\n").encode()
    )


if __name__ == "__main__":
    main()
