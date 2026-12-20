from semver import Version

from ..pack_numbers import Packer
from ..type_name import TypeNamer


class Semver(TypeNamer):
    label = "semver"
    description = "Semantic version in major.minor.patch form"

    @staticmethod
    def str_to_index(value: str) -> int:
        version = Version.parse(value.removeprefix("v"))
        if version.build is not None:
            raise ValueError("Semantic versions cannot include build metadata")
        if version.prerelease is not None:
            raise ValueError("Semantic versions cannot include a prerelease suffix")
        return PACKER.pack(version.major, version.minor, version.patch)

    @staticmethod
    def index_to_str(index: int, browse: bool = False) -> str:
        major, minor, patch = PACKER.unpack(index)
        return f"{major}.{minor}.{patch}"


PACKER = Packer(count=3)
