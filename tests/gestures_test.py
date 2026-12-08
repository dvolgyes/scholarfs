from errno import EEXIST, ENOENT, EROFS

import pytest

from scholarfs.errors import FsError
from scholarfs.state.change import Change
from scholarfs.state.collection import Collection
from scholarfs.state.gestures.classify import classify
from scholarfs.state.gestures.move import move
from scholarfs.state.gestures.remove import remove
from scholarfs.state.label import Label
from scholarfs.state.library import Library
from scholarfs.state.view import Kind, View

P = "c" * 40
EXITS = [
    (Kind.POSITIVE, Label.POSITIVE, Label.HIDDEN),
    (Kind.RECOMMENDATION, None, Label.HIDDEN),
    (Kind.NEGATIVE, Label.NEGATIVE, None),
    (Kind.HIDDEN, Label.HIDDEN, None),
]


def library(**labels: dict[str, Label]) -> Library:
    return Library(
        collections={k: Collection(papers=dict(v)) for k, v in labels.items()}
    )


def apply(state: Library, changes: list[Change]) -> Library:
    for change in changes:
        state.apply(change)
    return state


def test_find_resolves_sibling_names() -> None:
    state = library(x={}, **{"y-hidden": {}})
    assert View.find("x", state) == View("x", Kind.POSITIVE)
    assert View.find("x-negative-sample", state) == View("x", Kind.NEGATIVE)
    assert View.find("x-recommendation", state) == View("x", Kind.RECOMMENDATION)
    assert View.find("y-hidden", state) == View("y-hidden", Kind.POSITIVE)
    assert View.find("z-hidden", state) is None
    assert View("x", Kind.HIDDEN).name == "x-hidden"


def test_classify_sets_label_and_refuses_repeat() -> None:
    state = library(x={})
    apply(state, classify(state, View("x", Kind.NEGATIVE), P))
    assert state.label("x", P) is Label.NEGATIVE
    with pytest.raises(FsError) as err:
        classify(state, View("x", Kind.NEGATIVE), P)
    assert err.value.code == EEXIST


def test_classify_moves_between_labels_of_one_collection() -> None:
    state = library(x={P: Label.HIDDEN})
    changes = classify(state, View("x", Kind.POSITIVE), P)
    assert [(c.old, c.new) for c in changes] == [("hidden", "positive")]


def test_recommendation_view_refuses_classification() -> None:
    with pytest.raises(FsError) as err:
        classify(library(x={}), View("x", Kind.RECOMMENDATION), P)
    assert err.value.code == EROFS


@pytest.mark.parametrize(("kind", "label", "after"), EXITS)
def test_move_across_collections(
    kind: Kind, label: Label | None, after: Label | None
) -> None:
    state = library(a={P: label} if label else {}, b={})
    apply(state, move(state, View("a", kind), View("b", Kind.POSITIVE), P))
    assert state.label("b", P) is Label.POSITIVE
    assert state.label("a", P) is after


def test_move_within_collection_changes_label_only() -> None:
    state = library(a={P: Label.POSITIVE})
    changes = move(state, View("a", Kind.POSITIVE), View("a", Kind.NEGATIVE), P)
    assert len(changes) == 1
    assert apply(state, changes).label("a", P) is Label.NEGATIVE


def test_move_from_generated_view_changes_destination_only() -> None:
    assert len(move(library(a={}), None, View("a", Kind.HIDDEN), P)) == 1


@pytest.mark.parametrize(("kind", "label", "after"), EXITS)
def test_remove(kind: Kind, label: Label | None, after: Label | None) -> None:
    state = library(a={P: label} if label else {})
    apply(state, remove(state, View("a", kind), P))
    assert state.label("a", P) is after


def test_remove_absent_entry_is_enoent() -> None:
    with pytest.raises(FsError) as err:
        remove(library(a={P: Label.HIDDEN}), View("a", Kind.POSITIVE), P)
    assert err.value.code == ENOENT
