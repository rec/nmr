"""Four-way routing. The last slot can be empty or a category, never a leaf."""

from __future__ import annotations

from collections.abc import Iterator
from functools import cached_property

from pydantic import BaseModel, ConfigDict, model_validator

from .type_name import TypeNamer

RADIX = 4


class Category(BaseModel, frozen=True):
    name: str
    children: tuple[Category | type[TypeNamer], ...]

    def __init__(self, name: str, *children: Category | type[TypeNamer]) -> None:
        super().__init__(name=name, children=children)

    @model_validator(mode="after")
    def validate_children(self) -> Category:
        if not 1 <= len(self.children) <= RADIX:
            raise ValueError(
                f"Child count {len(self.children)} is out of range 1..{RADIX}"
            )
        if len(self.children) == RADIX and not isinstance(self.children[-1], Category):
            raise ValueError("The last slot can never be a leaf")
        if any(isinstance(i, Category) and not i.name for i in self.children):
            raise ValueError("The unnamed root cannot be nested inside a category")
        labels = [label(i) for i in self.children]
        if len(labels) != len(set(labels)):
            raise ValueError("Sibling names must be unique")
        return self

    def leaves(
        self, prefix: str = ""
    ) -> Iterator[tuple[str, list[int], type[TypeNamer]]]:
        for path, slots, node in self.nodes(prefix):
            if not isinstance(node, Category):
                yield path, slots, node

    def nodes(
        self, prefix: str = ""
    ) -> Iterator[tuple[str, list[int], Category | type[TypeNamer]]]:
        for slot, child in enumerate(self.children):
            path = f"{prefix}{label(child)}"
            yield path, [slot], child
            if isinstance(child, Category):
                for name, slots, node in child.nodes(path + ":"):
                    yield name, [slot, *slots], node

    def lookup(self, path: str) -> tuple[Category | type[TypeNamer], list[int]]:
        if not path:
            return self, []
        path = path.removeprefix(":")
        matches = self._paths.get(path, [])
        # Bare time names the leaf; real:time still addresses its category.
        if path == "time" and len(matches) > 1:
            matches = [(n, s) for n, s in matches if not isinstance(n, Category)]
        if len(matches) != 1:
            raise ValueError(f"Unknown or ambiguous category or type: {path}")
        node, slots = matches[0]
        return node, list(slots)

    @cached_property
    def _paths(self) -> dict[str, list[tuple[Category | type[TypeNamer], list[int]]]]:
        """Index only valid suffixes. Never cache arbitrary input strings."""
        paths: dict[str, list[tuple[Category | type[TypeNamer], list[int]]]] = {}
        for path, slots, node in self.nodes():
            while path:
                paths.setdefault(path, []).append((node, slots))
                path = path.partition(":")[2]
        return paths

    def resolve(self, index: int, browse: bool = False) -> tuple[type[TypeNamer], int]:
        codec, local, _ = self.resolve_path(index, browse)
        return codec, local

    def resolve_path(
        self, index: int, browse: bool = False
    ) -> tuple[type[TypeNamer], int, list[int]]:
        if index < 0:
            raise ValueError("Expected a nonnegative index")
        node: Category | type[TypeNamer] = self
        slots = []
        while isinstance(node, Category):
            index, slot = divmod(index, RADIX)
            if slot >= len(node.children):
                if not browse:
                    raise ValueError("Truename selects an unassigned category slot")
                slot %= len(node.children)
            slots.append(slot)
            node = node.children[slot]
        return node, index, slots

    model_config = ConfigDict(arbitrary_types_allowed=True)


def label(node: Category | type[TypeNamer]) -> str:
    return node.name if isinstance(node, Category) else node.label


def route(slots: list[int], index: int) -> int:
    if index < 0:
        raise ValueError("Expected a nonnegative index")
    for slot in reversed(slots):
        index = slot + RADIX * index
    return index
