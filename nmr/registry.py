"""Explicit public allocations; importing a codec never modifies this tree."""

from .category import Category
from .types.cards import Cards
from .types.chess import Chess
from .types.chord import Chord
from .types.color import Color
from .types.fraction import Frac
from .types.go import Go
from .types.identifiers import Isbn, Upc
from .types.integer import Int
from .types.ip_address import IP
from .types.lat_long import LatLong
from .types.phone_number import Phone
from .types.sem_ver import Semver
from .types.string import String
from .types.temporal import Date, DateTime, Time
from .types.tune import Tune
from .types.uuid import Uuid

ROOT = Category(
    "",
    Category("pure", Category("math", Int, Frac)),
    Category(
        "real",
        Category("time", DateTime, Date, Time),
        LatLong,
    ),
    Category(
        "data",
        Category("address", IP, Phone),
        Category("register", Isbn, Upc),
        Category("id", String, Uuid, Semver),
    ),
    Category(
        "play",
        Category("game", Chess, Go, Cards),
        Category("music", Tune, Chord),
        Color,
    ),
)
