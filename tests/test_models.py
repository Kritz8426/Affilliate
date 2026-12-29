import copy

import pytest

from src.models import ModelError, is_approved, load_model, validate_model

PART = {"id": "body", "name": "ด้ามจับ", "shape": "cylinder", "size": [1, 1, 4],
        "position": [0, 0, 0], "rotation": [0, 0, 0], "color": "#222222",
        "opacity": 1, "explode": [0, 0, 0], "source": "a.webp", "motion": None}
MODEL = {"product_id": "a", "approved": True, "parts": [PART]}


def bad(**change):
    m = copy.deepcopy(MODEL)
    m["parts"][0].update(change)
    return m


def test_valid():
    validate_model(MODEL)
    validate_model(bad(explode=None))
    validate_model(bad(shape="ring", size=[0.1, 0.1, 6, 0.3]))
    validate_model(bad(shape="tube", size=[0.1, [[0, 0, 0], [1, 1, 0]]]))
    validate_model(bad(shape="lathe", size=[[0, 0], [1, 0], [0, 2]]))


@pytest.mark.parametrize("model", [
    bad(shape="airplane"), bad(name="ก" * 25), bad(source=""), bad(color="red"),
    bad(size=[1, -1, 4]), bad(position=[0, float("nan"), 0]),
    bad(shape="repeat", size=[0.1, 1, 1000, 1000, 0.2]),
    bad(shape="ring", size=[0.1, 0.1, 100000, 1]),
    bad(motion={"type": "fly", "axis": "x"}),
    bad(shape="tube", size=[0.1, [[0, 0, 0]]]), bad(shape="tube", size=[0, [[0, 0, 0], [1, 1, 0]]]),
    {**MODEL, "parts": []}, {**MODEL, "parts": [PART, PART]}, {"parts": None}, [], {**MODEL, "tilt": 90},
])
def test_rejects(model):
    with pytest.raises(ModelError):
        validate_model(model)


def test_only_boolean_true_is_approved():
    assert is_approved(MODEL)
    assert not is_approved({**MODEL, "approved": "true"})
    assert not is_approved(None)


def test_broken_file_is_none(tmp_path):
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "a.json").write_text("{", encoding="utf-8")
    assert load_model(tmp_path, "a") is None
