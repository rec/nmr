import pytest

from nmr.category import Category, label, route
from nmr.nmr import Nmr
from nmr.registry import ROOT
from nmr.types.fraction import Frac
from nmr.types.integer import Int
from nmr.types.temporal import Time
from nmr.types.uuid import Uuid


def test_category_and_type_names_are_unique_except_the_time_category_and_type() -> None:
    nodes = [(p, label(n).casefold()) for p, _, n in ROOT.nodes()]
    duplicates = {
        n: [p for p, k in nodes if k == n]
        for _, n in nodes
        if sum(k == n for _, k in nodes) > 1
    }
    assert duplicates == {"time": ["real:time", "real:time:time"]}


@pytest.mark.parametrize(
    "path", ["chess", "game:chess", "play:game:chess", ":play:game:chess"]
)
def test_lookup_accepts_omitted_parent_categories(path: str) -> None:
    assert ROOT.lookup(path) == ROOT.lookup("play:game:chess")


def test_growth_preserves_old_allocations() -> None:
    old = Category("root", Int, Time, Frac)
    new = Category("root", *old.children, Category("extra", Int))
    for i in range(100):
        assert old.resolve(route([0], i)) == new.resolve(route([0], i)) == (Int, i)
        assert new.resolve(route([3, 0], i)) == (Int, i)


def test_editing_a_lookup_result_cannot_change_other_routes() -> None:
    root = Category("", Category("math", Int))
    root.lookup("int")[1].append(2)
    assert root.lookup("math:int") == (Int, [0, 0])


def test_root_order_and_unassigned_slots() -> None:
    assert [label(i) for i in ROOT.children] == [
        "pure",
        "real",
        "data",
        "play",
    ]
    with pytest.raises(ValueError, match="unassigned"):
        ROOT.resolve(route([0, 3], 0))
    assert ROOT.resolve(route([0, 3], 0), browse=True)[0] is Int


@pytest.mark.parametrize("name", ["", "nested"])
def test_last_slot_is_reserved_for_categories_at_every_level(name: str) -> None:
    with pytest.raises(ValueError, match="last slot"):
        Category(name, Int, Time, Frac, Uuid)
    node = Category(name, Int, Time, Frac, Category("extra", Uuid))
    assert node.resolve(route([3, 0], 123)) == (Uuid, 123)


def test_unnamed_root_cannot_be_nested() -> None:
    with pytest.raises(ValueError, match="cannot be nested"):
        Category("nested", ROOT)


def test_browsing_unassigned_slots_uses_child_order() -> None:
    category = Category("root", Int, Time)
    assert category.resolve(3, browse=True) == (Time, 0)


def test_categories_store_immutable_ordered_children() -> None:
    category = Category("root", Int, Category("nested", Time))
    assert isinstance(category.children, tuple)
    assert list(category.leaves()) == [
        ("int", [0], Int),
        ("nested:time", [1, 0], Time),
    ]
    with pytest.raises(ValueError, match="frozen"):
        category.children = (Time,)


def test_categories_reject_invalid_children() -> None:
    with pytest.raises(ValueError, match="out of range"):
        Category("empty")
    with pytest.raises(ValueError, match="out of range"):
        Category("too many", Int, Int, Int, Int, Int)
    with pytest.raises(ValueError):
        Category("null", None)
    with pytest.raises(ValueError):
        Category("unrelated", str)
    with pytest.raises(ValueError, match="unique"):
        Category("duplicate", Int, Int)


def test_bare_time_selects_the_leaf_and_real_time_selects_the_category() -> None:
    assert ROOT.lookup("time") == (Time, [1, 0, 2])
    node, slots = ROOT.lookup("real:time")
    assert isinstance(node, Category)
    assert slots == [1, 0]


@pytest.mark.parametrize(
    "type_name,path",
    [
        ("ip", "data:address:ip"),
        ("phone", "data:address:phone"),
        ("isbn", "data:register:isbn"),
        ("upc", "data:register:upc"),
        ("uuid", "data:id:uuid"),
        ("semver", "data:id:semver"),
        ("string", "data:id:string"),
    ],
)
def test_data_types_use_their_requested_categories(type_name: str, path: str) -> None:
    assert Nmr().find_type(type_name)[0] == path


@pytest.mark.parametrize("category", ["computer", "contact"])
def test_removed_data_categories_are_not_available(category: str) -> None:
    with pytest.raises(ValueError, match="Unknown"):
        ROOT.lookup(category)


def test_routes_use_four_slots_at_every_depth() -> None:
    assert route([1, 2, 3], 7) == 1 + 4 * (2 + 4 * (3 + 4 * 7))
    assert len(ROOT.children) == 4
    assert all(
        len(n.children) <= 4 for _, _, n in ROOT.nodes() if isinstance(n, Category)
    )


@pytest.mark.parametrize("type_name", ["list", "record", "float"])
def test_removed_types_are_not_registered(type_name: str) -> None:
    engine = Nmr()
    with pytest.raises(ValueError, match="Unknown"):
        engine.find_type(type_name)
    with pytest.raises(ValueError, match="Unknown"):
        engine.encode("[]", type_name)
    with pytest.raises(ValueError, match="Unknown"):
        engine.decode(type_name + ":the")
