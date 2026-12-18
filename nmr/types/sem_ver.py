from semver import Version

from ..pack_numbers import Packer, rank_digits, unrank_digits
from ..type_name import TypeNamer


class Semver(TypeNamer):
    label = "semver"
    description = "Semantic version with optional prerelease"

    @staticmethod
    def str_to_index(value: str) -> int:
        version = Version.parse(value.removeprefix("v"))
        if version.build is not None:
            raise ValueError("Semantic versions cannot include build metadata")
        pre = prerelease_index(version.prerelease or "")
        return PACKER.pack(version.major, version.minor, version.patch, pre)

    @staticmethod
    def index_to_str(index: int, browse: bool = False) -> str:
        major, minor, patch, pre = PACKER.unpack(index)
        prerelease = prerelease_string(pre)
        if browse and prerelease:
            prerelease = ".".join(
                str(int(i)) if i.isascii() and i.isdigit() else i or "0"
                for i in prerelease.split(".")
            )
        value = f"{major}.{minor}.{patch}"
        if prerelease:
            value += "-" + prerelease
        Version.parse(value)
        return value


def prerelease_index(value: str) -> int:
    return rank_digits([ALPHABET.index(i) for i in value], len(ALPHABET))


def prerelease_string(index: int) -> str:
    return "".join(ALPHABET[i] for i in unrank_digits(index, len(ALPHABET)))


ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-."
PACKER = Packer(count=4)
