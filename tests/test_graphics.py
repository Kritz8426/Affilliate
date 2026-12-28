import pytest

from src.graphics import GraphicsError, validate_spec
from tests.test_models import MODEL, bad


@pytest.mark.parametrize("graphic", [
    {"view": "whole"}, {"view": "focus", "part": "body", "label": "ด้าม"},
    {"view": "flow", "steps": ["กดปุ่ม", "แปรงหมุน"], "part": None},
])
def test_accepts(graphic):
    validate_spec(graphic, MODEL)


def test_explode_needs_offset():
    validate_spec({"view": "explode"}, bad(explode=[0, 1, 0]))


@pytest.mark.parametrize("graphic", [
    {"view": "focus", "part": "motor"}, {"view": "focus"}, {"view": "explode"}, {"view": "spin"},
    {"view": "flow", "steps": ["เดียว"]}, {"view": "flow", "steps": ["ก", "ก" * 21]},
    {"view": "flow", "steps": "กข"}, {"view": "whole", "label": "ก" * 41},
    {"view": "whole", "label": 5}, {"view": "whole", "model": {}}, [],
])
def test_rejects(graphic):
    with pytest.raises(GraphicsError):
        validate_spec(graphic, MODEL)
