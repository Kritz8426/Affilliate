import pytest

from src.graphics import GraphicsError, validate_spec


def test_accepts_valid_spec():
    validate_spec({"shape": "gear", "label": "แรงขับ > แรงต้าน", "arrow": "right"})


def test_rejects_bad_shape():
    with pytest.raises(GraphicsError):
        validate_spec({"shape": "airplane", "label": "x", "arrow": None})


def test_rejects_bad_arrow():
    with pytest.raises(GraphicsError):
        validate_spec({"shape": "box", "label": "x", "arrow": "sideways"})


def test_rejects_long_label():
    with pytest.raises(GraphicsError):
        validate_spec({"shape": "box", "label": "ก" * 41, "arrow": None})
