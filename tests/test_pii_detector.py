"""Tests for pii_detector module."""

from unittest.mock import MagicMock

from src.pii_detector import detect_pii


def _make_entity(text, category, subcategory, score, offset, length):
    """Create a mock PII entity."""
    e = MagicMock()
    e.text = text
    e.category = category
    e.subcategory = subcategory
    e.confidence_score = score
    e.offset = offset
    e.length = length
    return e


def _make_pii_response(entities, is_error=False, error_msg=""):
    """Build a mock recognize_pii_entities response."""
    result = MagicMock()
    result.is_error = is_error
    result.entities = entities
    if is_error:
        result.error.message = error_msg
    return [result]


def test_detect_pii_returns_entities():
    """All detected entities should appear in the result."""
    entities = [
        _make_entity("John", "Person", None, 0.95, 0, 4),
        _make_entity("john@test.com", "Email", None, 0.99, 10, 13),
    ]
    client = MagicMock()
    client.recognize_pii_entities.return_value = _make_pii_response(entities)

    result = detect_pii(client, "John says john@test.com")

    assert len(result) == 2
    assert result[0]["category"] == "Person"
    assert result[1]["category"] == "Email"


def test_detect_pii_excludes_categories():
    """Entities in exclude_categories should be filtered out."""
    entities = [
        _make_entity("Acme Corp", "Organization", None, 0.90, 0, 9),
        _make_entity("555-1234", "PhoneNumber", None, 0.88, 15, 8),
    ]
    client = MagicMock()
    client.recognize_pii_entities.return_value = _make_pii_response(entities)

    result = detect_pii(
        client, "Acme Corp at 555-1234", exclude_categories=["Organization"]
    )

    assert len(result) == 1
    assert result[0]["category"] == "PhoneNumber"


def test_detect_pii_raises_on_error():
    """An API error should raise RuntimeError."""
    client = MagicMock()
    client.recognize_pii_entities.return_value = _make_pii_response(
        [], is_error=True, error_msg="Service unavailable"
    )

    try:
        detect_pii(client, "some text")
        assert False, "Expected RuntimeError"
    except RuntimeError as e:
        assert "Service unavailable" in str(e)
